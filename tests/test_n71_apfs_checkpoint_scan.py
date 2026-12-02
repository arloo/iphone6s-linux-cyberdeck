"""Execute the actual descriptor scanner on synthetic APFS objects, never NAND."""
from pathlib import Path
import ctypes as C
import os
import struct
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
def put32(p,at,v):struct.pack_into('<I',p,at,v)
def put64(p,at,v):struct.pack_into('<Q',p,at,v)
def seal(p):
 a=b=0;mod=0xffffffff
 for i in range(8,4096,4):a=(a+struct.unpack_from('<I',p,i)[0])%mod;b=(b+a)%mod
 low=mod-(a+b)%mod;high=mod-(a+low)%mod;put64(p,0,low|(high<<32));return p
def anchor():
 p=bytearray(4096);put64(p,8,1);put64(p,16,1);put32(p,24,0x80000001);p[32:36]=b'NXSB';put32(p,36,4096);put64(p,40,2048);put64(p,64,2);p[72:88]=bytes(range(16));put32(p,104,16);put32(p,108,128);put64(p,112,16);put64(p,120,512);put64(p,152,500);put64(p,160,1024);put64(p,168,600);put32(p,180,100);put64(p,184,700);return seal(p)
def group(a,ring,start,xid,maps=1):
 entries=[(5,500,512),(17,600,513)]
 for k in range(maps):
  slot=(start+k)%16;p=bytearray(4096);put64(p,8,16+slot);put64(p,16,xid);put32(p,24,0x4000000c);put32(p,32,int(k==maps-1));selected=entries if maps==1 else [entries[k]];put32(p,36,len(selected))
  for i,(kind,oid,at) in enumerate(selected):
   q=40+40*i;put32(p,q,0x80000000|kind);put32(p,q+8,4096);put64(p,q+24,oid);put64(p,q+32,at)
  ring[slot]=seal(p)
 slot=(start+maps)%16;p=bytearray(a);put64(p,16,xid);put32(p,128,(slot+1)%16);put32(p,132,0);put32(p,136,start);put32(p,140,maps+1);put32(p,144,0);put32(p,148,128);ring[slot]=seal(p);return slot
class ScanTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();p=Path(cls.tmp.name);src=p/'bridge.c'
  src.write_text(r'''#include "experimental/storage/n71-apfs-checkpoint-scan-core.h"
int scan(const unsigned char *a,const unsigned char *ring,unsigned long long bytes,unsigned *out,unsigned long long *private_out){
 struct n71_apfs_scan_result r;struct n71_apfs_scan_private p;int rc=n71_apfs_checkpoint_scan(a,ring,bytes,2048,&r,&p);
 out[0]=r.full_coverage;out[1]=r.anchor_valid;out[2]=r.same_container_uuid;out[3]=r.nxsb_candidates;out[4]=r.complete_groups;out[5]=r.incomplete_groups;out[6]=r.foreign_uuid_candidates;out[7]=r.newest_descriptor_complete_found;out[8]=r.mapping_count;out[9]=r.wrapped_group;out[10]=r.multi_map_group;
 private_out[0]=p.xid;private_out[1]=p.selected_slot;private_out[2]=p.refs.spaceman_block;private_out[3]=p.refs.reaper_block;return rc;
}
unsigned count(unsigned b){return n71_scan_request_count(b);}unsigned extent(unsigned b,unsigned i){return n71_scan_extent_lbas(b,i);}
int plan(unsigned long long f,unsigned long long l,unsigned long long r,unsigned b){return n71_scan_plan_valid(f,l,r,b);}
unsigned long long lba(unsigned long long f,unsigned long long r,unsigned b,unsigned i){return n71_scan_request_lba(f,r,b,i);}
''')
  subprocess.run([os.environ.get('CC','cc'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(ROOT),str(src),'-o',str(p/'scan.so')],check=True,capture_output=True)
  cls.lib=C.CDLL(str(p/'scan.so'));cls.lib.scan.argtypes=[C.c_void_p,C.c_void_p,C.c_ulonglong,C.POINTER(C.c_uint),C.POINTER(C.c_ulonglong)];cls.lib.scan.restype=C.c_int;cls.lib.plan.argtypes=[C.c_ulonglong,C.c_ulonglong,C.c_ulonglong,C.c_uint];cls.lib.lba.argtypes=[C.c_ulonglong,C.c_ulonglong,C.c_uint,C.c_uint];cls.lib.lba.restype=C.c_ulonglong
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def setUp(self):self.a=anchor();self.r=[bytearray(4096) for _ in range(16)]
 def call(self,delta=0):
  data=b''.join(self.r);out=(C.c_uint*11)();priv=(C.c_ulonglong*4)();rc=self.lib.scan(bytes(self.a),data,len(data)+delta,out,priv);return rc,list(out),list(priv)
 def test_newest_complete_group_selected(self):
  group(self.a,self.r,0,10);group(self.a,self.r,4,20);rc,r,p=self.call();self.assertEqual(rc,0);self.assertEqual(p[:2],[20,5]);self.assertEqual(r[4],2);self.assertEqual(r[7:9],[1,2]);self.assertEqual(p[2:],[512,513])
 def test_wrapped_multi_map_group(self):
  group(self.a,self.r,15,20,2);rc,r,p=self.call();self.assertEqual(rc,0);self.assertEqual(p[:2],[20,1]);self.assertEqual(r[9:],[1,1])
 def test_newer_incomplete_group_falls_back(self):
  group(self.a,self.r,0,10);group(self.a,self.r,4,20);self.r[4][64]^=1;rc,r,p=self.call();self.assertEqual(rc,0);self.assertEqual(p[0],10);self.assertEqual(r[5],1)
 def test_foreign_uuid_never_selected(self):
  group(self.a,self.r,0,10);slot=group(self.a,self.r,4,100);self.r[slot][72]^=1;seal(self.r[slot]);rc,r,p=self.call();self.assertEqual(rc,0);self.assertEqual(p[0],10);self.assertEqual(r[6],1)
 def test_unsupported_newer_geometry_prevents_old_selection(self):
  group(self.a,self.r,0,10);slot=group(self.a,self.r,4,20);put32(self.r[slot],104,32);seal(self.r[slot]);self.assertEqual(self.call()[0],-3)
 def test_unsupported_newer_flags_prevent_old_selection(self):
  group(self.a,self.r,0,10);group(self.a,self.r,4,20);put32(self.r[4],32,3);seal(self.r[4]);self.assertEqual(self.call()[0],-3)
 def test_unsupported_older_group_does_not_hide_newer(self):
  group(self.a,self.r,0,5);group(self.a,self.r,4,20);put32(self.r[0],32,3);seal(self.r[0]);self.assertEqual(self.call()[2][0],20);self.assertEqual(self.call()[0],0)
 def test_duplicate_keys_across_mapping_blocks(self):
  group(self.a,self.r,0,20,2);put64(self.r[1],40+24,500);seal(self.r[1]);self.assertEqual(self.call()[0],-2)
 def test_overlapping_extents_across_mapping_blocks(self):
  group(self.a,self.r,0,20,2);put64(self.r[1],40+32,512);seal(self.r[1]);self.assertEqual(self.call()[0],-2)
 def test_map_transaction_mismatch(self):
  group(self.a,self.r,0,20);put64(self.r[0],16,19);seal(self.r[0]);self.assertEqual(self.call()[0],-2)
 def test_last_flag_must_only_mark_last_mapping_block(self):
  for bad in ('early','missing'):
   with self.subTest(bad=bad):
    self.r=[bytearray(4096) for _ in range(16)];group(self.a,self.r,0,20,2);at=0 if bad=='early' else 1;put32(self.r[at],32,1 if bad=='early' else 0);seal(self.r[at]);self.assertEqual(self.call()[0],-2)
 def test_wrong_map_oid_or_subtype_refuses(self):
  for offset,value in [(8,100),(28,1)]:
   with self.subTest(offset=offset):
    self.r=[bytearray(4096) for _ in range(16)];group(self.a,self.r,0,20);(put64 if offset==8 else put32)(self.r[0],offset,value);seal(self.r[0]);self.assertEqual(self.call()[0],-2)
 def test_spaceman_mapping_type_refuses(self):
  group(self.a,self.r,0,20);put32(self.r[0],40,0x80000011);seal(self.r[0]);self.assertEqual(self.call()[0],-2)
 def test_active_data_window_is_enforced(self):
  slot=group(self.a,self.r,0,20);put32(self.r[slot],148,1);seal(self.r[slot]);self.assertEqual(self.call()[0],-2)
 def test_map_count_cannot_exceed_page(self):
  group(self.a,self.r,0,20);put32(self.r[0],36,102);seal(self.r[0]);self.assertEqual(self.call()[0],-2)
 def test_equal_highest_transactions_are_ambiguous(self):
  group(self.a,self.r,0,20);group(self.a,self.r,4,20);self.assertEqual(self.call()[0],-3)
 def test_all_zero_area_has_no_selected_group(self):
  rc,r,p=self.call();self.assertEqual(rc,-2);self.assertEqual(p,[0]*4);self.assertEqual(r[7],0)
 def test_complete_area_length_and_anchor_checksum(self):
  group(self.a,self.r,0,20)
  for delta in [-4096,4096]:self.assertEqual(self.call(delta)[0],-1)
  self.a[200]^=1;self.assertEqual(self.call()[0],-1)
 def test_anchor_cursors_are_not_checkpoint_cursors(self):
  group(self.a,self.r,0,20)
  for at in range(128,152,4):put32(self.a,at,0xffffffff)
  seal(self.a);self.assertEqual(self.call()[0],0)
 def test_all_bounded_plans_cover_exactly_once(self):
  for blocks in range(1,505):
   count=self.lib.count(blocks);valid=self.lib.plan(6,2047,16,blocks)
   if count>127:self.assertEqual(valid,0);continue
   self.assertEqual(valid,1);seen=[]
   for step in range(count):
    start=self.lib.lba(6,16,blocks,step);extent=self.lib.extent(blocks,step);self.assertIn(extent,(1,4))
    if step:seen.extend(range(start,start+extent))
    else:self.assertEqual((start,extent),(6,1))
   self.assertEqual(seen,list(range(22,22+blocks)));self.assertEqual(self.lib.extent(blocks,count),0)
 def test_plan_boundaries_and_overflow(self):
  self.assertEqual(self.lib.plan(6,37,16,16),1);self.assertEqual(self.lib.plan(6,36,16,16),0)
  for args in [(5,2047,16,16),(6,2047,0,16),(6,2047,16,0),(6,2047,16,505),((1<<64)-1,(1<<64)-1,1,16)]:self.assertEqual(self.lib.plan(*args),0)
 def test_mapping_budget_boundary_and_unsupported_newer_group(self):
  for total in [1024,1025]:
   with self.subTest(total=total):
    self.a=anchor();put32(self.a,108,1500);seal(self.a);self.r=[bytearray(4096) for _ in range(16)];group(self.a,self.r,14,10)
    used=0
    for k in range(11):
     page=bytearray(4096);put64(page,8,16+k);put64(page,16,20);put32(page,24,0x4000000c);put32(page,32,int(k==10));n=min(101,total-used);put32(page,36,n)
     for j in range(n):
      at=40+40*j;oid=500 if used==0 else 600 if used==1 else 700+used;kind=5 if used==0 else 17 if used==1 else 7
      put32(page,at,0x80000000|kind);put32(page,at+8,4096);put64(page,at+24,oid);put64(page,at+32,512+used);used+=1
     self.r[k]=seal(page)
    page=bytearray(self.a);put64(page,16,20);put32(page,128,12);put32(page,132,0);put32(page,136,0);put32(page,140,12);put32(page,144,0);put32(page,148,1500);self.r[11]=seal(page)
    rc,r,private=self.call()
    if total==1024:self.assertEqual(rc,0);self.assertEqual(r[8],1024);self.assertEqual(private[0],20)
    else:self.assertEqual(rc,-3);self.assertEqual(private,[0]*4)
if __name__=='__main__':unittest.main()
