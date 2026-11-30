# N71/S8000 mixed 4 KiB/16 KiB Read qualification — 30 November 2026

## Question and reused acceptance

Physical acceptance [0b55130](N71_S8000_CQ_WRAP_SUCCESS_2026_11_27.md) establishes seventeen exact single-sector Reads, one SQ/CQ wrap and the first phase-zero completion with distinct tags/buffers. Complete GPT and matching APFS checkpoint descriptors remain accepted history. The full descriptor area exceeds the existing 127-fresh-data-tag budget when read one sector per command; private bounds show that four-sector commands could fit a future complete scan without active data/tag reuse.

This candidate asks whether one Read can return **four 4 KiB sectors (16 KiB)** with full extent integrity and independent guards. It does not rerun a discovery milestone. It was built/tested on 27 November and finalized on 30 November after rechecking all 112 recorded source hashes, image/module/helper/guard hashes and every runtime-manifest entry. **Physical six-Read acceptance is now recorded** in the [measured report](N71_S8000_MULTIBLOCK_SUCCESS_2026_11_30.md). The seventeen-Read queue-wrap checkpoint remains accepted history.

## Fixed six-command plan

| Step | Private relative selection | Bytes | Zero-based NLB | Distinct CID/tag |
|---|---|---:|---:|---:|
| 1 | S0 | 4,096 | 0 | 1 |
| 2 | S1 | 4,096 | 0 | 2 |
| 3 | S2 | 4,096 | 0 | 3 |
| 4 | S3 | 4,096 | 0 | 4 |
| 5 | S0..S3 | 16,384 | 3 | 5 |
| 6 | S0..S3 | 16,384 | 3 | 6 |

The first four commands provide same-epoch independent sector references. Each 16 KiB result must match all four 4 KiB references, including its last slice; both bulk results must also agree across the full 16 KiB. The host binds the complete four-sector span to the previously accepted private GPT/container bounds. Real sector/partition addresses and parsed references stay private. Six CQEs must match the exact status, CID, SQID and SQ head; this shorter plan adds no new queue-wrap claim.

`n71_s3e_multiblock_once.c` selects the mutually exclusive, default-off `N71_MULTIBLOCK_PLAN`. Its distinct module name prevents use of an old four-/seventeen-target observer ABI. Explicit `ans_ro_multiblock_once=1` requires the existing armed/block/probe/private-span gates before board/PMGR access; incompatible single, tail, legacy-series or compile-time plans refuse. NVM opcode remains Read, existing flags remain 32, and only the selected bulk commands change NLB to3.

## Memory, staging and delivery

Every command has its own 32 KiB physically contiguous data allocation,16 KiB SGL,32 KiB CPU snapshot and32 KiB CPU bio target. Four singleton payloads leave 28 KiB guards; the two bulk payloads leave 16 KiB guards. Entire data allocations are marked, DMA-mapped and synchronized using the same32 KiB extent, so guard observation includes the complete allocated range. The 16 KiB Linux host-page size is checked at compile time. Payload FlatDMA translation must not be confused with the separately mapped DART SQ/CQ leaves.

Single commands stage one 4 KiB PFN; bulk commands stage four consecutive4 KiB PFNs and TCB page count 4. TCB tag zero and all unused slots remain unchanged. Complete two-page ownership ranges, foreign exclusions, address limits and every preimage are validated before zeroing/publishing. TCB counts are published last, followed by the existing owned pre-BME invalidation. The larger TCB/SGL transfer was a pretrial hardware hypothesis. The new physical acceptance qualifies only this bounded four-sector staging and transfer; host results alone do not qualify other shapes.

The Linux bio and root-only RAM-character interfaces admit exactly the current step's offset/length. General disk opens and partition probing remain denied; Write/flush/discard, wrong sizes, extra requests and reordered offsets refuse. The new static helper accepts only `--multiblock FIRST LAST RELATIVE`, verifies a RAM-backed /dev directory and exact root-owned character node, performs both negative preads, then exactly six real preads. It wipes all private buffers and removes its RAM node. Failed/short Reads have no retry. All sixteen-kilobyte copies are bounded by the validated private CPU target; data bytes/checksums/hashes and APFS identifiers are never printed.

Every DMA/SGL/snapshot/target/HMB/DART/NVMMU allocation and original owner remains held after any result. Only pre-epoch CPU shadow allocations and completed software bio/disk objects use the existing cleanup path. A valid CQE and later RAM witness do not authorize global DMA retirement or release.

## Native startup profile and RAM packaging

The accepted base image is the physically verified CQ-wrap image. The new image SHA256 is `41cf4f7c7d49a4fc9a9ea96dfa86ee8bed8075641002d766d652309d7bdd3407`; size28,325,521 bytes. Only five CPIO payloads change: inert storage module, private helper, startup selector, explicit charge-profile token and runtime hash manifest. No entry is added. All other rootfs records, complete boot/kernel/DTB prefix, firmware and private provisioning remain identical. All twelve runtime hashes and gzip/CPIO reconstruction pass; no obsolete component hash remains pinned in text entries. [Sanitized candidate](N71_S8000_MULTIBLOCK_CANDIDATE_2026_11_30.json).

