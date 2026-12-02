# Hardware-first roadmap — current storage reviewed 2 December 2026

The [canonical storage ledger](N71_S8000_STORAGE_ACCEPTANCE_2026_11_23.md) leads hardware scheduling. **Do not repeat accepted capacity, GPT, trusted bio/user copy, descriptor-pair, SQ/CQ-wrap, 16 KiB transport or complete descriptor-scan tests as discovery.** Dated reports preserve historical boundaries; they do not override the latest measured result.

Latest storage acceptance: **71 physical Reads cover the whole descriptor area**, with a same-epoch block-zero/UUID anchor, 140 validated descriptor-complete groups and newest-group selection. All exact CQEs, four queue wraps/55 prior-slot checks, guarded data/copies, normal stop and five retained-RAM observations pass. Original owner/ref1 and all backing remain held; interfaces are removed. [Physical report](N71_S8000_DESCRIPTOR_SCAN_SUCCESS_2026_12_02.md), [sanitized acceptance](N71_S8000_DESCRIPTOR_SCAN_ACCEPTANCE_2026_12_02.json).

**Next new storage work:** boot the [ghost-corrected v2 object reader](N71_S8000_APFS_OBJECTS_GHOST_REVISION_2026_12_02.md). Spaceman and the first free-queue root now pass local structural validation; the root's31ghosts were validated from unchanged retained RAM without new NAND, keeping Read count5. Other five mapped objects and physical OMAP remain unread. The interrupted epoch retainsCSTS7/masters-off/all backing/ownerref3: no reset/release/NAND retry. The revised helper finishes the same fixed11-Read transport before CPU interpretation; storage binary/profile/geometry are unchanged,2,129host tests pass and complete physical validation awaits a fresh attended RAM boot. Capacity/GPT/ring/multiblock/full-descriptor discovery remains completed.

Charging is restored to the same guarded 300 mA finite profile, resumed after the scan within its original two-hour deadline. Short net-positive observations are accepted; sustained full-lease/full-charge operation remains unqualified. The [exact-plan three-window energy protocol](N71_S8000_DESCRIPTOR_SCAN_ENERGY_PROTOCOL_2026_12_02.md) supersedes the fixed 1-Ah admission only for this named new scan protocol; prior gate refusals remain recorded. No 100% charge requirement is imposed.

Active target: **N71 / Samsung S8000**. N71m / S8003 remains deferred until compatible hardware is available. The broader product qualification tasks below retain their own scopes and do not reopen accepted storage gates.

## Achieved on physical N71

- RAM boot, framebuffer UI and USB recovery access.
- Automatic Z2 touchscreen initialization, genuine single-contact and simultaneous two-finger EVDEV input.
- Native BCM4350C5 Wi-Fi: PCIe, translated DART DMA, Linux MSI, brcmfmac, WPA2, DHCP, DNS, Internet and checked 1 MiB transfer.
- Managed Wi-Fi runtime with verified load/unbind/unload and complete power-domain cleanup.
- Bluetooth LE/classic discovery, controlled Dell pairing/bonding and 65,536-byte encrypted L2CAP transfer with Wi-Fi active.
- Battery telemetry and monitored charging with a finite guarded USB input lease.

## Next: make the verified session reproducible after boot

1. Assemble an owner-private RAM candidate containing the pinned Wi-Fi runtime, BlueZ/D-Bus, credentials and existing pairing state. Preserve the known-good recovery image and USB access.
2. Validate startup idempotence and service recovery in the current session, then inspect the offline image/component differences.
3. Qualify a supervised new RAM boot: touch, USB, charging, automatic Wi-Fi association/DHCP and restored Bluetooth controller/bond state. Startup source alone does not satisfy this gate.
4. Repeat the encrypted Dell transfer after service restart and after a new boot, with native Wi-Fi traffic in parallel.

The Dell is the currently available controlled Bluetooth peer. Keyboard/mouse HID tests are deferred until a real peripheral is available. A successful Dell L2CAP test must not be relabeled as a HID or audio result.

## Remaining qualification

