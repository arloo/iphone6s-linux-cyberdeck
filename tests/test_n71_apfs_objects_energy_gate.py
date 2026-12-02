# SPDX-License-Identifier: MIT
import importlib.util,unittest
from pathlib import Path
from test_n71_descriptor_scan_energy_gate import samples
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('object_energy',ROOT/'scripts/n71_apfs_objects_energy_gate.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
class ObjectEnergyTests(unittest.TestCase):
 def test_exact_11_read_three_window_budget_and_measurement_gates(self):
  q=G.qualify(samples(),planned_reads=11,native_rollback_verified=True)
  self.assertEqual((q['planning_duration_s'],q['planning_charge_uAh'],q['minimum_absolute_RC_uAh']),(240,66667,200001))
  self.assertEqual(q['trial_plan'],'apfs-selected-objects-11-energy3x');self.assertFalse(q['full_descriptor_rescan'] or q['NAND_IO_authorized'] or q['charger_rearm_authorized'])
  for field,value in [('capacity',49),('voltage_now',4100000),('temp',350),('health','Unknown'),('udc','not attached')]:
   s=samples();s[-1][field]=value
   with self.assertRaises(ValueError):G.qualify(s,planned_reads=11,native_rollback_verified=True)
 def test_other_plans_types_and_missing_rollback_do_not_inherit_admission(self):
  for count in [True,11.0,'11',10,12,71,None]:
   with self.assertRaises(ValueError):G.qualify(samples(),planned_reads=count,native_rollback_verified=True)
  with self.assertRaises(ValueError):G.qualify(samples(),planned_reads=11)
if __name__=='__main__':unittest.main()
