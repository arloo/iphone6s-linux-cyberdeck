# Codex migration checkpoint — 2 December 2026

This handoff changes the execution environment, not the hardware qualification.
The project remains in its existing Dell directories. The ChatGPT conversation
is not automatically imported into a new CLI session; these files and the Git
ledger supply the durable operational context.

## Hardware source of truth

Latest measured result: `53d4ae26c546a7b58f6ea6a210a72056031f2f32`.
Read [the physical report](N71_S8000_FIVE_OBJECTS_PHYSICAL_2026_12_02.md),
[its sanitized measurement](N71_S8000_FIVE_OBJECTS_PHYSICAL_2026_12_02.json),
and [the canonical acceptance ledger](N71_S8000_STORAGE_ACCEPTANCE_2026_11_23.md).

The exact image used source `66ff80c3cb63bb508de164dafaaf021313179c4a`,
SHA256 `35f18cea82b62397aae44c02191bbfa7c4615003ad8a945cecefab6f6e80a0c6`,
28,362,334bytes. Nine4KiB Reads have exact CQEs, guarded snapshots, ten stability
checks, all bios/private copies and normal shutdown (CSTS9then0) accepted.
The five mapped ephemeral objects pass checksum/identity/local bounds and their
mapped-reference graph, including136ghost records. OMAP was read but fails
checksum/type/identity and has zero header transaction; no next-tree/volume
metadata export or whole-filesystem acceptance follows. Cause is unresolved.
A stale/reclaimed physical reference is only a hypothesis. The nine actual
copied Read coordinates were independently compared to the frozen plan: all
match. Do not weaken the parser or claim an addressing bug without evidence.

Current consumed epoch: original ownerref2/Live, interfaces removed, all backing
retained. A CPU-only observer copied all9targets twice50ms apart, confirming
unchanged state/guards and the reference graph with no extra NAND command.
No further NAND/reset/forced unload/release in that epoch. A reboot destroys
its RAM; the migration backup preserves files/logs/parsed metadata, not a
restorable device-RAM image. Preserve the running phone unless the next step
explicitly requires a fresh attended boot.

## Earlier measured milestones — do not repeat as capability discovery

-64GB namespace (15,625,000x4096), primary GPT and all128entries accepted.
-Checkpoint pair and local trusted bio/private user-copy paths accepted.
-First queue wrap:17Reads, `0b55130c393d03895ef02779bbadb5125bddecb6`.
-Mixed6Read transport, including two16KiB Reads: `8be9228a7dcdc8cf8e130651f2d43a4404166ba5`.
-Complete descriptor scan:71Reads,140complete groups, newest-complete selection,
 fourSQ/CQwraps/55prior-slot checks, normal stop; `19f33d702f9c8242cb39cfe3a6a740a52e93f3a3`.
-First object trial:5Reads and initial ghost-parser refusal, then retained-CPU
 proof of31ghosts. Parser correction `99556b5e146b0f8e024658100fd2b753d851b742`;
 v2 candidate `005f9b108608d11562f5b033986b02edc55a486d`.
-V2 consumed3Reads: stale binding after iOS; `73d477b7707493dcc1ebeec3a8c05b290105afb3`.
-Current valid pair was extracted CPU-only from those same3copies and has5maps.
 Block zero is an older fallback with zero live descriptor/data lengths. It
 cannot locate the newest group. This pair was not claimed globally newest.
-Nine-Read candidate `66ff80c`, measured five-object/graph result `53d4ae2`.

## Power and owner preferences

The owner explicitly rejects arbitrary100%/50% waits and allows work below50%
and temperatures up to38.8C. The implemented exact-nine/eleven protocols use
explicit low-SOC/warm opt-ins,20%reported and RC/FCC minimum, three conservative
240s/1A windows (200,001uAh absolute reserve),10<=T<37.5C, electrical/gauge/USB
checks, native baseline rollback and immediate requalification. These facts
are distinct: the implemented protocol was not widened to38.8C. Historical
full-descriptor admission has its own different budget; do not silently inherit
or lower it. Native startup/normal-resume uses37.5C; kernel emergency protection
is separate. No universal1Ah reserve or blanket50% requirement applies.

Native input profile300mA was restored within the original two-hour deadline,
without touching storage. Latest result-report sample24%,37.1C,-104mA was net
discharging. Fresh private handoff capture supersedes stale telemetry. Never
call input admission stable net charging. Never renew a failed/expired guard
lease, bypass VBUS/thermal protection or reset storage to change charging.

## Next technical objective

Resolve a usable physical OMAP reference/header and then its tree before volume
lookup. Determine the next current-descriptor selection step from existing
proven code and source evidence. Do not blindly replay a consumed image.
If references change through iOS, revalidate/refresh selection. A local complete
pair and valid ephemeral subset do not prove a usable physical OMAP.

A proposed90s deadline descriptor-refresh helper and separate power policy were
explicitly withdrawn after owner feedback. Their unpublished draft was moved
out of Git. It is not the active plan, not an accepted image, and must not be
resumed merely because draft artifacts exist in a private directory.

## Boot, privacy and working environment

Use the existing parent `scripts/pongo-once-without-mfi-reload.sh run` in an
attended owner terminal, with the established temporary fwupd isolation when
needed; then upload the exact frozen RAM image using pongoterm. The narrow
USB-port recovery helper is a conditional recovery tool, never a routine reset
of a live Pongo/Linux session. Pongo binary hash/proven wrapper were checked;
keep them unchanged. No avvia charge-proof gating or new boot method.

Exact live kernel: `7.3.0-rc1-n71-batt2-g68aadac820d0-dirty`, AArch64,16KiB pages.
Strictly pinned key-only USB SSH helper and its config stay owner-private.
Never fall back to Telnet or copy secret files/raw NAND into prompts.
Full project files and private dependency references remain on the Dell;
private backups must never be published with this public repository.

Initial Codex action: read this handoff and private parent instructions; verify
Git and saved evidence, then report the precise boundary and next OMAP action.
No automatic boot/reboot/USB/NAND action during this migration audit.
