# SPDX-License-Identifier: MIT
import ctypes as C
from pathlib import Path
import struct,subprocess,tempfile,unittest
import test_n71_apfs_checkpoint_pair as pair
import test_n71_apfs_superblock as af
ROOT=Path(__file__).resolve().parents[1]

def fixture():
    m,n=pair.fixture();struct.pack_into('<I',m,128,4096);af.stamp(m)
    return bytearray(n),m,n

class ObjectPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();d=Path(cls.tmp.name)
        (d/'case.c').write_text('#include "n71-apfs-object-plan-core.h"\nint plan(const unsigned char *a,const unsigned char *m,const unsigned char *n,unsigned long long p,unsigned long long r,unsigned char *o,unsigned c,unsigned *b){return n71_obj_plan_from_pair(a,m,n,p,r,o,c,b);}')
        q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(ROOT/'experimental/storage'),str(d/'case.c'),'-o',str(d/'case.so')],capture_output=True,text=True)
        if q.returncode:raise AssertionError(q.stderr)
        cls.lib=C.CDLL(str(d/'case.so'));cls.lib.plan.argtypes=[C.c_void_p]*3+[C.c_ulonglong]*2+[C.c_void_p,C.c_uint,C.POINTER(C.c_uint)];cls.lib.plan.restype=C.c_int
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def run_plan(self, objects=None, part=1000, relative=1, capacity=4168):
        values=objects or fixture();buffers=[C.create_string_buffer(bytes(x)) for x in values];before=[x.raw for x in buffers];out=C.create_string_buffer(4168);size=C.c_uint(999)
        rc=self.lib.plan(*buffers,part,relative,out,capacity,C.byref(size));self.assertEqual([x.raw for x in buffers],before)
        if rc:self.assertEqual(size.value,0)
        return rc,out.raw[:size.value]
    def test_exact_parsed_metadata_codec_and_no_reserved_payload(self):
        rc,b=self.run_plan();self.assertEqual(rc,0);self.assertEqual(len(b),248);self.assertEqual(b[:8],b'N71OBJ1\0');self.assertEqual(b[8:24],bytes(fixture()[0][72:88]));self.assertEqual(struct.unpack_from('<Q',b,32)[0],pair.TX)
        self.assertEqual(struct.unpack_from('<IIII',b,104),(16,32,3,128));self.assertEqual(b[120:128],bytes(8))
        for i in range(3):self.assertEqual(b[128+40*i+12:128+40*i+16],bytes(4))
        # Original map padding is nonzero and is not copied into parsed output.
        self.assertEqual(struct.unpack_from('<I',fixture()[1],52)[0],0xfeedface)
    def test_header_checksum_uuid_and_geometry_bound_to_anchor(self):
        for target in range(3):
            v=fixture();v[target][500]^=1;self.assertNotEqual(self.run_plan(v)[0],0)
        v=fixture();v[0][72]^=1;af.stamp(v[0]);self.assertNotEqual(self.run_plan(v)[0],0)
        v=fixture();struct.pack_into('<Q',v[0],40,511);af.stamp(v[0]);self.assertNotEqual(self.run_plan(v)[0],0)
    def test_complete_pair_and_mapping_policy_are_rechecked(self):
        for target,off,fmt,value in [(1,32,'I',0),(1,16,'Q',pair.TX-1),(2,140,'I',3),(1,112,'Q',21),(2,152,'Q',0)]:
            v=fixture();struct.pack_into('<'+fmt,v[target],off,value);af.stamp(v[target]);self.assertNotEqual(self.run_plan(v)[0],0)
    def test_unsupported_object_size_and_header_flags_refuse(self):
        for value in [0,32,2048,4095,4097,16385,32768,0xffffffff]:
            v=fixture();struct.pack_into('<I',v[1],48,value);af.stamp(v[1]);self.assertNotEqual(self.run_plan(v)[0],0)
        for value in [0xa0000005,0x90000005,0xc0000005]:
            v=fixture();struct.pack_into('<I',v[1],40,value);af.stamp(v[1]);self.assertNotEqual(self.run_plan(v)[0],0)
        for size in [4096,8192,12288,16384]:
            v=fixture();struct.pack_into('<I',v[1],48,size);af.stamp(v[1]);self.assertEqual(self.run_plan(v)[0],0)
    def test_bounds_and_output_capacity_before_publication(self):
        for cap in [0,127,128,247]:self.assertNotEqual(self.run_plan(capacity=cap)[0],0)
        for part,rel in [(0,1),(15625001,1),(1000,0),(1000,999),(1000,(1<<64)-1)]:self.assertNotEqual(self.run_plan(part=part,relative=rel)[0],0)
    def test_observer_has_no_hardware_or_original_owner_release_calls(self):
        s=(ROOT/'experimental/storage/n71-retained-object-refs-ro.c').read_text()
        for forbidden in ['ioremap(', 'writel(', 'readl(', 'regmap_', 'module_put(', 'submit_bio(', 'i2c_']:
            self.assertNotIn(forbidden,s)
        for required in ['.mode=0400','atomic_cmpxchg(&metadata_read,0,1)','copy_from_kernel_nofault','memcmp(state,state+1','memchr_inv','try_module_get(owner)','memzero_explicit']:
            self.assertIn(required,s)
        # Metadata is never placed into printk output.
        for line in s.splitlines():
            if 'pr_info(' in line:self.assertNotIn('expected_xid',line);self.assertNotIn('owner_state_addr',line)

    def test_retained_order_one_without_compound_flag_uses_each_page_validation(self):
        owner=(ROOT/'experimental/port0/n71_s3e_ro_block_runtime.h').read_text()
        observer=(ROOT/'experimental/storage/n71-retained-object-refs-ro.c').read_text()
        self.assertIn('__get_free_pages',owner)
        self.assertNotIn('__GFP_COMP',owner)
        self.assertNotIn('compound_order(page)',observer)
        self.assertIn('j<N71_READ_CPU_BYTES/PAGE_SIZE',observer)
        self.assertIn('page_to_pfn(part)!=page_to_pfn(page)+j',observer)

if __name__=='__main__':unittest.main()
