# V2 physical object trial: changed checkpoint binding refused

On 2 December, the owner booted the exact v2 RAM image after an intervening
stock-iOS session. Fresh strictly pinned key-only USB SSH, N71/S8000 identity,
all thirteen runtime hashes and the unused storage epoch passed. The owner
explicitly authorized the reserve and warm-trial host policies. Eighteen focused
energy-admission tests passed. Eight samples plus immediate requalification
admitted 28% SOC, 337,000 uAh minimum remaining charge and 35.5 C maximum,
with five modeled complete windows versus three required. No charging current
was credited. The original charger was normally removed and baseline rollback
verified before storage access. Image, driver, private geometry and parser
remained unchanged; preflight used source `dd808be2c1455cbd52cc620361c824aa2825708a`.

## Physical result

Three exact guarded 4 KiB Reads acquired block zero and the saved map/NXSB
positions. All three commands were accepted, snapshotted, stability-checked and
copied through the private bio/probe path. The helper refused
`SAME_CHECKPOINT_ANCHOR_PAIR_BINDING_FAILED` before any mapped-object or OMAP
Read. Its exit was 1; the once-only loader returned 0. No success is claimed for
the complete eleven-Read plan or for the corrected ghost parser on this boot.

The partial client timed out waiting for the next request. Shutdown/disable
reached CSTS `00000007`; this is not clean closure. Both masters are off,
interfaces are removed, and every original allocation remains retained.
No same-epoch NAND retry, storage reset, forced unload or backing release.

## CPU-only diagnosis from the three retained copies

A separate warning-free, exact-vermagic CPU observer checks the closed failed
three-read owner ABI (288 bytes; target offset 104), permanently pins the owner,
and copies the same three 16 KiB target pages twice 50 ms apart. State and bytes
are unchanged; each 12 KiB tail guard is intact. Undefined-symbol inspection
found no hardware API. It performs no owner callback, MMIO, DMA or NAND command
and exports flags only. The original owner is now ref2/Live.

All three checksums pass. Block zero, the map/NXSB pair and reencoded typed plan
parse successfully. The pair's map and NXSB share a transaction and its UUID
matches block zero. However, the saved transaction, physical OMAP and mapping
count differ from the current valid pair; the current anchor is also a different
transaction from that pair. The saved plan is demonstrably stale. The intervening iOS boot is the inferred
source of the change: the Linux trials performed no NAND writes. The binding refusal prevented use of unconfirmed object coordinates;
it is not a failure of the corrected free-queue ghost validator.

## Current state and next work

Native-only charging was normally restored at 300 mA input within the original
two-hour deadline, without a storage call or guard bypass. A later sample was
28%, 36.0 C and -43 mA: input admission is active, but sustained net-positive
charging is not established by that sample.

Refresh current checkpoint references from the fresh anchor before another
object plan. Reuse accepted capacity, GPT, queue wrap and full descriptor-scan
evidence; do not repeat them as capability discovery. The current storage epoch
is consumed. Any further NAND trial needs a fresh attended RAM boot. Avoid an
intervening iOS boot between reference capture and its consuming object trial,
or treat every saved checkpoint plan as requiring revalidation/refresh.
No filesystem mount, persistence or NAND write has occurred.

[Sanitized measurement](N71_S8000_APFS_OBJECTS_V2_BINDING_2026_12_02.json).
CPU observer source: `experimental/storage/n71-retained-object-binding-ro.c`;
its expected typed plan and physical geometry remain private compile headers.
