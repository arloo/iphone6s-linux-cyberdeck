"""Run the actual wrapper in a fake host tree; never invoke real USB/root tools."""
from pathlib import Path
import hashlib, os, subprocess, tempfile, unittest
ROOT=Path(__file__).resolve().parents[1]
FAKE=r'''#!/usr/bin/env python3
import os,sys
from pathlib import Path
cmd=Path(sys.argv[0]).name; args=sys.argv[1:]; base=Path(os.environ['TEST_HOST'])
with (base/'events').open('a') as f:f.write(cmd+' '+' '.join(args)+'\n')
if cmd=='udevadm':
 if os.environ.get('TEST_FAIL_UDEV')=='1' and args[0]=='control':sys.exit(1)
 if os.environ.get('TEST_FAIL_SETTLE')=='1' and args[0]=='settle':sys.exit(1)
elif cmd=='modprobe':
 if args==['--showconfig']:print((base/'run/modprobe.d/cyberdeck-pongo-no-apple-mfi.conf').read_text())
 elif args and args[0]=='-r':
  p=base/'sys/module/apple_mfi_fastcharge'
  if p.exists():p.rmdir()
 else:(base/'sys/module/apple_mfi_fastcharge').mkdir(parents=True,exist_ok=True)
elif cmd=='lsusb':
 for product in ('4141','4142'):
  present=(os.environ.get('TEST_LIVE_'+product)=='1' or (product=='4141' and (base/'gadget_ready').exists() and os.environ.get('TEST_PONGO','1')=='1'))
  if args==['-d','05ac:'+product] and present:print('Bus 001 Device 002: ID 05ac:'+product+' fixture')
elif cmd=='pgrep':sys.exit(0 if args[-1]==os.environ.get('TEST_BUSY','') else 1)
elif cmd=='palera1n':
 (base/'gadget_ready').touch()
 sys.exit(int(os.environ.get('TEST_PALERA_RC','0')))
'''
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.addCleanup(self.tmp.cleanup)
  b=self.base
  for d in ('scripts','hoolock/bin','bin','sys/module/apple_mfi_fastcharge','usr/lib/udev/rules.d','etc/udev/rules.d'):(b/d).mkdir(parents=True)
  self.vendor=b/'usr/lib/udev/rules.d/80-drivers.rules'
  self.vendor_bytes=b'ACTION!="add", GOTO="drivers_end"\nENV{MODALIAS}=="?*", RUN{builtin}+="kmod load"\nLABEL="drivers_end"\n'
  self.vendor.write_bytes(self.vendor_bytes)
  (b/'hoolock/bin/Pongo.bin').write_bytes(b'FAKE TEST PONGO')
  for name in ('udevadm','modprobe','lsusb','pgrep'):
   p=b/'bin'/name;p.write_text(FAKE);p.chmod(0o755)
  p=b/'hoolock/bin/palera1n';p.write_text(FAKE);p.chmod(0o755)
  text=(ROOT/'scripts/pongo-once-without-mfi-reload.sh').read_text()
  # Only fixture paths/root identity/hash change; wrapper control flow is intact.
  for original in ('/run/','/sys/module/','/usr/lib/udev/','/etc/udev/'):
   text=text.replace(original,str(b)+original)
  text=text.replace('[[ "$EUID" -ne 0 ]]','[[ 0 -ne 0 ]]')
  text=text.replace('1e5543fd8e6dbd84c334b87d71aa473f4d347c2ba8a5e863b6e10f18461c7575',hashlib.sha256(b'FAKE TEST PONGO').hexdigest())
  self.script=b/'scripts/wrapper.sh';self.script.write_text(text)
  self.env=dict(os.environ,PATH=str(b/'bin')+os.pathsep+os.environ['PATH'],TEST_HOST=str(b))
  self.policy=b/'run/modprobe.d/cyberdeck-pongo-no-apple-mfi.conf';self.rule=b/'run/udev/rules.d/80-drivers.rules'
 def call(self,mode='run',**env):return subprocess.run(['bash',str(self.script),mode],env=dict(self.env,**env),capture_output=True,text=True)
 def events(self):return (self.base/'events').read_text().splitlines() if (self.base/'events').exists() else []
 def test_order_rule_scope_and_restore(self):
  p=self.call();self.assertEqual(p.returncode,0,p.stderr)
  e=self.events();self.assertLess(e.index('udevadm control --reload'),e.index('udevadm settle --timeout=10'))
  self.assertLess(e.index('udevadm settle --timeout=10'),e.index('modprobe -r apple_mfi_fastcharge'))
  self.assertLess(e.index('modprobe -r apple_mfi_fastcharge'),next(i for i,x in enumerate(e) if x.startswith('palera1n ')))
  rule=self.rule.read_bytes();self.assertTrue(rule.endswith(self.vendor_bytes))
  guards=rule[:-len(self.vendor_bytes)].decode().splitlines()
  self.assertEqual(len(guards),10)
  device=[x for x in guards if 'ENV{DEVTYPE}=="usb_device"' in x]
  interfaces=[x for x in guards if 'ENV{DEVTYPE}=="usb_interface"' in x]
  self.assertEqual(len(device),6);self.assertEqual(len(interfaces),4)
  for product in ('12a8','1227','1281','1338','4141','4142'):
   self.assertEqual(sum('ATTR{idProduct}=="'+product+'"' in x for x in device),1)
  for product in ('1227','1281','1338','4141'):
   self.assertEqual(sum('ATTRS{idProduct}=="'+product+'"' in x for x in interfaces),1)
  self.assertFalse(any(p in x for x in interfaces for p in ('12a8','4142')))
  self.assertTrue(all('GOTO="drivers_end"' in x for x in guards))
  self.assertIn('N71_PONGO_LIVE_USB_GADGET_05ac_4141_CONFIRMED',p.stdout)
  p=self.call('restore');self.assertEqual(p.returncode,0,p.stderr)
  self.assertFalse(self.rule.exists());self.assertFalse(self.policy.exists());self.assertEqual(self.vendor.read_bytes(),self.vendor_bytes)
 def test_no_false_success_without_gadget(self):
  p=self.call(TEST_PONGO='0');self.assertNotEqual(p.returncode,0);self.assertNotIn('4141_CONFIRMED',p.stdout)
 def test_gadget_confirms_after_nonzero_tool_exit(self):
  p=self.call(TEST_PALERA_RC='255');self.assertEqual(p.returncode,0);self.assertIn('N71_PALERA1N_EXIT_CODE=255',p.stdout)
 def test_reload_failure_prevents_exploit(self):
  p=self.call(TEST_FAIL_UDEV='1');self.assertNotEqual(p.returncode,0);self.assertFalse(any(x.startswith('palera1n ') for x in self.events()))
 def test_settle_failure_prevents_unload_and_exploit(self):
  p=self.call(TEST_FAIL_SETTLE='1');self.assertNotEqual(p.returncode,0);self.assertFalse(any(x.startswith(('palera1n ','modprobe -r')) for x in self.events()))
 def test_unknown_runtime_rule_blocks_without_mutation(self):
  self.rule.parent.mkdir(parents=True);self.rule.write_text('FOREIGN\n')
  p=self.call();self.assertNotEqual(p.returncode,0);self.assertEqual(self.rule.read_text(),'FOREIGN\n');self.assertFalse(self.events())
 def test_restore_checks_both_before_removing_either(self):
  self.assertEqual(self.call().returncode,0);self.rule.write_text('FOREIGN\n')
  p=self.call('restore');self.assertNotEqual(p.returncode,0);self.assertTrue(self.policy.exists())
 def test_custom_etc_rule_blocks(self):
  (self.base/'etc/udev/rules.d/80-drivers.rules').write_text('CUSTOM\n')
  p=self.call();self.assertNotEqual(p.returncode,0);self.assertFalse(self.policy.exists())

 def test_prepare_applies_policy_without_starting_loader(self):
  p=self.call('prepare',TEST_PONGO='0',TEST_PALERA_RC='99');self.assertEqual(p.returncode,0,p.stderr)
  self.assertTrue(self.policy.exists());self.assertTrue(self.rule.exists())
  self.assertFalse((self.base/'sys/module/apple_mfi_fastcharge').exists())
  self.assertFalse(any(x.startswith('palera1n ') for x in self.events()))
  self.assertIn('N71_HOST_USB_PREPARED_NO_PALERA1N_NO_PHONE_BOOT',p.stdout)
 def test_prepare_then_run_starts_loader_exactly_once(self):
  self.assertEqual(self.call('prepare').returncode,0)
  before=self.rule.read_bytes();p=self.call();self.assertEqual(p.returncode,0,p.stderr)
  self.assertEqual(self.rule.read_bytes(),before)
  self.assertEqual(sum(x.startswith('palera1n ') for x in self.events()),1)
 def test_prepare_preserves_live_pongo_and_linux(self):
  for product in ('4141','4142'):
   p=self.call('prepare',**{'TEST_LIVE_'+product:'1'});self.assertEqual(p.returncode,0,p.stderr)
   self.assertFalse(self.policy.exists());self.assertFalse(self.rule.exists())
   self.assertTrue((self.base/'sys/module/apple_mfi_fastcharge').exists())
   self.assertFalse(any(x.startswith(('modprobe ','udevadm ','palera1n ')) for x in self.events()))
   self.assertIn('LIVE_PONGO_OR_LINUX_PRESERVED',p.stdout)
 def test_prepare_refuses_active_loader_without_mutation(self):
  p=self.call('prepare',TEST_BUSY='palera1n');self.assertNotEqual(p.returncode,0)
  self.assertFalse(self.policy.exists());self.assertTrue((self.base/'sys/module/apple_mfi_fastcharge').exists())
  self.assertFalse(any(x.startswith(('modprobe ','udevadm ','palera1n ')) for x in self.events()))
 def test_prepare_upgrades_only_recognized_old_rule(self):
  old='ACTION=="add", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="05ac", ATTR{idProduct}=="12a8|1227|1281|1338|4141|4142", GOTO="drivers_end"'
  self.rule.parent.mkdir(parents=True);self.rule.write_bytes(old.encode()+b'\n'+self.vendor_bytes)
  p=self.call('prepare');self.assertEqual(p.returncode,0,p.stderr)
  self.assertIn('N71_UDEV_DEVICE_AND_INTERFACE_RULE_UPGRADED',p.stdout)
  self.assertEqual(len(self.rule.read_bytes()[:-len(self.vendor_bytes)].splitlines()),10)
  self.assertEqual(self.call('restore').returncode,0)
  self.assertFalse(self.rule.exists());self.assertFalse(self.policy.exists())
 def test_prepare_bad_artifact_digest_prevents_changes(self):
  (self.base/'hoolock/bin/Pongo.bin').write_bytes(b'WRONG')
  p=self.call('prepare');self.assertNotEqual(p.returncode,0)
  self.assertFalse(self.policy.exists());self.assertFalse(self.rule.exists())
  self.assertTrue((self.base/'sys/module/apple_mfi_fastcharge').exists())
 def test_prepare_foreign_symlink_is_preserved(self):
  foreign=self.base/'foreign';foreign.write_text('KEEP')
  self.rule.parent.mkdir(parents=True);self.rule.symlink_to(foreign)
  p=self.call('prepare');self.assertNotEqual(p.returncode,0)
  self.assertTrue(self.rule.is_symlink());self.assertEqual(foreign.read_text(),'KEEP')
  self.assertFalse(self.policy.exists())
 def test_prepare_generated_udev_rules_pass_real_syntax_validation(self):
  import shutil
  tool=shutil.which('udevadm')
  if not tool:self.skipTest('udevadm not installed')
  self.assertEqual(self.call('prepare').returncode,0)
  p=subprocess.run([tool,'verify',str(self.rule)],capture_output=True,text=True)
  self.assertEqual(p.returncode,0,p.stderr)
if __name__=='__main__':unittest.main()
