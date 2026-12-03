# Accessibility: REMETHEON / MathOS

Our design target is WCAG 2.2 AA and independent, nonvisual participation in mathematical research, education, communication and contract review. This is an engineering commitment, not a claim of conformance.

## Status and use

- The local MathOS web interface is the first remediation target. The hosted prototype and other applications need separate assessments.
- The evidence register begins empty. Missing evidence is not a pass.
- No clinical information, diagnosis or proof of disability should be required to request an accessible format.
- Native screen readers and refreshable Braille are preferred over requiring proprietary speech. Nemeth and UEB technical translation need validated tooling and user review; this release does not implement a Braille translator.
- Provide equivalent full text, structured MathML, linear math notation, logical proof steps, graph adjacency descriptions and tagged document exports as appropriate. Never hide a proof's uncertainty or assumptions in narration.

Run from the repository root:

    python -m mathos.accessibility.assurance docs/accessibility/ACCESSIBILITY_REGISTER.json --evidence-root docs/accessibility

Use `--require-reviewed` for a strict acceptance check (expected to fail until evidence is collected). The gate does not certify legal compliance, reviewer identity or actual accessibility.

## Human testing

Test keyboard-only navigation, visible focus, form labels, errors, result announcements, zoom/reflow, and complete equation/proof workflows with NVDA + Firefox, JAWS + Chrome and VoiceOver + Safari. Include refreshable Braille users and compensated blind/low-vision testers. Verify full document retrieval, an accommodation request and a contract review without a sighted intermediary. Record release identifier, method, redacted observations and artifact SHA-256. Retest after changes. Never put personal or contract data in public issues or evidence.

## Contact and contracts

For repository accessibility problems, use the [GitHub issue tracker](https://github.com/tltmgnt/REMETHEON-AI/issues) if accessible; include the affected task and version, without private information. A staffed alternative email/phone channel must be designated and tested by the operator before a public-facing release; none is represented as available here. Offer accessible documents and a private human accommodation route. See [legal and effective communication guidance](docs/accessibility/LEGAL_AND_CONTACT.md).

The contract review helper preserves full text and flags missing review prerequisites. It does not produce signatures, authenticate parties, decide capacity, or determine enforceability. No consent is inferred from speech, disability, or opening a document.
