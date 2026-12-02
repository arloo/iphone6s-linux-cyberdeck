# Cyberdeck N71/S8000 operating instructions

Read `docs/CODEX_HANDOFF_2026_12_02.md`, then the leading current-state section
of `docs/N71_S8000_STORAGE_ACCEPTANCE_2026_11_23.md`, before proposing hardware work.
Git is the evidence ledger. A dated report describes only its own epoch.

## Current accepted boundary

Hardware result `53d4ae26c546a7b58f6ea6a210a72056031f2f32`:
nine exact guarded Reads, five ephemeral objects and their complete mapped
reference graph pass, including136ghost records. Normal shutdown/disable pass.
Physical OMAP fails checksum/type/identity with zero header transaction.
Cause unresolved. Do not equate transport success with usable OMAP/filesystem.
The current nine-Read epoch is consumed; original ownerref2/Live and all backing
remain held. No NAND retry/reset/forced unload/backing reuse in that epoch.

## Work discipline

- Preserve the established Pongo script and attended boot method.
- Reuse accepted capacity/GPT/pair/wrap/4-and16KiB/full-descriptor capability evidence.
- Changing on-disk metadata may require current reference selection; label that
  as metadata refresh, not as rediscovering already accepted hardware capability.
- Do not invent charge-percent or temperature requirements. Record actual owner
  preferences, implemented protocol, energy model and measurements separately.
- Do not modify a frozen manifest or lower a check merely to make a trial run.
- No NAND Write, erase, flash, partition/install or mount is authorized here.
- Preserve every storage allocation and original-owner reference. Clean command
  completion is not unrestricted DMA-retirement authority.
- Native charging is independent of storage; preserve its original finite
  deadline and guards. Input admission is not proof of net charging.
- Hardware actions have one controller. Never run two loaders or duplicate a
  running/pending command. Inspect outcome before any follow-up.
- Never print/upload raw sectors, NAND-derived hashes, UUIDs, numeric object or
  transaction IDs, coordinates, kernel addresses, boot IDs, keys or credentials.
  Local helpers may process private data and return sanitized flags/counts.
- Keep private artifacts outside this public checkout and out of Git.
- Freeze and attest each genuinely new trial. Failed or consumed trials must
  never be reset/rebound/replayed as though fresh.
- Prefer focused meaningful verification; no repeat of the full historical
  suite without a relevant change. Commit only sanitized evidence/code.

The operational parent workspace has an additional private `AGENTS.md` and a
private handoff directory. Read those locally before device control; do not
paste their private state into model-visible output.
