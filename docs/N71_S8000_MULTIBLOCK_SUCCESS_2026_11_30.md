# N71/S8000 physical16KiB multiblock Read acceptance — 30 November 2026

One fresh owner-attended RAM epoch completed the declared six-command qualification: four independent4KiB reference Reads and two16KiB Reads of their combined span. Every4KiB slice in both bulk results matches its same-epoch reference, including the last slice; both complete16KiB copies agree. This qualifies the bounded four-sector Read transport needed for the next descriptor scan. [Sanitized measured acceptance](N71_S8000_MULTIBLOCK_ACCEPTANCE_2026_11_30.json); [predeclared protocol](N71_S8000_MULTIBLOCK_TRIAL_2026_11_30.md).

## Provenance and unchanged startup procedure

The owner used the restored established sequence: verified Pongo, then the prepared RAM image. The new boot is distinct from both the previous multiblock preflight-refusal epoch and the accepted CQ-wrap epoch. Exact N71/S8000/kernel, direct configured USB, fresh pinned key-only SSH, all twelve runtime hashes, all five component hashes and all112 frozen image source hashes pass. The host image hash remains41cf4f7c7d49a4fc9a9ea96dfa86ee8bed8075641002d766d652309d7bdd3407,28,325,521bytes, runtime sourcee316644eae7dfd4520735094662d8b0d7caf987e. This manual upload has owner confirmation and independent runtime attestation; no fresh upload-ACK log is claimed.

The native-only original-input rollback and absence of a pending startup worker were verified before storage execution. The original `multiblock-6` full-reserve protocol passes both the eight-sample window and immediate recheck, with minimum14whole planning windows. The near-full alternative was not used. The boot initially reported90%, Remaining Charge1,172,000uAh and learned Full Charge1,308,000uAh; a100% requirement was neither applied nor needed. Storage/helper remained inert until the one explicit execution; neither a charging experiment nor another NAND attempt was added.

## Exact data and software-delivery observations

| Commands | Bytes each | CID/tag/head | Changed64-bit words each | Complete guards |
|---|---:|---|---:|---|
| Four reference Reads | 4,096 | 1..4 | 512 | intact |
| Two bulk Reads | 16,384 | 5..6 | 2,048 | intact |

All six CQEs have exact status0001, SQID1 and the required CID/tag/head sequence. The kernel summary is rc0, issued6, accepted6, snapshots6, stability_checks7, singles4, bulk2, bulk_bytes16384, all_reference_slices_equal1, bulk_repeats_equal1 and unique_tags6. No tag or data allocation is reused; all32KiB data extents keep their full guards. This plan does not add a queue-wrap claim; the [previous seventeen-Read SQ/CQ-wrap acceptance](N71_S8000_CQ_WRAP_SUCCESS_2026_11_27.md) remains valid history.

The trusted block path admitted and delivered exactly six bios, completed six private client requests with rc0 and private equality1, and rejected no valid plan step. The root-only RAM-character path copied all six payloads and removed its node. The actual helper reports `MULTIBLOCK_PREAD_PASS` with reference_slices_equal1, bulk_repeats_equal1, writes0, no payload/hash export, no descriptor validation and no filesystem mount. Module loader and helper process both return0. Public block access and Write capability remain disabled.

## Normal stop and retained ownership

SQ and CQ delete each post one exact valid completion, rc0, with no NVM I/O in the delete phase. Normal shutdown returns0/CSTS00000009 after1,960polls; disable returns0/CSTS00000000 and PCI BME is off. Five later retained-RAM observations at50,000us intervals check all six transfers unchanged, without issuing hardware commands. Block and character interfaces are removed.

The conservative legacy post-disable composite remains false: its complete fourteen-predicate set matches the prior accepted CQ-wrap witness, including the unchanged ANS HMB base/size predicates. Controller-stop observation and Identify-inner checks pass. These results do not independently prove global DMA retirement. Every original DMA/HMB/DART/NVMMU/data/snapshot/target allocation remains held, the original module stays ref1/Live and BAR0 remains quarantined. No same-epoch retry, forced unload, reset or backing release follows.

## Current boundary and next hardware epoch

This is transport acceptance across the declared16KiB span. It does not scan the whole descriptor area, bind a new same-epoch block-zero UUID, choose the newest complete checkpoint, validate mapped filesystem objects, decrypt, mount, persist or write NAND. The next step is a bounded complete descriptor scan with that binding and complete-group validation, using a new attended RAM epoch and fresh once-only qualification. No additional NAND command is authorized in the consumed six-Read epoch.

Postflight is Good at90%,30.4C and3.980V, with Remaining Charge1,168,000uAh and learned Full Charge1,308,000uAh. This is a short postflight measurement, not sustained charging or full-lease qualification. The image's2,039-test evidence remains valid; this documentation update does not claim another full-suite run. Exact boot identifiers, private NAND bounds, payloads/checksums/hashes and SSH provisioning remain private.
