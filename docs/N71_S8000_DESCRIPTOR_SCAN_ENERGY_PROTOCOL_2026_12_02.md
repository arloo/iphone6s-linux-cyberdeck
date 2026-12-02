# Exact-plan descriptor scan energy admission — declared 2 December 2026

The owner explicitly requested restoration of the previously accepted Linux charging profile and continuation toward internal storage, without duplicating accepted hardware tests. The unchanged native module was restored at 300 mA/7200 seconds after verifying the same boot, runtime hashes, direct 500 mA USB, original-input rollback and absence of storage activity. Eight subsequent samples average +50.5 mA (seven positive, one negative), Remaining Charge increases by 1,000 uAh and temperature is 33.3 C. This is a short positive-balance observation, not sustained full-lease qualification. The existing native electrical/thermal/VBUS/rollback guards are unchanged.

## Distinct, predeclared admission

The previous absolute-1-Ah gate and its [pre-NAND refusal](N71_S8000_DESCRIPTOR_SCAN_PREFLIGHT_2026_12_02.md) remain unchanged historical evidence. The new CPU-only `apfs-descriptor-scan-energy3x` protocol uses the actual frozen request count: at most 127 Reads, 120 seconds setup/stop plus eight seconds per Read, rounded up to a minute at an assumed 1 A. Remaining Charge must cover at least three complete model windows. For the frozen 71-Read plan the model is 720 seconds/200,000 uAh; the minimum absolute reserve is therefore 600,000 uAh. The 127-Read upper bound requires 950,001 uAh. These are planning assumptions, not measured peak-current or endurance limits.

Reported and RC/FCC-derived reserve must both remain at least 50%, with agreement within two percentage points, eight fresh stable samples over 10–40 seconds, Good health, configured direct USB, cell 3.6..<4.1 V, temperature 10..<35 C and absolute measured idle current at most 500 mA. Remaining/full-charge drift limits stay 5,000/1,000 uAh. Exact integer measurements, finite strictly spaced timestamps and known gauge status remain mandatory. No forged or normalized gauge inputs are used. The old full-reserve gates, source files and historical tests are preserved.

The native input module must complete normal removal with original input00/rc0 before the full window. An independent immediate sample and all original source/image/board/boot/USB/key-only-SSH/unused-attempt checks remain mandatory. There is no same-epoch NAND retry. The once-only command plan, module/helper, image, unique retained data allocations, CQ/SQ validation, stop sequence and original-owner retention are unchanged. This host admission revision does not rebuild or alter the RAM image or claim a mountable filesystem.

## Charging continuity

Charging restoration is explicitly authorized by the owner. Its original two-hour deadline is recorded before the storage preparation. If the charger is briefly removed for the trial, only its independent native module may resume afterwards for the remaining original lease time, with the same hash, 300 mA input, entry checks and native guards. No automatic renewal, extension past that deadline, guard bypass, storage-owner unload or DMA release is allowed. A failed storage call is collected without retry. A guard stop remains a stop; admission and restoration must not conceal it.

## Next new hardware result

Run the complete same-epoch block-zero/descriptor scan and CPU-only group selection once if fresh admission passes. Reuse accepted capacity, GPT, map/superblock pair, first SQ/CQ wrap and 16 KiB transport evidence. Referenced ephemeral objects and object-map/volume/tree access remain later read-only validation; descriptor completeness alone cannot close mounting or internal persistence.

## Host validation before hardware

All 2,090 host tests pass, including seven new exact-energy/boundary/schema/electrical tests and the preserved legacy refusal tests; HBPP audit and project/evidence validation pass. The hardware call has not been made at this predeclared commit. No kernel/helper rebuild is needed because only this host admission protocol is added.
