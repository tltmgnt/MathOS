"""Frozen-corpus theorem reconstruction and adversarial evaluation.

No arbitrary Lean source accepted. Each proof or refutation must replay
as an exact UMIR goal (a refutation proves the negated proposition).
Corpus provenance and independence are human-reviewed, not inferred
from a checksum. A public library reconstruction is not novel research.
"""
import json
import math
import time
from collections import Counter

from remetheon.memory.theorem_memory import (
    TheoremMemory, ReplayFailure, _contract, _digest, _json,
)
from remetheon.memory import general_theorem, mathlib_adapter
from remetheon.memory.adaptive_research import AdaptiveResearch
from remetheon.memory.portable_theorems import export_records, import_records
from remetheon.memory.theorem_schema import alpha_equal


POLICIES=("fixed_tactics","cold_adaptive","trained_adaptive")
SUPPORTED_POLICIES=(*POLICIES,"external_proposer")


def negation(graph):
    return {"nodes":[*graph["nodes"],{"op":"not","arg":graph["root"]}],
            "root":len(graph["nodes"])}


def _string(x):
    return type(x) is str and bool(x.strip())


def validate_corpus(corpus):
    """Bind provenance, exact propositions and declared train/test families."""
    if (type(corpus) is not dict or set(corpus)!={"version","name","cases"}
            or corpus["version"]!="theorem-benchmark/v1" or not _string(corpus["name"])
            or type(corpus["cases"]) is not list or not corpus["cases"]):
        raise ValueError("invalid corpus")
    ids,goals,families={},set(),{}
    previous={}
    for c in corpus["cases"]:
        if (type(c) is not dict or set(c)!={"id","split","family","profile","graph","expected","source"}
                or not _string(c["id"]) or c["id"] in ids
                or c["split"] not in ("train","test") or not _string(c["family"])
                or c["expected"] not in ("prove","refute")):
            raise ValueError("invalid or repeated benchmark case")
        source=c["source"]
        if (type(source) is not dict or set(source)!={"url","revision","symbol","mapping"}
                or not all(_string(v) for v in source.values())
                or source["mapping"] not in ("specialization","translation","adversarial_mutation","external")):
            raise ValueError("explicit source provenance required")
        claim=_contract(c["profile"],c["graph"])
        if claim["id"] in goals:
            raise ValueError("duplicate exact proposition")
        goals.add(claim["id"])
        family=c["family"]
        if family in families and families[family]!=c["split"]:
            raise ValueError("family crosses train/test boundary")
        families[family]=c["split"]
        # Exact and alpha-equivalent leakage checks; not semantic equivalence.
        # Include explicit negations, so positive and negative forms cannot
        # be trivially moved across the split.
        opposite="test" if c["split"]=="train" else "train"
        for other in previous.get((c["profile"],opposite),[]):
            if (alpha_equal(c["graph"],other,profile=c["profile"]) or
                    alpha_equal(negation(c["graph"]),other,profile=c["profile"]) or
                    alpha_equal(c["graph"],negation(other),profile=c["profile"])):
                raise ValueError("alpha-equivalent or negated split leakage")
        previous.setdefault((c["profile"],c["split"]),[]).append(c["graph"])
        ids[c["id"]]=c
    if not any(c["split"]=="test" for c in ids.values()):
        raise ValueError("test cases required")
    return _digest(corpus)


def _budget(actions,timeout):
    if type(actions) is not int or actions<1:
        raise ValueError("positive action budget required")
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or timeout<=0:
        raise ValueError("positive finite per-call timeout required")


def _solve(graph,profile,memory,policy,actions):
    """Blind interleaved search on proposition and negation.

    Neither expected direction nor source theorem name is supplied.
    Returns an exportable recipe stream only after exact replay.
    """
    targets=(graph,negation(graph))
    if policy=="fixed_tactics":
        strategies=tuple(general_theorem.STRATEGIES if profile!=mathlib_adapter.PROFILE
                         else mathlib_adapter.MATHLIB_STRATEGIES)
    else:
        strategies=()
    sessions=[AdaptiveResearch(memory,g,profile=profile) for g in targets] if policy!="fixed_tactics" else None
    active=[True,True]
    indices=[0,0]
    history=[]
    started=time.monotonic()
    for step in range(actions):
        i=step%2
        if not active[i]:
            i=1-i
        if not active[i]:
            break
        root=None
        before=time.monotonic()
        method=None
        outcome="unresolved"
        if sessions is None:
            method=strategies[indices[i]]
            indices[i]+=1
            try:
                root=memory.admit(targets[i],{"kind":"strategy","strategy":method},profile=profile)
                outcome="proved"
            except ReplayFailure as exc:
                outcome=exc.report.get("status","rejected")
            except ValueError:
                outcome="deferred"
            if indices[i]==len(strategies) or outcome=="unavailable":
                active[i]=False
        else:
            event=sessions[i].step()
            method=event.get("method")
            outcome=event.get("outcome",event["status"])
            root=event.get("proof")
            if event["status"] in ("deferred","unresolved"):
                active[i]=False
        history.append({"direction":"prove" if i==0 else "refute",
                        "method":method,"outcome":outcome,
                        "elapsed":time.monotonic()-before})
        if root is not None:
            item=memory.replay(root)
            claim=_contract(profile,targets[i])
            if any(item["evidence"].get(k)!=v for k,v in claim.items()):
                raise ValueError("proof targets wrong goal")
            return {"direction":"prove" if i==0 else "refute","root":root,
                    "records":list(export_records(memory,root)),"attempts":history,
                    "elapsed":time.monotonic()-started}
    return {"direction":"unresolved","root":None,"records":[],"attempts":history,
            "elapsed":time.monotonic()-started}


