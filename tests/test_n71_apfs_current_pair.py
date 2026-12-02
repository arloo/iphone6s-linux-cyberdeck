# SPDX-License-Identifier: MIT
"""Nine-Read current-pair wire, guarded copies and real helper fault fixtures."""
from pathlib import Path
import tempfile,subprocess,unittest,re,struct
import test_n71_apfs_objects_transport as transport
import test_n71_apfs_objects_helper as helper
import test_n71_apfs_objects as obj
ROOT=Path(__file__).resolve().parents[1]

def nine(code):
 code=re.sub(r'\b11(U)?\b',lambda m:'9'+(m[1] or ''),code)
 code=code.replace('{0,1,2,20,22,24,26,28,30,32,100}','{0,1,2,20,22,24,26,28,100}')
 code=code.replace('{4000,4001,4002,4020,4022,4024,4026,4028,4030,4032,4100}','{4000,4001,4002,4020,4022,4024,4026,4028,4100}')
 code=code.replace('r.stability_checks==12','r.stability_checks==10').replace('table+12*128','table+10*128').replace('saved+12*128','saved+10*128').replace('sizeof(table)-12*128','sizeof(table)-10*128')
 return code.replace('page[22+i]','page[18+i]').replace('data[10]','data[8]').replace('snapshot_valid[10]','snapshot_valid[8]')

class CurrentPairTransportTests(transport.ObjectTransportTests):
 def run_c(self,code):return super().run_c(nine(code))
 def test_mixed_over_budget_duplicate_and_out_of_bounds_plans_refuse(self):
  common=nine(transport.COMMON)
  for code in ['#define N71_CQ_WRAP_PLAN 1\n'+common,common.replace('N71_OBJECT_COUNT 9U','N71_OBJECT_COUNT 16U')]:
   with tempfile.TemporaryDirectory() as td:
    p=Path(td);(p/'x.c').write_text(code+'int main(void){return 0;}')
    q=subprocess.run(['cc','-std=c11','-Werror','-I',str(ROOT),'-c',str(p/'x.c'),'-o',str(p/'x.o')],capture_output=True,text=True);self.assertNotEqual(q.returncode,0)
  for bad in ['{0,1,2,20,22,24,26,28,28}','{0,1,2,20,22,24,26,28,1000}','{0,1,3,20,22,24,26,28,100}']:
   code=common.replace('{0,1,2,20,22,24,26,28,100}',bad)
   self.run_c(code+'int main(void){assert(!n71_object_io_plan_valid(4000));return 0;}')

def fixture():
 b=obj.fixture();struct.pack_into('<I',b[1],36,5);b[1][240:]=bytes(4096-240);obj.af.stamp(b[1])
 b[4]=obj.tree(1025,True,0,[(obj.TX-2,100,1)])
 return b[:8]+[b[-1]]

class CurrentPairHelperTests(unittest.TestCase):
 def run_c(self,main):
  blocks=fixture();arrays='static unsigned char blocks[9][4096]={'+','.join('{'+','.join(str(v) for v in b)+'}' for b in blocks)+'};\n'
  prefix=helper.PREFIX.replace('{4000,4001,4002,4020,4022,4024,4026,4028,4030,4032,4100}','{4000,4001,4002,4020,4022,4024,4026,4028,4100}')
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);(d/'case.c').write_text(prefix+arrays+helper.IO+main)
   q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT),str(d/'case.c'),'-o',str(d/'case')],capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)
   q=subprocess.run([str(d/'case')],capture_output=True,text=True,timeout=10);self.assertEqual(q.returncode,0,q.stderr);return q
 def test_five_mapped_objects_exact_nine_reads_and_every_io_failure(self):
  q=self.run_c(r'''
int main(void){unsigned i;char *a[]={"probe","--objects","4000","4999","/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin",0};
 reset();assert(metadata_bytes==328);assert(!helper_main(5,a));assert(reads==9&&next_writes==1&&removed==1);
 for(i=1;i<=9;i++){reset();fail_at=i;assert(helper_main(5,a)==1&&reads==i&&next_writes==0);reset();short_at=i;assert(helper_main(5,a)==1&&reads==i&&next_writes==0);}return 0;}
''');self.assertIn('APFS_OBJECTS_PASS reads=9 mapped_objects=5',q.stdout)
 def test_changed_binding_and_cpu_parser_refusal_have_distinct_transport_limits(self):
  self.run_c(r'''
int main(void){char *a[]={"probe","--objects","4000","4999","/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin",0};
 reset();metadata[8]^=1;assert(helper_main(5,a)==1&&reads==3&&next_writes==0);
 reset();blocks[3][500]^=1;assert(helper_main(5,a)==1&&reads==9&&next_writes==0);return 0;}
''')
if __name__=='__main__':unittest.main()
