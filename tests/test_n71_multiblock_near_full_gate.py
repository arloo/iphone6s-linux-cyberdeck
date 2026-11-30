# SPDX-License-Identifier: MIT
import importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=module('near_full','scripts/n71_multiblock_near_full_gate.py')
OLD=module('original_reserve','scripts/n71_storage_full_reserve_gate.py')
def fixture():
 return [dict(uptime_s=100+2*i,capacity=98,current_now=-210000,voltage_now=4050000,temp=290,health='Good',charge_now=942000-1000*(i//4),charge_full=963000,status='Discharging',udc='configured') for i in range(8)]
class NearFullEnergyTests(unittest.TestCase):
 def test_near_full_small_counter_preserves_eleven_whole_legacy_energy_windows(self):
  r=G.qualify(fixture(),native_rollback_verified=True);self.assertEqual((G.WINDOW_UAH,G.REQUIRED_WINDOWS,G.MINIMUM_RC_UAH),(83334,11,916674));self.assertEqual(r['minimum_reserve_windows'],941000//83334)
  self.assertGreaterEqual(r['minimum_reserve_windows'],1000000//83334);self.assertFalse(r['charger_rearm_authorized'] or r['NAND_IO_authorized'] or r['physical_endurance_qualified'])
  with self.assertRaises(ValueError):OLD.qualify(fixture(),plan='multiblock-6')
 def test_exact_energy_boundary_admits_but_one_unit_less_refuses(self):
  s=fixture()
  for q in s:q.update(capacity=95,charge_now=916674,charge_full=960000)
  self.assertEqual(G.qualify(s,native_rollback_verified=True)['minimum_reserve_windows'],11)
  s[4]['charge_now']-=1
  with self.assertRaises(ValueError):G.qualify(s,native_rollback_verified=True)
 def test_original_voltage_thermal_current_gauge_and_stronger_SOC_limits_refuse(self):
  for k,v in [('capacity',89),('capacity',101),('voltage_now',4100000),('voltage_now',3599999),('temp',350),('temp',99),('current_now',500001),('current_now',-500001),('health','Unknown'),('udc','not attached'),('status','Unknown'),('charge_full',1100000)]:
   s=fixture();s[3][k]=v
   with self.subTest(k=k,v=v),self.assertRaises(ValueError):G.qualify(s,native_rollback_verified=True)
 def test_missing_bad_types_reordered_or_drifting_measurements_refuse(self):
  for s in [None,[],fixture()[:7]]:
   with self.assertRaises(ValueError):G.qualify(s,native_rollback_verified=True)
  for k,v in [('capacity',True),('charge_now','942000'),('uptime_s',float('nan')),('uptime_s',float('inf')),('uptime_s',True),('uptime_s',99),('uptime_s',200),('charge_now',935000),('charge_full',965000)]:
   s=fixture();s[4][k]=v
   with self.subTest(k=k,v=v),self.assertRaises(ValueError):G.qualify(s,native_rollback_verified=True)
 def test_separate_rollback_attestation_is_mandatory_and_cannot_authorize_IO(self):
  for v in [False,None,1,'true']:
   with self.assertRaises(ValueError):G.qualify(fixture(),native_rollback_verified=v)
  with self.assertRaises(ValueError):G.qualify(fixture())
  r=G.qualify(fixture(),native_rollback_verified=True);self.assertFalse(r['NAND_IO_authorized']);self.assertEqual(OLD.PLANS['multiblock-6'],(300,10))