The image selects `n71-owner-two-hour-300ma-v1`: the already physically exercised native 300 mA/7,200s parameters. The small host-tested selector preserves explicit legacy 500 mA-token handling and refuses unknown, nonregular or symlink profiles without executing their contents. Defaults and existing profile capacity/voltage thresholds are preserved. Native charger binary and all cell/thermal/VBUS guards remain byte-identical; finite expiry and no automatic renewal remain. Selection through this new startup image and protective rollback are now physically observed; earlier mixed net-current samples do not establish sustained positive battery charging or full two-hour endurance. Storage and helper stay inert at boot.

## Fresh boot and predeclared power gate

A fresh owner-attended RAM boot is required. The launcher checks image size/hash and all private guard hashes. From iOS it verifies the intended N71/S8000, encrypted/finished backup, active charge and at least 15%. From the known consumed CQ epoch it uses frozen accepted runtime/component hashes, exact boot identity, held ref1/Live owner, absent storage interfaces and fresh power samples; only the independent native charger may be normally removed with verified original-input rollback before physical DFU. It never unloads the original S3E owner or backing.

Recent candidate-bound iOS/Linux proofs support same-port DFU/Pongo continuation. A separately attested Linux handoff can construct an already-entered-DFU/Pongo witness from original recent power data, exact DFU identity and matching host USB chronology. Its maximum age remains 900 seconds from the real observation; rerunning the command does not refresh stale evidence or invent native rollback. The private host mocks cover normal Linux cleanup ordering, bad power/identity, same-port continuation, both observed boot modes and stale evidence. The established attended Pongo wrapper and temporary fwupd isolation/restoration are retained; the owner performs physical buttons.

After boot independently attest a new exact board/kernel/USB/key-only SSH epoch, upload acknowledgement, all twelve runtime and component hashes, source-bound private plan and unused attempt budget. The new named reserve protocol `multiblock-6` preserves the 300-second/1A planning window (83,334 uAh rounded up), at least ten reserve windows, at least 1,000,000 uAh and 50% reported/RC-FCC sanity floors, agreement within 2 points, eight increasing stable samples over 10–40 seconds, Good health/configured USB, 3.6..<4.1V, 10..<35C and idle-current magnitude at most 500 mA. An immediate independent sample and verified normal native-only rollback are required. This pure CPU gate cannot rearm the charger or qualify endurance; existing four-Read and CQ-wrap protocols are unchanged.

## Required physical outcome and remaining scope

Accept only six exact CQEs, full guarded 512/2,048-word arrivals by step, six snapshots, seven core stability passes, all reference/bulk comparisons, six trusted bios and six full private user copies. Require exact SQ/CQ deletion, normal shutdown/disable, BME-off, interface removal and five later retained-RAM observations across all six transfers. Preserve any conservative legacy whole-pilot result and all retained backing. No same-epoch retry, forced unload, reset or DMA release follows success/failure.

The complete 2,039-test suite passes: ten new tests execute the actual wire/core, transactional SGL staging, per-word guards, cache/snapshot/comparison runtime, two-page ownership claim, bio admission, kernel character copy and actual helper with mocked system calls. Coverage includes all 16-bit statuses, all command-byte mutations, failed stages, every dirty selected TCB byte, guard/foreign overlaps, late changes, invalid request sizes/orders, failed copies, failed/short Reads and output privacy. Three selector tests and the explicit multiblock power-budget test pass; accepted legacy-mode regressions remain intact. ARM64 module and static helper builds are warning-free.

The accepted physical result qualifies the bounded16 KiB transport needed by a later complete descriptor scan. It would not itself scan the full area, compare a same-epoch block-zero UUID, select the newest complete checkpoint, validate mapped filesystem objects, decrypt, mount, persist or write NAND.

## Pre-attempt near-full energy alternative

A separately recorded [near-full eleven-window admission](N71_S8000_MULTIBLOCK_NEAR_FULL_POWER_2026_11_30.md) handles smaller learned Remaining/Full Charge counters. It is declared and host-tested before any NAND attempt, preserves every electrical/gauge/timing limit, requires90% SOC plus916,674uAh and the same guaranteed eleven whole planning windows as the original1Ah floor. The original `multiblock-6` gate remains unchanged. Image, module, helper and native guards are unchanged.

## Observed owner-attended boot and unchanged preflight refusal

The candidate physically booted with all runtime hashes verified. The startup300mA battery guard restored original input and its worker ended. The complete eight-sample power window then refused on Remaining Charge below916,674uAh; some samples also exceeded the strict4.1V ceiling. No attempt marker, storage module insertion, helper execution or NAND Read followed. A short display-off/powersave check still discharged and restored its settings. See the [physical preflight report](N71_S8000_MULTIBLOCK_PREFLIGHT_2026_11_30.md). A subsequent new owner-attended epoch passed the original full-reserve protocol and completed all six Reads; the earlier refusal remains recorded history.

## Accepted physical outcome

The one fresh execution passes all six CQEs,512/2,048-word arrivals and guards, six snapshots/seven stability checks, both full reference comparisons, six bios/user copies, SQ/CQ deletion, normal shutdown/disable, BME-off and five retained-RAM observations. Legacy post-disable predicates match the previous accepted CQ epoch; all original ownership/backing stays held. See [physical report](N71_S8000_MULTIBLOCK_SUCCESS_2026_11_30.md) and [sanitized acceptance](N71_S8000_MULTIBLOCK_ACCEPTANCE_2026_11_30.json). No full descriptor scan, mount, Write or same-epoch retry follows.
