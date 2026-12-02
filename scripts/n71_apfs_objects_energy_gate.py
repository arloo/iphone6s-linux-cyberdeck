#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only admission for the separately declared eleven-Read object trial."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

def qualify(samples, *, planned_reads, native_rollback_verified=False):
    if type(planned_reads) is not int or planned_reads != 11:
        raise ValueError('exact_eleven_object_reads_required')
    spec=spec_from_file_location('_n71_object_energy_base',Path(__file__).with_name('n71_descriptor_scan_energy_gate.py'))
    base=module_from_spec(spec);spec.loader.exec_module(base)
    result=base.qualify(samples,planned_reads=planned_reads,native_rollback_verified=native_rollback_verified)
    result.update(trial_plan='apfs-selected-objects-11-energy3x',full_descriptor_rescan=False)
    return result
