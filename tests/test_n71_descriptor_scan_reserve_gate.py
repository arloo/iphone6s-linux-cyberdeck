from pathlib import Path
import copy,importlib.util,unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('scan_power',ROOT/'scripts/n71_descriptor_scan_reserve_gate.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
def samples():return [dict(uptime_s=100+2*i,capacity=80,current_now=-200000,voltage_now=3950000,temp=300,charge_now=1000000,charge_full=1250000,health='Good',status='Discharging',udc='configured') for i in range(8)]
class Tests(unittest.TestCase):
 def test_bound_deadlines_and_three_windows_for_every_supported_count(self):
  for reads in range(2,128):
   q=gate.qualify(samples(),planned_reads=reads,native_rollback_verified=True)
   self.assertGreaterEqual(q['planning_duration_s'],120+8*reads);self.assertEqual(q['planning_duration_s']%60,0);self.assertGreaterEqual(q['minimum_reserve_windows'],3);self.assertEqual(q['minimum_absolute_RC_uAh'],1000000);self.assertFalse(q['NAND_IO_authorized']);self.assertFalse(q['charger_rearm_authorized'])
  self.assertEqual(q['planning_duration_s'],1140);self.assertEqual(q['planning_charge_uAh'],316667);self.assertEqual(q['minimum_reserve_windows'],3)
 def test_original_absolute_floor_not_weakened(self):
  s=samples();s[0]['charge_now']=999999
  with self.assertRaises(ValueError):gate.qualify(s,planned_reads=127,native_rollback_verified=True)
 def test_count_and_rollback_are_mandatory_and_typed(self):
  for n in [0,1,128,True,65.0,'65']:
   with self.assertRaises(ValueError):gate.qualify(samples(),planned_reads=n,native_rollback_verified=True)
  for proof in [False,None,1]:
   with self.assertRaises(ValueError):gate.qualify(samples(),planned_reads=65,native_rollback_verified=proof)
 def test_electrical_gauge_window_and_health_checks_preserved(self):
  for field,value in [('voltage_now',4100000),('voltage_now',3599999),('temp',350),('temp',99),('current_now',-500001),('health','Overheat'),('udc','not attached'),('capacity',49),('charge_full',2000000),('uptime_s',100),('voltage_now',float('nan'))]:
   s=copy.deepcopy(samples());s[-1][field]=value
   with self.subTest(field=field,value=value):
    with self.assertRaises(ValueError):gate.qualify(s,planned_reads=65,native_rollback_verified=True)
if __name__=='__main__':unittest.main()
