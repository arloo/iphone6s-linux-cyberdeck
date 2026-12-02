# Complete APFS descriptor-area scan accepted — 2 December 2026

The unchanged prepared RAM image completed its first and only descriptor-scan attempt in the owner-confirmed N71/S8000 boot. One 4 KiB same-epoch container block-zero anchor and seventy 16 KiB Reads covered the entire privately bounded descriptor area without overlaps or gaps: **71 physical Reads, 1,150,976 bytes**. This advances beyond the already accepted capacity, GPT, paired descriptors, first queue wrap and multiblock transport; none of those tests was repeated as a separate discovery trial. [Sanitized measured acceptance](N71_S8000_DESCRIPTOR_SCAN_ACCEPTANCE_2026_12_02.json).

## Descriptor interpretation

The CPU-only helper validates the anchor and common container UUID, descriptor/data geometry, complete map/NXSB groups, checksums/headers, matching transactions and mapping bounds/uniqueness/nonoverlap/type requirements. It finds **140 descriptor-complete groups** and selects the newest, with **seven mappings and seven volume slots**. The selected group is neither wrapped nor multi-map; wrapped/multi-map parsing remains host-tested rather than a new physical case. Parsed references are retained privately as 184 bytes of metadata. Sector buffers are wiped; no raw payload, checksum/hash, UUID, coordinate or numeric object/transaction ID is published.

This selects the newest **descriptor-complete** group. Referenced ephemeral objects have not been read or validated; the newest fully usable/mountable checkpoint is therefore not yet established. Object-map/volume/tree access, encryption, general block service, filesystem mount and internal persistence remain pending.

## Exact transport and normal closure

All 71 exact CQEs pass CID/tag/SQID/modulo head/alternating phase checks. Both queues wrap four times, with 55 reused slots matching their prior completed images. All guarded independent arrivals (512 words for the anchor, 2,048 for each bulk Read), 71 private snapshots, 72 stability checks, 71 trusted Linux bios and 71 complete private user copies pass. There is no data/tag/backing reuse, Write command or retry. Loader and helper return zero.

Delete SQ/CQ passes exact completions. Normal shutdown returns rc0/CSTS9 after 1,409 polls; disable returns rc0/CSTS0 and BME is off. Five later retained-RAM observations, 50 ms apart, check all 71 transfers unchanged without hardware commands. The temporary block/character interfaces are removed. Original ownership remains ref1/Live and every original DMA/HMB/DART/NVMMU/data/SGL/snapshot/CPU allocation is held. The fourteen legacy post-disable predicates exactly match the previously accepted multiblock epoch; the conservative composite remains false because its HMB base/size predicates remain false. Global DMA retirement and memory release are not claimed.

## Power provenance and charging continuity

The earlier absolute-1-Ah admission refusal occurred before NAND and remains recorded. The owner then explicitly requested restoration of the accepted charging configuration and continuation. The same pinned native module was restored at 300 mA/7200 seconds: eight samples average +50.5 mA, seven positive and one negative, with Remaining Charge increasing 1,000 uAh and temperature 33.3 C. This does not claim uniform or sustained two-hour charging.

Before hardware, a distinct [exact-plan three-window protocol](N71_S8000_DESCRIPTOR_SCAN_ENERGY_PROTOCOL_2026_12_02.md) was declared/tested and committed as 4e68b6e54018690be1d5fb4af16d32b9fb0041a7. All 2,090 host tests, HBPP audit and project/evidence checks pass. The original full-reserve gates and historical outcomes are unchanged. The scan's frozen 71-Read plan uses a 720-second/1-A planning window (200,000 uAh), requiring three complete windows plus the unchanged 50%/electrical/gauge/temperature/timing checks. Fresh eight-sample and independent immediate admission pass after normal native-only rollback. No measured peak-current or endurance guarantee follows.

The native charger is resumed after storage closure at the same 300 mA, for 6,697 seconds remaining in its original two-hour deadline. It does not extend or automatically renew that deadline. Original native guards remain active; no storage-owner unload, release, reset or additional NAND command accompanies the restoration. Image SHA256 remains d3517ece7fa6e9accc52baa3a060c9582664e71466624a590282228a08f342cf, size 28,364,121 bytes, runtime source d37cfe5a4e5455fbb00f85553837d9942fa6b2da. Kernel/DTBs, module/helper and all twelve runtime hashes are unchanged; only host admission was added.

## Next new work, without repeating accepted milestones

Validate the selected checkpoint's referenced spaceman/reaper objects and physical object map, then the volume/tree/encryption path required for a usable filesystem. The private next-read metadata is saved; the selected spaceman and reaper each occupy one block. A new prepared image/explicit plan and fresh attended boot are required for new NAND commands. This 71-Read epoch is consumed and must not be reloaded, reset, retried or force-unloaded. Historical report language is dated evidence, not an instruction to requalify completed capacity/GPT/ring/multiblock/descriptor gates.

Post-resume independent observation: eight samples average **+16.375 mA** (four positive, four negative), RC unchanged over the short window; all ten fresh native monitors read VBUS4.9V at300mA. Last sample is61%, Good/Charging,+47mA,33.3C and3.984V. Original S3E ownership stays ref1/Live with interfaces absent and no additional NAND command. This is measured short-session support, not uniform positive current or full-duration endurance.
