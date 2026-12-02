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
class OwnerAuthorizedLowSocTests(unittest.TestCase):
 def low_samples(self, percent=28, rc=336000, fcc=1212000):
  s=samples()
  for x in s:x.update(capacity=percent,charge_now=rc,charge_full=fcc)
  return s
 def test_coherent_28_percent_reserve_without_charger_credit(self):
  q=G.qualify(self.low_samples(),planned_reads=11,native_rollback_verified=True,owner_authorized_low_soc=True)
  self.assertEqual(q['minimum_reported_and_RC_FCC_percent'],20)
  self.assertEqual(q['minimum_reserve_windows'],5)
  self.assertEqual(q['minimum_absolute_RC_uAh'],200001)
  self.assertEqual(q['charger_current_credited_uA'],0)
 def test_no_authorization_retains_historical_50_percent_policy(self):
  with self.assertRaises(ValueError):G.qualify(self.low_samples(),planned_reads=11,native_rollback_verified=True)
 def test_low_soc_does_not_relax_other_measurement_gates(self):
  for field,value in [('temp',350),('voltage_now',4100000),('current_now',-500001),('health','Unknown'),('udc','not attached'),('capacity',19),('charge_full',1800000)]:
   s=self.low_samples();s[-1][field]=value
   with self.assertRaises(ValueError):G.qualify(s,planned_reads=11,native_rollback_verified=True,owner_authorized_low_soc=True)
 def test_absolute_reserve_and_explicit_authorization_remain_required(self):
  with self.assertRaises(ValueError):G.qualify(self.low_samples(20,200000,1000000),planned_reads=11,native_rollback_verified=True,owner_authorized_low_soc=True)
  for value in [1,'yes',None]:
   with self.assertRaises(ValueError):G.qualify(samples(),planned_reads=11,native_rollback_verified=True,owner_authorized_low_soc=value)
 def test_descriptor_protocol_keeps_50_percent(self):
  spec=importlib.util.spec_from_file_location('descriptor_energy',ROOT/'scripts/n71_descriptor_scan_energy_gate.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
  with self.assertRaises(ValueError):base.qualify(self.low_samples(),planned_reads=11,native_rollback_verified=True)
class OwnerAuthorizedWarmTrialTests(unittest.TestCase):
 def test_explicit_warm_trial_uses_existing_375_startup_ceiling(self):
  for temp in (350,354,374):
   s=samples()
   for x in s:x['temp']=temp
   q=G.qualify(s,planned_reads=11,native_rollback_verified=True,owner_authorized_warm_trial=True)
   self.assertEqual(q['maximum_temperature_exclusive_tenths_C'],375)
 def test_375_and_388_are_not_admitted(self):
  for temp in (375,388,400):
   s=samples();s[-1]['temp']=temp
   with self.assertRaises(ValueError):G.qualify(s,planned_reads=11,native_rollback_verified=True,owner_authorized_warm_trial=True)
 def test_warm_mode_does_not_inherit_low_soc_authorization(self):
  s=OwnerAuthorizedLowSocTests().low_samples()
  with self.assertRaises(ValueError):G.qualify(s,planned_reads=11,native_rollback_verified=True,owner_authorized_warm_trial=True)
 def test_authorization_is_explicit_and_descriptor_default_stays_350(self):
  for value in (1,'yes',None):
   with self.assertRaises(ValueError):G.qualify(samples(),planned_reads=11,native_rollback_verified=True,owner_authorized_warm_trial=value)
  s=samples();s[-1]['temp']=350
  spec=importlib.util.spec_from_file_location('descriptor_energy',ROOT/'scripts/n71_descriptor_scan_energy_gate.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
  with self.assertRaises(ValueError):base.qualify(s,planned_reads=11,native_rollback_verified=True)
if __name__=='__main__':unittest.main()
