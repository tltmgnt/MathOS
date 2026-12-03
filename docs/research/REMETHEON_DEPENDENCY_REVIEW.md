# Dependency security and licensing evidence — review-only

Base 7b6e41eef1b65fafb9d54d3eae2362685bde8e6f, merged PR #709. Its final 15 workflows passed. The six locked optional-feature jobs in [run 47162479260](https://github.com/tltmgnt/REMETHEON-AI/actions/runs/47162479260) passed, including the corrected mocked AI SDK profile. The exact six downloaded ZIPs were independently rehashed against Actions metadata and their CRC and 30 inner file hashes checked with complete coverage.

| Profile | Artifact | SHA-256 |
| --- | --- | --- |
| AI | 15755120408 | 2446da243f51bac955a43b4d5ee974709732cff6318a598c80d4ae53e137bb81 |
| Numerical | 15754980745 | aac8eacd64de42bfbf8a56e72ea1a1757c480e992ee5fa977d9662c1817fe6f8 |
| Baseline | 15754471402 | b8ae3ec0ec173d870f88c72c0594d951b06c986e72603742e5286e11d539bfa0 |
| OCR | 15752874638 | a50637ec8942b26ca146aff4178a50fe47a2a577f7f332ff6778133e4b173bc7 |
| Linear | 15752769459 | 16c317acad2c996b2f8960655012a319cafd11e9d89725c394288968ee1de353 |
| SAT | 15752609624 | 58a886d51e92b8a966485446c895273ec53d9c0f5ee166d8f130247ef760e8c9 |

All summaries identify subject 7eb3acb5589a295c4891be5297e58e6cdd3e160f, record pip check success, 747 payload files, and no blocked worker events. All six wheelhouse, installed-distributions and payload-sha256 files equal their initial run counterparts byte-for-byte; 22 wheel records reproduced. Four of five prior successful feature results are byte-identical. OCR differs solely in the Tesseract version output's CPU capabilities (AVX512 features); fixture, sanitized pixels, font hashes and recognition result are unchanged. The AI result has exactly two synthetic mock requests, rejects an empty response, labels the answer unverified, and reports no remote requests. The original guard event remains unknown; the corrected fixture passes, not proof of its original root cause.

## New collection protocol

Retrieve all 22 exact hash-locked Linux x86_64 CPython 3.11 dependency wheels using pip download with --no-deps, --only-binary and --require-hashes, compare exact filenames, sizes and digests against the committed lock, and inspect as ZIP data without installing or importing wheel code. Check identities from METADATA; record dependency declarations, Python requirements, declared license fields and classifiers, candidate notice file paths with exact bytes (base64) and digests, missing declared notice paths, and native-library filename candidates with hashes. These are review inputs, not a complete SPDX SBOM, native library identity/version scan or legal compatibility decision. No wheel contents are redistributed as installable archives.

Query the public OSV PyPI version endpoint for each of the 22 feature-wheel identities plus four observed toolchain name/version pairs (pip 24.0, setuptools 79.0.1 and 80.9.0, wheel 0.45.1). Only public package names/versions and pagination tokens are sent. Collect timestamped raw response pages and advisory identifiers; enforce HTTPS endpoint, no redirects, bounded responses and pagination, and mark failed requests incomplete rather than clean. Toolchain queries are version-only; their wheel bytes are not covered by the feature lock. No package is upgraded, exempted or approved. The workflow succeeds for complete evidence collection even when advisories are found; incomplete collection fails. Security and license approval remain false regardless of query results. Four unit tests exercise identity/notice/native inventory, unsafe member names, pagination and incomplete responses.

Review each advisory's affected range, relevance and remediation; verify license notices and obligations including vendored code, native dependencies, source obligations and redistribution rights, before approving any production metadata. OSV results are time-dependent and cannot guarantee absence of vulnerabilities. OS packages, browser/Playwright, ML experiments, external tools, build-tool provenance, other platforms and checkout-only modules remain outside the exact feature-wheel audit. A human reviewer must approve the supported profile and scope; permanent evidence storage and release acceptance remain outstanding. No mathematical code, aliases, locks or existing workflows altered. Production release HOLD.

New CI results pending.
