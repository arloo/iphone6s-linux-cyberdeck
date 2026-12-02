#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only admission for one bound whole-descriptor scan, no hardware calls.

Preserve the accepted gate's 1Ah/50% floors, electrical/gauge/timing checks.
Budget 120s setup/stop plus the existing 8s trusted-copy deadline per Read,
rounded up to a minute. At the 127-Read maximum, 1Ah still covers three whole
1140s/1A model windows. This is a planning assumption, not measured endurance.
"""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

def qualify(samples, *, planned_reads, native_rollback_verified=False):
    if native_rollback_verified is not True:
        raise ValueError('native_rollback_required')
    if type(planned_reads) is not int or not 2<=planned_reads<=127:
        raise ValueError('bounded_request_count_required')
    spec=spec_from_file_location('_n71_original_reserve_gate',Path(__file__).with_name('n71_storage_full_reserve_gate.py'))
    legacy=module_from_spec(spec)
    spec.loader.exec_module(legacy)
    result=legacy.qualify(samples,plan='multiblock-6')
    duration=((120+8*planned_reads+59)//60)*60
    budget=(1000000*duration+3599)//3600
    margin=min(s['charge_now'] for s in samples)//budget
    if margin<3:raise ValueError('three_full_scan_model_windows_required')
    result.update(trial_plan='apfs-descriptor-scan-bound8s',planned_reads=planned_reads,
        planning_current_uA=1000000,planning_duration_s=duration,planning_charge_uAh=budget,
        required_reserve_windows=3,minimum_reserve_windows=margin,
        minimum_absolute_RC_uAh=1000000,minimum_reported_and_RC_FCC_percent=50,
        setup_and_stop_budget_s=120,trusted_copy_deadline_per_Read_s=8,
        native_rollback_attested=True,charger_rearm_authorized=False,
        NAND_IO_authorized=False,physical_endurance_qualified=False)
    return result
