#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only admission for the separately declared eleven-Read object trial."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

def qualify(samples, *, planned_reads, native_rollback_verified=False,
            owner_authorized_low_soc=False, owner_authorized_warm_trial=False):
    if type(planned_reads) is not int or planned_reads != 11:
        raise ValueError('exact_eleven_object_reads_required')
    if type(owner_authorized_low_soc) is not bool:
        raise ValueError('explicit_boolean_low_soc_authorization_required')
    if type(owner_authorized_warm_trial) is not bool:
        raise ValueError('explicit_boolean_warm_authorization_required')
    spec=spec_from_file_location('_n71_object_energy_base',Path(__file__).with_name('n71_descriptor_scan_energy_gate.py'))
    base=module_from_spec(spec);spec.loader.exec_module(base)
    result=base._qualify(samples,planned_reads=planned_reads,
                        native_rollback_verified=native_rollback_verified,
                        minimum_percent=20 if owner_authorized_low_soc else 50,
                        maximum_temperature=375 if owner_authorized_warm_trial else 350)
    result.update(trial_plan=('apfs-selected-objects-11-energy3x-owner-reserve20'
                              if owner_authorized_low_soc else 'apfs-selected-objects-11-energy3x'),full_descriptor_rescan=False)
    result.update(owner_authorized_low_soc=owner_authorized_low_soc,
                  charger_current_credited_uA=0,
                  owner_authorized_warm_trial=owner_authorized_warm_trial,
                  maximum_temperature_exclusive_tenths_C=375 if owner_authorized_warm_trial else 350)
    return result
