"""Executable CAD root/sector strategies at exact algebraic inputs.

A strategy is relative to a replayed parameter-QE certificate. At every
actual prefix, re-specialize only the current projection level; choose
its ordered section or a rational sector sample, never a stale sample.
"""
from fractions import Fraction as Q
from mathos.research import recursive_real_cad as cad
from mathos.research import parameter_real_qe as qe
from mathos.research import real_algebraic_qe as a
from mathos.research import bivariate_cad as b
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import rational,pack,unpack


def _decode_level(level):
    return [{tuple(t["powers"]):unpack(t["coefficient"]) for t in f}
            for f in level]


def _input(spec,prefix):
    """Rational or isolated root of a polynomial over the earlier coordinates."""
    if type(spec) is not dict:
        raise ValueError("coordinate descriptor required")
    if set(spec)=={"rational"}:
        x=rational(spec["rational"])
        return x,{"rational":pack(x)}
    if set(spec)!={"polynomial","interval"}:
        raise ValueError("rational or polynomial/interval descriptor required")
    f=p.read(spec["polynomial"],len(prefix)+1)
    interval=spec["interval"]
    if type(interval) is not list or len(interval)!=2:
        raise ValueError("two rational endpoints required")
    l,r=map(rational,interval)
    u=a._squarefree(cad._specialize(f,prefix))
    if not u or a._count(a._sturm(u),l,r)!=1:
        raise ValueError("interval must isolate one distinct real root")
    value=cad._Tower(u,l,r,len(prefix)+1).make({1:Q(1)})
    return value,{"polynomial":p.rows(f,True),"interval":[pack(l),pack(r)]}


def _cell_index(u,x):
    """Sturm variation at x counts roots <= x for a squarefree union."""
    chain=a._sturm(u)
    signs=[a._sign(f[max(f)])*(-1)**max(f) for f in chain]
    before=sum(s!=t for s,t in zip(signs,signs[1:]))
    count=before-a._variation(chain,x)
    root=not a._eval(u,x)
    i=2*count-int(root)
    if i<0:
        raise ArithmeticError("invalid root index")
    return i


def _signs(fiber,value):
    return [a._sign(a._eval(f,value)) for f in fiber]


def _strategy(c):
    stacks={tuple(s["path"]):s for s in c["cad"]["stacks"]}
    choices={tuple(s["path"]):s for s in c["strategies"]}
    levels=[_decode_level(f) for f in c["cad"]["projection"]]
    levels.append(_decode_level(c["cad"]["polynomials"]))
    return stacks,choices,levels


def _run(c,parameters,moves,bits,provided=None):
    free=c["free_dimension"]
    q=c["quantifiers"]
    if type(parameters) is not list or len(parameters)!=free or type(moves) is not list:
        raise ValueError("parameter descriptor list and opponent moves required")
    stacks,choices,levels=_strategy(c)
    prefix=[]
    path=()
    trace=[]
    cursor=0
    truth=None
    status="complete"
    while len(path)<len(levels):
        d=len(path)
        stack=stacks[path]
        fiber=[cad._specialize(f,prefix) for f in levels[d]]
        u=a._union(fiber)
        rule=None if d<free else choices[path]
        if d==free:
            truth=stack["truth"]
        if rule is not None and rule["truth"]!=truth:
            raise ArithmeticError("strategy changed winner")
        supplied=d<free or rule["rule"]=="all_children"
        if supplied and d>=free and cursor==len(moves):
            status="awaiting_opponent"
            break
        if supplied:
            if d<free:
                spec=parameters[d]
            else:
                spec=moves[cursor]
                cursor+=1
            value,descriptor=_input(spec,prefix)
            i=_cell_index(u,value)
            cover=None
            source="parameter" if d<free else "opponent"
        else:
            i=rule["children"][0]
            B=b._fiber_bound(u)
            prior=None
            if provided is not None:
                prior=b._decode_intervals(provided["trace"][d]["cover"])
            intervals=b._fiber_intervals(u,bits,B,prior)
            cover=[[pack(l),pack(r)] for l,r in intervals]
            if len(stack["cells"])!=2*len(intervals)+1:
                raise ArithmeticError("fiber cell count changed")
            if i%2:
                l,r=intervals[i//2]
                value=cad._Tower(u,l,r,d+1).make({1:Q(1)})
                descriptor={"section":i//2,"interval":[pack(l),pack(r)]}
            else:
                j=i//2
                if not intervals:
                    value=Q(0)
                elif j==0:
                    value=intervals[0][0]-1
                elif j==len(intervals):
                    value=intervals[-1][1]+1
                else:
                    value=(intervals[j-1][1]+intervals[j][0])/2
                descriptor={"sector":j,"rational":pack(value)}
            source="strategy"
        signs=_signs(fiber,value)
        if (i>=len(stack["cells"]) or signs!=stack["cells"][i]["signs"] or
                [max(f,default=-1) for f in fiber]!=stack["fiber_degrees"]):
            raise ArithmeticError("specialized cell disagrees with generic CAD")
        if rule is not None and i not in rule["children"]:
            raise ArithmeticError("selected move outside winning cells")
        trace.append({"path":list(path),"cell":i,"source":source,
                      "coordinate":descriptor,"cover":cover,"signs":signs})
        prefix.append(value)
        path+=(i,)
    if cursor!=len(moves):
        raise ValueError("unused opponent moves")
    if truth is None:
        truth=stacks[path]["truth"]
    # Check the actual parameter signs separately against the output DNF.
    values=prefix[:free]
    signs=[a._sign(p.evaluate(p.read(f,free),values)) for f in c["output_polynomials"]]
    if a._truth(signs,c["output_formula"])!=truth:
        raise ArithmeticError("parameter formula mismatch")
    final=None
    if status=="complete":
        final=a._truth(trace[-1]["signs"],c["cad"]["formula"])
        if final!=truth:
            raise ArithmeticError("terminal formula disagrees with strategy")
    return {"version":"constructive-real-play/v1","truth":truth,
            "winner":"existential" if truth else "universal",
            "parameter_region":list(path[:free]),"parameter_signs":signs,
            "trace":trace,"path":list(path),"opponent_moves_consumed":cursor,
            "status":status,"terminal_truth":final,
            "next_quantifier":q[len(path)-free] if status=="awaiting_opponent" else None,
            "scope":"exact_algebraic_prefix_root_sector_strategy"}


def play(polynomials,formula,free,quantifiers,bits,c,parameters,moves):
    """Evaluate the winning dependent strategy against supplied exact moves."""
    if not qe.verify(polynomials,formula,free,quantifiers,bits,c):
        raise ValueError("invalid parameter QE certificate")
    return _run(c,parameters,moves,bits)


def verify_play(polynomials,formula,free,quantifiers,bits,c,parameters,moves,w):
    """Replay supplied specialized root covers and every exact move."""
    try:
        return (qe.verify(polynomials,formula,free,quantifiers,bits,c) and
                w==_run(c,parameters,moves,bits,w))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def resume(polynomials,formula,free,quantifiers,bits,c,parameters,moves,w,additional):
    """Resume a portable partial play; replay its entire prefix first."""
    if (type(additional) is not list or w.get("status")!="awaiting_opponent" or
            not verify_play(polynomials,formula,free,quantifiers,bits,c,parameters,moves,w)):
        raise ValueError("verified partial play and additional moves required")
    return play(polynomials,formula,free,quantifiers,bits,c,parameters,moves+additional)
