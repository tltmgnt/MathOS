# Evidence retention and offline recovery

## Scope

The historical external baseline artifact 15746154354 expires on 2027-03-03 under the recorded Actions policy. Its original ZIP bytes and pinned inner manifest are mandatory inputs to the existing external migration regression; replacement with newly generated evidence is not allowed.

The 2026-12-03 snapshot comprises ten selected original Actions ZIP files (1,847,034 original archive bytes) and a content-addressed catalog. It is not a comprehensive CI backup or a new mathematical evaluation. The catalog identifies workflow heads, not necessarily the engine revision actually executed. Historical revision markers remain inside the baseline archive.

Offline validation performed on the downloaded originals: 10/10 outer SHA-256 digests match published Actions metadata; all 67 ZIP members passed CRC checks; 57/57 internal manifest-covered files matched; the two inventory-only archives have no separate inner manifest. Five verifier tests passed locally. Eight original baseline members were restored to a new directory and compared byte-for-byte; a second restore into the same destination was refused. No archive content was rewritten. The repository tests differ from the standalone bundle tests only in importing the verifier through the tools namespace.

Catalog SHA-256: a748ef25b68e0dc5ba7b6deefd840f41ac4276b61fa5c81eb776efd12edc0c27.
Downloaded snapshot bundle SHA-256: e9830f2d75203d0d66ca08704eade6bb3343b4408a24f179ef486d6913ed0a0e.

## Storage and recovery contract

A separate archive owner must approve a durable storage location and preserve the original ZIPs under `sha256/<archive_sha256>.zip`, with an independently retained copy of the catalog digest. Prefer two independently managed copies, immutable or versioned storage, restricted write access, periodic integrity checks and documented recovery ownership. Do not treat chat downloads, expiring Actions artifacts or the catalog alone as permanent archive storage.

The snapshot was prepared for download, not uploaded to a durable storage provider. The repository retains only the catalog, verification code, tests and this policy. The existing read-only external regression workflow still depends on the original Actions artifact; no automatic remote fallback is enabled. Do not grant workflow write credentials or publish the archive merely to avoid expiry.

On a reviewed checkout, verify a locally retained snapshot:

```sh
python -m tools.verify_evidence_archive --catalog evidence/retention/catalog.json --store /approved/local/store/sha256
```

To restore the exact historical inputs, use the same command with `--restore-baseline /new/frozen-inputs`. The destination must be new. The verifier rejects wrong ZIP or inner hashes, incomplete manifest coverage, unsafe paths and wrong baseline pins. Use a trusted catalog and a stable local store; it is not a hostile concurrent-writer sandbox. The restored files can be passed to the existing external migration regression tool with its original corpus pin, reviewed checkout, and environment. No solver execution, release or publication is implied by restoration.

The content-addressed archive workflow remains a manual recovery route until permanent storage ownership and a read-only retrieval method have been independently approved and tested.

## Trigger review follow-up

At PR #705 head 94f3279aea5cbd5657a001107649a761db8775ca, all three independent frontier workflows and the consumer inventory job passed. Their four ZIPs are included. Inventory comparison against artifact 15747214757 shows 188 raw findings, 73 unchanged dynamic classifications, 1,386/1,386 tracked Python files, 353/353 legacy-only files, 2,504 text files, zero errors and 70 retained aliases. The only finding changes are the nine existing legacy CLI line positions moving forward by three lines in each edited workflow; no findings were added or removed semantically. This does not prove source-only trigger behavior or replace independent approval of PR #705.

Release HOLD; alias retirement not authorized.
