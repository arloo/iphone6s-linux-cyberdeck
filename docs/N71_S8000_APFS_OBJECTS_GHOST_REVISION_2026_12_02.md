# Free-queue ghost support and bounded transport completion — 2 December 2026

**Later physical result:** v2 booted and its initial3Reads refused a stale saved checkpoint after iOS. [Actual binding diagnosis](N71_S8000_APFS_OBJECTS_V2_BINDING_2026_12_02.md). The preparation below is historical; refresh references before another object plan.


The [first object trial](N71_S8000_APFS_OBJECTS_PHYSICAL_2026_12_02.md) performed five exact guarded Reads, accepted spaceman and refused the first free-queue root. CPU-only inspection of its already copied buffers confirms checksum, mapped identity/type/subtype/transaction range, node flags/level, TOC/free-space bounds and all root-footer checks. The old record decoder refuses the first entry. The leaf root has40keys; no raw key/value/identifier/coordinate/hash was exported. The original owner is nowref2/Live, including the diagnostic reference; NAND Read count stays5.

## Documented format feature

Apple's [B-Tree flags and offsets reference](https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf) permits a missing value at BTOFF_INVALID when the owning tree has BTREE_ALLOW_GHOSTS. In the space-manager free queue such a leaf record represents an implicit single-block extent. The first helper treated that sentinel as invalid unconditionally. This is a demonstrated missing supported-format case in the parser; the revised CPU-only witness will separately establish whether it explains this particular retained root.

The revision accepts the sentinel only for supported free-queue leaf records. Root permission comes from that root's footer; nonroot leaf syntax remains provisional until the mandatory graph check resolves its actual owning root and inherited policy. Another root cannot authorize an orphan/shared node. Index-node ghosts, invalid key offsets, wrong variable-value lengths, unsupported offsets, unordered/overlapping keys or values and ambiguous ownership still refuse. No payload address/value is interpreted for a ghost. Checksums, mapped object identity, last-modified transaction range, other object validation and all hardware guards are unchanged.

## Complete the fixed transport plan before CPU object interpretation

After the three-Read checkpoint binding succeeds, every remaining address is already fixed and privately bounded. The revised helper completes that same11-Read budget before interpreting any object, then validates all seven objects, inherited tree/reaper links and physical OMAP. It does not publish next references on a validation error. Failed/short I/O and an invalid initial checkpoint binding still abort without retry. A CPU format refusal can therefore no longer leave the known fixed-budget kernel client waiting for the next private bio. This preserves limits and does not qualify generic partial-I/O cleanup, controller DMA retirement or unrestricted storage.

The storage-driver binary and its actual source family/compile-time geometry are byte-identical to the first object image. Only the helper's parser/interpretation order and runtime hash entry change in the revised image; kernel/DTBs, native charger/profile, provisioning and private reference plan stay unchanged. No further NAND Read occurs in this consumed boot. The revised CPU witness is a separate observer with another ordinary permanently held original-owner reference, never a storage-owner reload/reset/release. A fresh attended RAM boot is still required for the remaining physical object-stage validation.

Before the revised CPU witness: all2,129host tests/HBPP/project checks pass, including eight new ghost-policy regressions and the real revised helper with failed/short I/O, failed initial binding, late invalid object and export failure. The revised static AArch64 helper and exact-kernel CPU witness are warning-free. The storage-driver binary is unchanged.

## Actual retained-root confirmation and revised image

The new CPU witness confirms that this root enables ghosts and contains31such records among40keys. The corrected decoder validates all40records withrc0; original header/checksum/identity and all geometry/footer checks remain valid, with unchanged buffers/state and zero additional NAND commands. This establishes the concrete cause and correction on already read data, not a new hardware attempt.

The revised private RAM image is28,362,394bytes, SHA256 `b7d570b8b9483cb624f42ae35c0c8331f7074282612b64ba761b38e4b91681c3`. All13 runtime hashes and exact boot/CPIO roundtrip pass. Compared with the first object image, only the helper and runtime manifest differ; the storage module, fixed reference plan, kernel/DTBs, charger/profile and provisioning are byte-identical. All2,129host tests/HBPP/project checks and warning-free builds pass. [Sanitized v2 candidate](N71_S8000_APFS_OBJECTS_V2_CANDIDATE_2026_12_02.json). The new image has not yet booted and complete physical object/OMAP validation is pending.
