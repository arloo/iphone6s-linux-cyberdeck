#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only, predeclared energy admission for the unchanged descriptor image.

This distinct protocol replaces neither historical gates nor their results.
It budgets three complete 1 A windows of 120 s plus 8 s per exact planned Read,
rounded up to a minute, while retaining the electrical/gauge/50% checks.
Native-only baseline rollback is separately mandatory before NAND execution.
No measured peak-current, endurance, charger control or NAND authority follows.
"""
import math


def qualify(samples, *, planned_reads, native_rollback_verified=False):
    return _qualify(samples, planned_reads=planned_reads,
                    native_rollback_verified=native_rollback_verified,
                    minimum_percent=50)


def _qualify(samples, *, planned_reads, native_rollback_verified, minimum_percent,
             maximum_temperature=350):
    if type(maximum_temperature) is not int or maximum_temperature not in (350, 375):
        raise ValueError('unsupported_temperature_policy')
    if type(minimum_percent) is not int or minimum_percent not in (20, 50):
        raise ValueError('unsupported_reserve_policy')
    if native_rollback_verified is not True:
        raise ValueError('native_rollback_required')
    if type(planned_reads) is not int or not 2 <= planned_reads <= 127:
        raise ValueError('bounded_request_count_required')
    duration = ((120 + 8 * planned_reads + 59) // 60) * 60
    charge = (1000000 * duration + 3599) // 3600
    if not isinstance(samples, list) or len(samples) != 8:
        raise ValueError('eight_samples_required')
    for sample in samples:
        if not isinstance(sample, dict):
            raise ValueError('sample_schema')
        for field in ('capacity', 'current_now', 'voltage_now', 'temp', 'charge_now', 'charge_full'):
            if type(sample.get(field)) is not int:
                raise ValueError('integer_measurement_required')
        time = sample.get('uptime_s')
        if type(time) not in (int, float) or not math.isfinite(time) or time < 0:
            raise ValueError('invalid_sample_time')
        if sample.get('health') != 'Good' or sample.get('udc') != 'configured':
            raise ValueError('health_or_USB')
        if sample.get('status') not in ('Charging', 'Discharging', 'Full', 'Not charging'):
            raise ValueError('unknown_gauge_status')
        rc, fcc = sample['charge_now'], sample['charge_full']
        if not minimum_percent <= sample['capacity'] <= 100 or not 0 < rc <= fcc:
            raise ValueError('insufficient_or_invalid_reserve')
        if 100 * rc < minimum_percent * fcc or abs(sample['capacity'] * fcc - 100 * rc) > 2 * fcc:
            raise ValueError('gauge_disagreement')
        if not 3600000 <= sample['voltage_now'] < 4100000:
            raise ValueError('cell_voltage')
        if not 100 <= sample['temp'] < maximum_temperature:
            raise ValueError('battery_temperature')
        if abs(sample['current_now']) > 500000:
            raise ValueError('idle_current')
    times = [s['uptime_s'] for s in samples]
    if any(b - a < 0.5 for a, b in zip(times, times[1:])) or not 10 <= times[-1] - times[0] <= 40:
        raise ValueError('sample_window')
    rc = [s['charge_now'] for s in samples]
    fcc = [s['charge_full'] for s in samples]
    if max(rc) - min(rc) > 5000 or max(fcc) - min(fcc) > 1000:
        raise ValueError('unstable_gauge')
    margin = min(rc) // charge
    if margin < 3:
        raise ValueError('three_full_scan_model_windows_required')
    return dict(trial_plan='apfs-descriptor-scan-energy3x', planned_reads=planned_reads,
                samples=8, window_s=round(times[-1] - times[0], 3),
                minimum_percent=min(s['capacity'] for s in samples),
                minimum_RC_uAh=min(rc),
                minimum_RC_FCC_percent=round(min(100 * s['charge_now'] / s['charge_full'] for s in samples), 3),
                minimum_reported_and_RC_FCC_percent=minimum_percent,
                maximum_temperature_tenths_C=max(s['temp'] for s in samples),
                minimum_cell_uV=min(s['voltage_now'] for s in samples),
                maximum_cell_uV=max(s['voltage_now'] for s in samples),
                maximum_measured_idle_discharge_uA=max(0, max(-s['current_now'] for s in samples)),
                planning_current_uA=1000000, planning_duration_s=duration,
                planning_charge_uAh=charge, required_reserve_windows=3,
                minimum_absolute_RC_uAh=3 * charge, minimum_reserve_windows=margin,
                setup_and_stop_budget_s=120, trusted_copy_deadline_per_Read_s=8,
                native_rollback_attested=True, charger_rearm_authorized=False,
                NAND_IO_authorized=False, physical_endurance_qualified=False)
