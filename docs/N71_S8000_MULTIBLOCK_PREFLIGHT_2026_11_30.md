# Multiblock image boot and preflight refusal — 30 November 2026

The owner-attended RAM boot of the six-Read candidate succeeded. Upload acknowledgement, exact N71/S8000 kernel, fresh key-only SSH over direct configured USB, all twelve runtime hashes and all112 frozen source hashes were verified. Storage and the helper stayed inert. Neither host nor guest NAND-attempt marker exists; no S3E owner or storage interface was created. **Zero new NAND Reads or Writes were issued.** This is a power-preflight refusal, not a multiblock transport result. [Sanitized measurements](N71_S8000_MULTIBLOCK_PREFLIGHT_2026_11_30.json).

## Observed charging and power

The guarded startup selector physically selected300mA/7,200s after waiting for its existing safe window. The unchanged native battery guard stopped at4.295V with rc-34, restored original input00 with rc0 and ended its one-shot worker. With original-input rollback verified and no pending worker, the inactive native module was normally removed. It was not rearmed. This observation qualifies startup selection and protective rollback only; positive sustained charging and the full lease duration remain unqualified.

Eight fresh samples over15.27s reported96%, Remaining Charge914,000–915,000uAh against learned Full Charge963,000uAh, Good health, configured USB and29.9C. The declared near-full eleven-window protocol requires916,674uAh; the minimum sample missed it by2,674uAh. Cell readings4.037–4.112V also included values above the unchanged strict4.1V ceiling. The first gate refusal was `near_full_energy_reserve`. No immediate qualification, attempt marker, module insertion or helper execution followed. Neither energy nor voltage limits were changed.

A separate reversible eighteen-second baseline check used display brightness0 and the powersave governor without touching charger registers. All six samples remained Discharging, mean-191mA (range-235..-145mA). Brightness1023 and schedutil were restored. This short window does not support recovering the required reserve under the original90mA input baseline.

## State and next step

The physical seventeen-Read/SQ-CQ-wrap acceptance remains current at0b55130. The16KiB transport, complete descriptor scan, newest complete checkpoint selection, mount and persistence remain open. The current preflight did not consume a NAND epoch or justify changing the accepted history.

Recharge in iOS, then use the same hash-pinned candidate for a new owner-attended RAM boot. Verify identity, absence of a consumed epoch, native rollback/no pending worker and both unchanged full and immediate power windows before the one six-Read execution. A prior refusal never authorizes automatically retrying NAND. The near-full300mA guard stop does not authorize repeated charging leases.

The image's prior2,039-test pass and the separately committed five near-full gate tests remain the recorded host evidence; no combined2,044-test run is claimed. This update changes documentation and measured state only. Raw logs, payloads/hashes, exact NAND coordinates, boot identifiers and SSH provisioning remain private.

## Recharge handoff state

Before restart the phone reported93%, with no storage owner, storage interfaces or attempt marker, native input restored and only RAM/system filesystem types mounted. Ordinary BusyBox reboot left the initramfs shell PID1 running. After independently rechecking those conditions, a direct kernel restart was requested; Linux USB disappeared, but iOS USB did not return within the observed40-second window. At that observation the physical screen/unlock state was pending owner confirmation. No further blind restart or USB reset followed. A requested restart is not recorded as a confirmed iOS boot or confirmed charging.

A subsequent owner-attended check confirmed the expected iPhone in iOS15.7.9 over USB. The battery service reports93%, BatteryIsCharging=true, ExternalConnected=true, FullyCharged=false and ExternalChargeCapable=false. These are service flags, not a measured sustained-current qualification. The return to iOS is now confirmed; recharge precedes the next attended RAM boot and unchanged power qualification. No new NAND attempt occurred.
