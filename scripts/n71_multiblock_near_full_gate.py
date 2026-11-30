#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only near-full energy admission for one six-Read multiblock trial.

Caller separately attests the fresh board/boot/plan/runtime, direct USB, unused
NAND epoch and successful native-input rollback with no pending charge worker.
This alternative preserves the legacy gate's guaranteed eleven whole planning
windows while handling a smaller learned FCC. It never controls any hardware.
"""
import math
CURRENT_UA=1000000
DURATION_S=300
WINDOW_UAH=(CURRENT_UA*DURATION_S+3599)//3600
REQUIRED_WINDOWS=1000000//WINDOW_UAH
MINIMUM_RC_UAH=REQUIRED_WINDOWS*WINDOW_UAH

def qualify(samples, *, native_rollback_verified=False):
    if native_rollback_verified is not True:raise ValueError('native_rollback_required')
    if not isinstance(samples,list) or len(samples)!=8:raise ValueError('eight_samples_required')
    for s in samples:
        if not isinstance(s,dict):raise ValueError('sample_schema')
        for k in ('capacity','current_now','voltage_now','temp','charge_now','charge_full'):
            if type(s.get(k)) is not int:raise ValueError('integer_measurement_required')
        t=s.get('uptime_s')
        if type(t) not in (int,float) or not math.isfinite(t) or t<0:raise ValueError('sample_time')
        if s.get('health')!='Good' or s.get('udc')!='configured':raise ValueError('health_or_USB')
        if s.get('status') not in ('Charging','Discharging','Full','Not charging'):raise ValueError('gauge_status')
        rc,fcc=s['charge_now'],s['charge_full']
        if not 90<=s['capacity']<=100 or rc<MINIMUM_RC_UAH or fcc<rc:raise ValueError('near_full_energy_reserve')
        if 100*rc<90*fcc or abs(s['capacity']*fcc-100*rc)>2*fcc:raise ValueError('gauge_disagreement')
        if not 3600000<=s['voltage_now']<4100000:raise ValueError('cell_voltage')
        if not 100<=s['temp']<350:raise ValueError('temperature')
        if abs(s['current_now'])>500000:raise ValueError('idle_current')
    times=[s['uptime_s'] for s in samples]
    if any(b-a<.5 for a,b in zip(times,times[1:])) or not 10<=times[-1]-times[0]<=40:raise ValueError('sample_window')
    rc=[s['charge_now'] for s in samples];fcc=[s['charge_full'] for s in samples]
    if max(rc)-min(rc)>5000 or max(fcc)-min(fcc)>1000:raise ValueError('unstable_gauge')
    margin=min(rc)//WINDOW_UAH
    if margin<REQUIRED_WINDOWS:raise ValueError('reserve_margin')
    return dict(trial_plan='multiblock-6-near-full-11',samples=8,window_s=round(times[-1]-times[0],3),
        minimum_percent=min(s['capacity'] for s in samples),minimum_RC_uAh=min(rc),minimum_required_RC_uAh=MINIMUM_RC_UAH,
        minimum_RC_FCC_percent=round(min(100*s['charge_now']/s['charge_full'] for s in samples),3),
        maximum_temperature_tenths_C=max(s['temp'] for s in samples),minimum_cell_uV=min(s['voltage_now'] for s in samples),maximum_cell_uV=max(s['voltage_now'] for s in samples),
        maximum_measured_idle_discharge_uA=max(0,max(-s['current_now'] for s in samples)),planning_current_uA=CURRENT_UA,planning_duration_s=DURATION_S,planning_charge_uAh=WINDOW_UAH,
        required_reserve_windows=REQUIRED_WINDOWS,minimum_reserve_windows=margin,native_rollback_attested=True,
        charger_rearm_authorized=False,NAND_IO_authorized=False,physical_endurance_qualified=False)
