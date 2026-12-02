# Current valid pair: prepared nine-Read object trial

**Later physical result:** all9Reads and normal stop pass; five ephemeral objects and their reference graph pass, including136ghost records. OMAP checksum/header/identity fail, so whole-plan parser acceptance is not claimed. [Actual measurement](N71_S8000_FIVE_OBJECTS_PHYSICAL_2026_12_02.md). This candidate epoch is consumed.


The v2 eleven-Read image consumed its epoch after three successful guarded Reads
refused a stale saved checkpoint plan. The retained current map/NXSB pair itself
is valid. Its five mappings can be reused as parsed metadata without another
NAND command. This is a new bounded object candidate, not an accepted object
result and not a repeat of capacity/GPT/ring/full-descriptor capability tests.

## CPU-only evidence and selection scope

A strict CPU-only observer first refused using block zero as a direct current
checkpoint locator. A separate observer established why: the valid block-zero
NXSB has descriptor/data live lengths zero and its transaction is older than
the retained pair. It is a fallback anchor, not a current descriptor pointer.
The earlier binding-refusal diagnosis remains valid; no claim that block zero
was newer than the pair is supported.

A third observer of the same three retained targets copied each 16 KiB page
twice 50 ms apart, checked the exact closed failed owner ABI, immutable state
and 12 KiB zero guards, and reencoded the valid pair with block-zero UUID and
container-geometry binding. It exposed only a 328-byte typed plan through a
root0400, single-read sysfs file. It exports no raw sector/checksum material.
The five mapped objects are each one complete 4 KiB block. No object data was
read. Across these observations the NAND command count stays three. Each
acquired original-owner reference is permanently held; the owner is now
ref5/Live, with CSTS7/masters-off/interfaces-gone/all original backing retained.
No reset, forced unload, DMA release or further NAND access is permitted in it.

The selected pair is locally descriptor-complete and physically observed. It is
**not asserted to be globally newest after iOS**. Full-descriptor selection
capability was accepted earlier; its historical result is not relabeled as a
new scan of the changed media.

## Prepared RAM image

The fixed plan is: block-zero anchor, selected map, matching NXSB, five mapped
objects, then physical OMAP: nine unique 4 KiB Reads in one nonwrapping queue
cycle. The existing transport is recompiled with these private coordinates and
nine fresh tags/buffers. No kernel transport logic changes. The ghost-corrected
helper is byte-identical to v2 and already handles this bounded mapping count.
It must reconstruct exactly the frozen plan from the first three Reads before
object access; after binding, it completes all remaining fixed Reads before
CPU object interpretation. I/O and binding refusals still stop without retry.
The same 928-byte typed next-reference export is possible only on full success.

Eighteen focused CPU tests pass: exact nine-Read command bytes, all CQE statuses,
fault stages, tag/slot preservation, trusted bios, 16 KiB guards and snapshots,
complete five-object helper/graph/OMAP fixtures, every failed/short Read, binding
refusal and parser-failure transport limits, plus reserve/warm admission. The
private compiled-geometry witness matches the frozen plan. Module compilation
is warning-free and matches the exact kernel vermagic. Thirteen runtime hashes
and gzip/CPIO roundtrip pass. Only the storage module, parsed private plan and
runtime manifest change from v2; kernel, DTBs, corrected helper, native charging,
startup, profile, credentials and every other rootfs entry are unchanged.

Host admission is a separate exact-nine protocol using the owner's explicit
reserve and warm opt-ins. Eight stable samples plus immediate requalification,
reported SOC and RC/FCC >=20%, 10 <= T <37.5 C, all other electrical/gauge checks,
native baseline rollback and three 240s/1A model windows remain required.
Minimum absolute reserve is200,001uAh. External charger current is credited0.
No 38.8C threshold or charger-guard bypass is introduced. Defaults of the
historical eleven-Read and descriptor protocols are unchanged.

## Owner-attended next action

A fresh RAM boot is required. Keep the established Pongo script unchanged and
enter DFU directly from the current Linux session; avoid booting iOS between
this reference capture and its consuming trial. If iOS does run, do not claim
saved references current without revalidation. The early binding remains
mandatory regardless. Storage/helper are inert at boot. This image has not yet
been physically booted, loaded or accepted; no mount or NAND write is claimed.

[Sanitized candidate and exact image hash](N71_S8000_CURRENT_PAIR_OBJECTS_CANDIDATE_2026_12_02.json).
