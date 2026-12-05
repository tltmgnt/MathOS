# Installed namespace rehearsal (non-release)

Reviewed subject: `73d978d8f34af435fa5f86b99f386279fd5fd7a8`. The recursive Git tree contains no root build configuration (no pyproject.toml, setup.py or setup.cfg) and no approved distribution metadata. Root requirements.txt pins the OpenAI SDK directly; requirements-research.txt specifies torch and transformers ranges. Neither is a full dependency lock.

The two package roots contain 743 tracked files (721 Python files and 22 data/assets): 441 in the legacy root and 302 in the canonical root. The separate remetheonx root contains four files and is not included in this rehearsal. The existing eight retained JSON manifests under the legacy research root are included byte-for-byte.

The new offline test constructs a temporary pure-Python probe wheel named remetheon-compatibility-probe 0.0.0, with synthetic metadata used only for this test. It does not change production project metadata, set a version policy, select console-script names, declare dependencies, publish, or upload the wheel. It verifies RECORD payload hashes after an offline pip install in a fresh virtual environment, runs from a directory outside the checkout with Python isolated mode, tests every bridge in both import orders, pairs all 33 CLI help commands, and checks representative canonical and old qualified-name serialization. All installed package bytes are rechecked after imports and CLI calls. The report contains the subject and tree, a payload digest ledger, the ephemeral wheel digest, and individual checks; only reports are uploaded.

This is a packaging rehearsal, not an official build, independent mathematical replay, or full dependency/application acceptance. Optional dependency paths, production entrypoints, package metadata, release licensing, dependency locks, installation on other platforms/Python versions and external callers require separate decisions. The separate source-checkout paired mathematical gate must pass before any release disposition changes.

The existing independent/frozen workflows, mathematical code, and compatibility bridges are unchanged. Alias retirement and production release remain HOLD.

## Execution results — 2026-12-03

The [installation rehearsal job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47145129214/job/144390977583) passed at exact subject `87a289969d868048d75ea0fdb0dd7eeaf63e1649`, tree `5ea2e79c3ed65bea26ce1cc7b47b2d1047ec13dc`. Three wheel construction regression tests passed. The isolated temporary installation reported 743/743 payload files matching before and after execution, eight JSON resources, 140/140 fresh-interpreter identity checks (70 bridges, both import orders), 33/33 paired CLI help checks and ten representative serialization operations. The report's 140 module/order pairs are unique and all report success.

[Artifact 15745569089](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47145129214/artifacts/15745569089) was downloaded; its ZIP SHA-256 was recomputed as `f62b679de1d4e2694685ce5f0fb1d8976ee8364bc531c555b803be53466a40ad`, matching GitHub metadata. All four inner file hashes were recomputed, and the manifest covers every non-manifest archive member. The ephemeral wheel digest reported by CI is `2fe1f1c5dc8b595e5294ccb1812196ad558f1f406e3061cede46b6a8915c5f6a`; the wheel itself is not uploaded, so this digest and installed-byte checks are CI attestations, not an independently rebuilt wheel.

The preceding [paired execution job](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47143819848/job/144386240192) at `73d978d8f34af435fa5f86b99f386279fd5fd7a8` passed seven comparator tests, 140 identity checks, 33 CLI pairs, six serialization checks, six generation commands and twelve cross-namespace audit commands. Downloaded [artifact 15746700224](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47143819848/artifacts/15746700224) matched ZIP digest `f3f0f3440861c0fd82944c5da311c0e278ecae04041639a0fc89277f5fdc272c` and eight inner hashes. Canonical JSON digests, three case manifests, and all three upstream links per pipeline were recomputed. Independently normalizing the 516 specified elapsed fields per pipeline and rebinding only verified upstream links reproduces all three reported paired fingerprints. This is a finite source-checkout equivalence result, not a claim about every external input or timing.

| Stage | Recomputed normalized SHA-256 (both namespaces) |
| --- | --- |
| Benchmark | `7bbaf5dbb3b95a232b12ec74260d372fc3ad7cbaeeb07c9d6d30c97f8ba57f41` |
| Scheduler | `a219ac1a9482714bb09ddc81544e2616050ef517ebf0f9572bc6d86b94bc628b` |
| Failure synthesis | `40ff069bfba44822e65ba8a231704f8f9094a11d86fd96915cbab39479082ad3` |

## Updated consumer inventory

[Artifact 15746915434](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47145128448/artifacts/15746915434) matched independently recomputed ZIP SHA-256 `ef698ea11c07b99a6016e65e778c11d21f435d6994bec34fdd8b12f2661a8b8a`. Exact subject `87a289969d868048d75ea0fdb0dd7eeaf63e1649`; 1,384/1,384 tracked Python files, 353/353 legacy-only research files, 2,499 text files, zero scan errors. There are 188 raw findings (13 absolute, 102 literal, 73 dynamic), including 71 statically bounded candidates and two statically unknown imports. Comparison with artifact 15746167059 shows exactly one new raw finding and no removals.

The two unreviewed static signals have a manual source-pinned audit disposition, not a scanner exemption:

| Source | Git blob | Line | Disposition |
| --- | --- | ---: | --- |
| tools/namespace_execution_equivalence.py | `3bf97888bd74cdf522a5398c21bf8ba86b27d661` | 70 | Intentional paired import worker; guarded by reviewed bridge membership |
| tools/installed_namespace_probe.py | `382787f7f6563a180d4b34b16644fce0e1e58711` | 99 | Intentional installed import worker; parent invokes only reviewed bridge set, worker accepts a parameter; not a security boundary |

Each parent driver exercises both orders for the 70 bridges; the verified successful jobs provide finite runtime evidence for those enumerated targets. Static unknown classifications remain intact, and the worker CLI is not a restriction on all possible external invocations.

The production package build contract, optional dependencies, external callers, the nine independent workflow trigger omissions and independent release acceptance remain unresolved. All aliases retained. Release HOLD.