def _memory(lean,mathlib_root,timeout):
    return TheoremMemory(":memory:",lean=lean,mathlib_root=mathlib_root,timeout=timeout)


def _score(expected,direction):
    return "unresolved" if direction=="unresolved" else "matched" if expected==direction else "contradicted_label"


def _replay_case(c,result,lean,mathlib_root,timeout):
    """Independent fresh-store import; no trust in recorded score."""
    direction=result["direction"]
    if direction=="unresolved":
        if result["root"] is not None or result["records"]!=[]:
            raise ValueError("unresolved row contains proof")
        return "unresolved"
    if direction not in ("prove","refute"):
        raise ValueError("invalid result direction")
    graph=c["graph"] if direction=="prove" else negation(c["graph"])
    m=_memory(lean,mathlib_root,timeout)
    try:
        import_records(m,result["records"],result["root"],graph,c["profile"])
    finally:
        m.close()
    return _score(c["expected"],direction)


def run(corpus,expected_digest,*,actions,timeout,policies=POLICIES,lean=None,mathlib_root=None,proposer=None):
    """Evaluate fresh per-test memory, with optional frozen train-only snapshot."""
    digest=validate_corpus(corpus)
    if digest!=expected_digest:
        raise ValueError("corpus differs from frozen digest")
    _budget(actions,timeout)
    policies=list(policies)
    if not policies or len(set(policies))!=len(policies) or any(p not in SUPPORTED_POLICIES for p in policies):
        raise ValueError("invalid policy selection")
    if "external_proposer" in policies and not callable(proposer):
        raise ValueError("external policy requires an explicitly configured proposer")
    if any(c["profile"]==mathlib_adapter.PROFILE for c in corpus["cases"]) and not mathlib_root:
        raise ValueError("pinned Mathlib checkout required for this corpus")
    training=_memory(lean,mathlib_root,timeout)
    train_results=[]
    results=[]
    try:
        if "trained_adaptive" in policies:
            for c in corpus["cases"]:
                if c["split"]!="train":
                    continue
                raw=_solve(c["graph"],c["profile"],training,"cold_adaptive",actions)
                score=_replay_case(c,raw,lean,mathlib_root,timeout)
                train_results.append({"case":c["id"],**raw,"score":score})
        for c in corpus["cases"]:
            if c["split"]!="test":
                continue
            for policy in policies:
                m=_memory(lean,mathlib_root,timeout)
                try:
                    if policy=="trained_adaptive":
                        # Every test receives the same train-only snapshot;
                        # no held-out case can teach a later held-out case.
                        training.db.backup(m.db)
                    if policy=="external_proposer":
                        from mathos.research.external_prover import search
                        raw=search(c["graph"],c["profile"],m,proposer,actions=actions)
                    else:
                        raw=_solve(c["graph"],c["profile"],m,policy,actions)
                finally:
                    m.close()
                score=_replay_case(c,raw,lean,mathlib_root,timeout)
                results.append({"case":c["id"],"policy":policy,**raw,"score":score})
    finally:
        training.close()
    config={"actions":actions,"timeout":timeout,"policies":policies}
    if "external_proposer" in policies:
        config["provider_model"]=getattr(proposer,"model","caller-supplied")
    return {"version":"theorem-benchmark-evidence/v1","corpus_sha256":digest,
            "configuration":config,
            "training":train_results,"results":results}


def verify_package(corpus,expected_digest,package,*,lean=None,mathlib_root=None,timeout=60):
    """Replay proof content and exact case coverage; timings are unverified."""
    try:
        digest=validate_corpus(corpus)
        if (digest!=expected_digest or set(package)!={"version","corpus_sha256","configuration","training","results"}
                or package["version"]!="theorem-benchmark-evidence/v1"
                or package["corpus_sha256"]!=digest):
            return False
        config=package["configuration"]
        expected_keys={"actions","timeout","policies"}
        if "external_proposer" in config["policies"]:
            expected_keys.add("provider_model")
            if not _string(config.get("provider_model")):
                return False
        if set(config)!=expected_keys:
            return False
        _budget(config["actions"],config["timeout"])
        policies=config["policies"]
        if type(policies) is not list or not policies or len(set(policies))!=len(policies) or any(p not in SUPPORTED_POLICIES for p in policies):
            return False
        cases={c["id"]:c for c in corpus["cases"]}
        wanted={(c["id"],p) for c in cases.values() if c["split"]=="test" for p in policies}
        train_wanted={c["id"] for c in cases.values() if c["split"]=="train"} if "trained_adaptive" in policies else set()
        for rows,training in ((package["training"],True),(package["results"],False)):
            if type(rows) is not list:
                return False
            seen=set()
            for row in rows:
                keys={"case","direction","root","records","attempts","elapsed","score"}
                if not training:
                    keys.add("policy")
                if set(row)!=keys or type(row["attempts"]) is not list or len(row["attempts"])>config["actions"]:
                    return False
                k=row["case"] if training else (row["case"],row["policy"])
                if k in seen or k not in (train_wanted if training else wanted):
                    return False
                seen.add(k)
                if _replay_case(cases[row["case"]],row,lean,mathlib_root,timeout)!=row["score"]:
                    return False
            if seen!=(train_wanted if training else wanted):
                return False
        return True
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,ReplayFailure):
        return False


def summarize(package):
    counts={}
    for row in package["results"]:
        c=counts.setdefault(row["policy"],Counter())
        c[row["score"]]+=1
        c["cases"]+=1
        c["search_actions"]+=len(row["attempts"])
    return {k:dict(v) for k,v in counts.items()}
