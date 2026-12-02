# Owner-authorized reserve policy for the selected-object trial

The owner explicitly requested proceeding below the historical 50% threshold.
This changes only host admission for the existing eleven-Read object plan;
the v2 RAM image, storage driver, parser, private plan and charging profile are unchanged.

The object gate requires explicit boolean authorization. Without it, the prior
50% policy remains. With it, both reported SOC and RC/FCC must be at least 20%,
with their existing consistency check, and measured remaining charge must still
cover three complete conservative model windows. Eleven Reads budget 240 s at
1 A per window: 66,667 uAh per window and at least 200,001 uAh in reserve.
No external charger current is credited to this budget. The unchanged historical
descriptor protocol continues to require 50%.

All other gates remain: eight stable samples, immediate requalification, native
charger baseline rollback before I/O, temperature 10 <= T < 35 C by default, cell voltage
3.6 <= V < 4.1 V, idle current magnitude <= 500 mA, healthy coherent gauge,
configured direct USB, source/image/plan binding and one attempt per fresh boot.
Charging is not evidence that these other gates pass. This is a declared planning
model, not a measured peak-current or endurance qualification.

This policy revision alone records no NAND trial success. No NAND write,
mount, storage-owner release, same-epoch retry or charging-guard bypass is authorized.

## Explicit warm-trial authorization

The owner subsequently authorized proceeding with the warm battery. A separate
boolean opt-in admits 10 <= T < 37.5 C for this same bounded eleven-Read trial.
This ceiling follows the unchanged runtime startup/normal-resume charging guard.
The owner-mentioned 38.8 C is not adopted as an operational threshold. The native
charger kernel guard, startup profile, storage transport and actual RAM image are
unchanged. Default object and historical descriptor admission remain below 35 C.
No external charger current is credited and no hardware guard is bypassed.