- Authenticated key-only SSH and Telnet closure **passed in the current RAM session**; fresh-boot recovery and host-key continuity are pending: [physical cutover](N71_USB_SSH_CUTOVER_2026_11_16.md).
- Touch edge accuracy, latency, stuck-contact checks and repeated-boot endurance.
- Longer concurrent Wi-Fi/Bluetooth traffic, 5 GHz association, reconnect/recovery and idle behavior.
- Power management: suspend/resume and sustained charging/full-charge behavior. The explicit research profile is finite, up to two hours, with no automatic renewal; full-duration expiry remains unqualified.
- HID input, A2DP playback and LE application profiles when appropriate devices are available.
- GitHub Actions activation remains separate from local tests; the template is prepared, no remote CI success claimed.

See [current state](PROJECT_STATE_2026_11_16.md), [hardware matrix](HARDWARE_STATUS.md), [machine-readable results](../manifests/test-matrix.json) and the [historical roadmap](history/ROADMAP_BEFORE_2026_11_16_REFRESH.md).

## Product delivery beyond hardware bring-up

The target remains the handheld cyberdeck described in [product architecture](CYBERDECK_VISION_AND_ARCHITECTURE.md). Successful radios and touch are prerequisites, not the whole product.

| Workstream | Entry point | First acceptance result |
|---|---|---|
| Integrated boot | [#4](https://github.com/arloo/iphone6s-linux-cyberdeck/issues/4) | Reproduce the verified session after a fresh RAM boot |
| Recovery security | [#7](https://github.com/arloo/iphone6s-linux-cyberdeck/issues/7) | Key-only USB SSH and tested Telnet cutover |
| Touch console | [#6](https://github.com/arloo/iphone6s-linux-cyberdeck/issues/6) | On-screen keyboard, terminal and job stop/results using touch only |
| Targeted Kali | [#5](https://github.com/arloo/iphone6s-linux-cyberdeck/issues/5) | Signed ARM64 subset, controlled TCP assessment and bounded capture on the phone |
| Power/endurance | [#8](https://github.com/arloo/iphone6s-linux-cyberdeck/issues/8) | Measured thermal/charging/idle policy and agreed endurance window |

The Kali environment retains the tested N71 kernel. Package installation, monitor mode, injection, USB host accessories and HID gadget capability have distinct prerequisites and must never be inferred from each other. See [Kali gates](KALI_ARM64_INTEGRATION.md) and [proposed package profiles](../manifests/kali-tool-profiles.json).

The original touch/Wi-Fi/Bluetooth issues [#1–#3](ISSUE_STATUS_2026_11_16.md) now track remaining qualification, with completed bring-up explicitly checked. **Server-side AI briefings (mail/calendar/authorized messaging), a touch TODAY view and standalone writable internal data storage are mandatory product requirements**, not optional cosmetic integrations. [Detailed current acceptance and storage findings](COMPANION_BRIEFING_AND_STORAGE_2026_11_16.md).

## Current-session progress after the product review

Startup idempotence and controlled recovery of four userspace daemons now pass. The native dashboard/PTY/on-screen keyboard runs on the phone, with native selftest and framebuffer-readback checks; real finger typing remains an acceptance task. A separate integrated RAM candidate is built and pinned, not booted. Display reduction and a short resource/network observation are recorded in [session evidence](N71_SESSION_FINALIZATION_UI_POWER_2026_11_16.md). Kali, endurance, suspend and **fresh-boot** SSH recovery remain unqualified. Subsequent current-session SSH cutover, native TODAY briefing and Dell-backed ext4 NBD laboratory read/write have since passed; see [companion/storage scope](COMPANION_BRIEFING_AND_STORAGE_2026_11_16.md).

Power-off product gate added at session closure: the current kernel reports no registered hardware power-off handler; its normal POWER_OFF syscall falls back to HALT. The RAM PID1 shell also ignores ordinary request-to-init poweroff. Qualify a board-supported electrical shutdown path separately before unattended use. [CPU-only capability result and observed halt handoff](N71_S8000_SESSION_CLOSE_2026_11_26.md).
