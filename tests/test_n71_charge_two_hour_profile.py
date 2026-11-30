# SPDX-License-Identifier: MIT
import subprocess
import tempfile
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'experimental/power/n71-charge-two-hour-profile.sh'
class ProfileSelectionTests(unittest.TestCase):
 def run_selector(self,path):
  script=SOURCE.read_text()+'''\nCHARGE_INPUT_UA=300000
CHARGE_LEASE_SECONDS=3600
CHARGE_MIN_CAPACITY=35
CHARGE_MIN_VOLTAGE_UV=3500000
if n71_select_two_hour_profile "$1"; then status=0; else status=1; fi
printf '%s %s %s %s %s\\n' "$status" "$CHARGE_INPUT_UA" "$CHARGE_LEASE_SECONDS" "$CHARGE_MIN_CAPACITY" "$CHARGE_MIN_VOLTAGE_UV"
'''
  q=subprocess.run(['sh','-s','--',str(path)],input=script,text=True,capture_output=True);self.assertEqual(q.returncode,0,q.stderr);return q.stdout.strip()
 def test_explicit_300mA_profile_and_legacy_500mA_selection(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'profile'
   for token,ua in [('n71-owner-two-hour-300ma-v1',300000),('n71-owner-two-hour-500ma-v1',500000)]:
    p.write_text(token+'\n');self.assertEqual(self.run_selector(p),f'0 {ua} 7200 12 3350000')
 def test_unknown_missing_directory_and_symlink_profiles_refuse_without_changing_defaults(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'profile';self.assertEqual(self.run_selector(p),'1 300000 3600 35 3500000');self.assertEqual(self.run_selector(Path(d)),'1 300000 3600 35 3500000')
   for text in ['', 'n71-owner-two-hour-900ma-v1\n',' n71-owner-two-hour-300ma-v1\n','n71-owner-two-hour-300ma-v1\nextra\n']:
    p.write_text(text);self.assertEqual(self.run_selector(p),'1 300000 3600 35 3500000')
   p.write_text('n71-owner-two-hour-300ma-v1\n');link=Path(d)/'link';link.symlink_to(p);self.assertEqual(self.run_selector(link),'1 300000 3600 35 3500000')
 def test_profile_contents_are_never_executed_and_selector_has_no_hardware_action(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'profile';marker=Path(d)/'should-not-exist';p.write_text('$(touch '+str(marker)+')\n');self.assertEqual(self.run_selector(p),'1 300000 3600 35 3500000');self.assertFalse(marker.exists())
  s=SOURCE.read_text()
  for word in ['insmod ','rmmod ','n71-module-once','/sys/','/dev/i2c']:self.assertNotIn(word,s)
