# Installed namespace rehearsal (non-release)

Reviewed subject: `73d978d8f34af435fa5f86b99f386279fd5fd7a8`. The recursive Git tree contains no root build configuration (no pyproject.toml, setup.py or setup.cfg) and no approved distribution metadata. Root requirements.txt pins the OpenAI SDK directly; requirements-research.txt specifies torch and transformers ranges. Neither is a full dependency lock.

The two package roots contain 743 tracked files (721 Python files and 22 data/assets): 441 in the legacy root and 302 in the canonical root. The separate remetheonx root contains four files and is not included in this rehearsal. The existing eight retained JSON manifests under the legacy research root are included byte-for-byte.

The new offline test constructs a temporary pure-Python probe wheel named remetheon-compatibility-probe 0.0.0, with synthetic metadata used only for this test. It does not change production project metadata, set a version policy, select console-script names, declare dependencies, publish, or upload the wheel. It verifies RECORD payload hashes after an offline pip install in a fresh virtual environment, runs from a directory outside the checkout with Python isolated mode, tests every bridge in both import orders, pairs all 33 CLI help commands, and checks representative canonical and old qualified-name serialization. All installed package bytes are rechecked after imports and CLI calls. The report contains the subject and tree, a payload digest ledger, the ephemeral wheel digest, and individual checks; only reports are uploaded.

This is a packaging rehearsal, not an official build, independent mathematical replay, or full dependency/application acceptance. Optional dependency paths, production entrypoints, package metadata, release licensing, dependency locks, installation on other platforms/Python versions and external callers require separate decisions. The separate source-checkout paired mathematical gate must pass before any release disposition changes.

The existing independent/frozen workflows, mathematical code, and compatibility bridges are unchanged. Alias retirement and production release remain HOLD.
