# SPDX-License-Identifier: MIT
"""Compile the actual CPU diagnostic; it never uses a device or original buffer."""
from pathlib import Path
import tempfile,subprocess,unittest,re
import test_n71_apfs_objects as obj
ROOT=Path(__file__).resolve().parents[1]
class ObjectFailureDiagnosticsTests(unittest.TestCase):
 def run_diagnostic(self,mutation=''):
  source=(ROOT/'experimental/storage/n71-retained-object-failure-ro.c').read_text()
  start=source.index('static void diagnose(');end=source.index('static unsigned char metadata',start)
  arrays='static unsigned char blocks[11][4096]={'+','.join('{'+','.join(str(v) for v in b)+'}' for b in obj.fixture())+'};\n'
  code='#include <stdio.h>\n#include <assert.h>\n#include "experimental/storage/n71-apfs-object-core.h"\n#define pr_info printf\n'+arrays+source[start:end]+r'''
int main(void){unsigned char meta[4168];unsigned bytes=0;
assert(!n71_obj_plan_from_pair(blocks[0],blocks[1],blocks[2],1000,1,meta,sizeof(meta),&bytes));
'''+mutation+r'''
diagnose(meta,blocks[4]);return 0;}
'''
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);(d/'test.c').write_text(code)
   q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT),str(d/'test.c'),'-o',str(d/'test')],capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)
   q=subprocess.run([str(d/'test')],capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr);return q.stdout
 def test_valid_fixture_matches_real_validator_and_diagnostic_predicates(self):
  out=self.run_diagnostic();self.assertIn('validator_rc=0 checksum_ok=1 oid_match=1 type_match=1 subtype_match=1 xid_range_ok=1',out);self.assertIn('all_records_bounded=1 ordered=1 disjoint=1',out)
 def test_toc_flag_and_checksum_failures_are_distinguished_without_payload(self):
  out=self.run_diagnostic('blocks[4][500]^=1;');self.assertIn('checksum_ok=0',out)
  out=self.run_diagnostic('blocks[4][32]|=8;');self.assertIn('flags_supported=0',out)
  out=self.run_diagnostic('n71_obj_put32(blocks[4]+40,0xffffffffU);');self.assertIn('table_range_ok=0',out)
  for forbidden in [str(obj.TX),'oid=1025','UUID=','key=','value=','checksum_value=']:self.assertNotIn(forbidden,out)
 def test_diagnostic_source_cannot_touch_storage_or_drop_original_owner(self):
  s=(ROOT/'experimental/storage/n71-retained-object-failure-ro.c').read_text()
  for name in ['ioremap(', 'writel(', 'readl(', 'regmap_', 'module_put(', 'submit_bio(', 'i2c_','dma_sync_']:self.assertNotIn(name,s)
  for name in ['try_module_get(owner)','copy_from_kernel_nofault','memcmp(state,state+1','closed_failed_five','memzero_explicit','PageTail(page)']:self.assertIn(name,s)
  self.assertIn('sizeof(struct n71_failed_object_owner)!=288U',s);self.assertIn('target)!=104U',s)
if __name__=='__main__':unittest.main()
