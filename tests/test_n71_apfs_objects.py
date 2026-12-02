# SPDX-License-Identifier: MIT
"""Synthetic APFS objects; the actual CPU validators are compiled and exercised."""
from pathlib import Path
import ctypes as C
import struct,subprocess,tempfile,unittest,copy
import test_n71_apfs_superblock as af
import test_n71_apfs_checkpoint_pair as pair
ROOT=Path(__file__).resolve().parents[1]
TX=pair.TX

def header(kind,oid,sub=0):
    b=bytearray(4096);struct.pack_into('<QQII',b,8,oid,TX,kind,sub);return b
def tree(oid,root,level,items):
    b=header(0x80000002 if root else 0x80000003,oid,9)
    n=len(items);end=4096-(40 if root else 0);table_bytes=max(16,4*n)
    struct.pack_into('<HHI',b,32,(1 if root else 0)|(2 if level==0 else 0)|4,level,n)
    struct.pack_into('<HHHH',b,40,0,table_bytes,16*n,end-(56+table_bytes)-24*n)
    keybase=56+table_bytes
    for i,(xid,addr,value) in enumerate(items):
        struct.pack_into('<HH',b,56+4*i,16*i,8*(i+1))
        struct.pack_into('<QQ',b,keybase+16*i,xid,addr)
        struct.pack_into('<Q',b,end-8*(i+1),value)
    if root:struct.pack_into('<IIIIIIQQ',b,4056,8,4096,16,8,16,8,n,3 if level else 1)
    af.stamp(b);return b
def fixture():
    m,n=pair.fixture();struct.pack_into('<QQQ',n,152,1024,100,1027)
    struct.pack_into('<I',m,36,7);m[40:]=bytes(4056)
    types=[5,2,2,17,18,3,3];places=[20,22,24,26,28,30,32]
    for i,ty in enumerate(types):struct.pack_into('<IIIIQQQ',m,40+40*i,0x80000000|ty,9 if ty in (2,3) else 0,4096,0,0,1024+i,places[i])
    af.stamp(m);af.stamp(n);anchor=bytearray(n)
    sm=header(0x80000005,1024);struct.pack_into('<IIII',sm,32,4096,64,16,16)
    struct.pack_into('<QQIIQIIQ',sm,48,512,8,1,0,256,344,0,0)
    struct.pack_into('<Q',sm,344,200);struct.pack_into('<Q',sm,208,1025);struct.pack_into('<Q',sm,248,1026);af.stamp(sm)
    root1=tree(1025,True,1,[(TX-2,100,1029),(TX-1,200,1030)])
    root2=tree(1026,True,0,[])
    reaper=header(0x80000011,1027);struct.pack_into('<QQQQII',reaper,32,2,1,1028,1028,1,1);af.stamp(reaper)
    reaplist=header(0x80000012,1028);struct.pack_into('<QIIIIII',reaplist,32,0,0,100,0,0xffffffff,0xffffffff,0xffffffff);af.stamp(reaplist)
    leaf1=tree(1029,False,0,[(TX-2,100,1)]);leaf2=tree(1030,False,0,[(TX-1,200,1)])
    omap=header(0x4000000b,100);struct.pack_into('<I',omap,40,0x40000002);struct.pack_into('<Q',omap,48,101);af.stamp(omap)
    return [anchor,m,n,sm,root1,root2,reaper,reaplist,leaf1,leaf2,omap]

class Result(C.Structure):
    _fields_=[(x,C.c_uint) for x in ['checksum_header','mapping_identity','local_shape']]
class Omap(C.Structure):
    _fields_=[('tree',C.c_ulonglong),('snapshot_tree',C.c_ulonglong),('tree_type',C.c_uint)]
class ObjectCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();d=Path(cls.tmp.name)
        (d/'case.c').write_text(r'''
#include "n71-apfs-object-core.h"
int plan(const unsigned char *a,const unsigned char *m,const unsigned char *n,unsigned char *o,unsigned *z){return n71_obj_plan_from_pair(a,m,n,1000,1,o,4168,z);}
int meta(const unsigned char *m,unsigned n,unsigned long long p){return n71_obj_metadata_valid(m,n,p);}
int obj(const unsigned char *m,unsigned i,const unsigned char *b,unsigned n,struct n71_obj_result *o){return n71_obj_validate(m,i,b,n,o);}
int graph(const unsigned char *m,const unsigned char *const *b){return n71_obj_graph_valid(m,b);}
int omap(const unsigned char *m,const unsigned char *b,unsigned n,struct n71_obj_omap_refs *o){return n71_obj_omap_validate(m,b,n,o);}
''')
        q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(ROOT/'experimental/storage'),str(d/'case.c'),'-o',str(d/'case.so')],capture_output=True,text=True)
        if q.returncode:raise AssertionError(q.stderr)
        cls.lib=C.CDLL(str(d/'case.so'));cls.lib.plan.argtypes=[C.c_void_p]*4+[C.POINTER(C.c_uint)]
        cls.lib.meta.argtypes=[C.c_void_p,C.c_uint,C.c_ulonglong]
        cls.lib.obj.argtypes=[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.POINTER(Result)]
        cls.lib.graph.argtypes=[C.c_void_p,C.POINTER(C.c_void_p)]
        cls.lib.omap.argtypes=[C.c_void_p,C.c_void_p,C.c_uint,C.POINTER(Omap)]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def meta(self,blocks=None):
        blocks=blocks or fixture();a=[C.create_string_buffer(bytes(x)) for x in blocks[:3]];out=C.create_string_buffer(4168);n=C.c_uint()
        self.assertEqual(self.lib.plan(*a,out,C.byref(n)),0);return bytearray(out.raw[:n.value])
    def obj(self,index,b=None,m=None,size=4096):
        m=m if m is not None else self.meta();b=b if b is not None else fixture()[3+index]
        a=C.create_string_buffer(bytes(m));v=C.create_string_buffer(bytes(b));before=v.raw;o=Result()
        C.memset(C.byref(o),0xa5,C.sizeof(o));rc=self.lib.obj(a,index,v,size,C.byref(o));self.assertEqual(v.raw,before)
        self.assertEqual(bytes(o),bytes([0])*C.sizeof(o) if rc else bytes(Result(1,1,1)));return rc
    def graph(self,blocks,m=None):
        m=m if m is not None else self.meta(blocks);a=C.create_string_buffer(bytes(m));buf=[C.create_string_buffer(bytes(x)) for x in blocks[3:10]]
        arr=(C.c_void_p*len(buf))(*[C.cast(x,C.c_void_p) for x in buf]);return self.lib.graph(a,arr)
    def omap(self,b=None,m=None):
        m=m if m is not None else self.meta();b=b if b is not None else fixture()[-1];a=C.create_string_buffer(bytes(m));v=C.create_string_buffer(bytes(b));out=Omap();rc=self.lib.omap(a,v,4096,C.byref(out))
        if rc:self.assertEqual(bytes(out),bytes(C.sizeof(out)))
        return rc,out
    def test_complete_seven_object_shapes_graph_and_omap(self):
        blocks=fixture();m=self.meta(blocks);self.assertEqual(len(m),408)
        self.assertEqual(self.lib.meta(C.create_string_buffer(bytes(m)),len(m),1000),1)
        for i in range(7):self.assertEqual(self.obj(i,blocks[i+3],m),0)
        self.assertEqual(self.graph(blocks,m),1);rc,o=self.omap(blocks[-1],m);self.assertEqual((rc,o.tree,o.tree_type),(0,101,0x40000002))
    def test_metadata_schema_and_all_plan_coordinate_collisions_refuse(self):
        for off,fmt,val in [(7,'B',1),(24,'Q',999),(32,'Q',0),(40,'Q',0),(48,'Q',4),(56,'Q',20),(80,'Q',1001),(112,'I',12),(116,'I',127),(120,'Q',1),(140,'I',1),(144,'Q',1),(168,'Q',20),(160,'Q',22)]:
            m=self.meta();struct.pack_into('<'+fmt,m,off,val)
            self.assertEqual(self.lib.meta(C.create_string_buffer(bytes(m)),len(m),1000),0,(off,val))
        m=self.meta()
        for size in [0,127,407,409]:self.assertEqual(self.lib.meta(C.create_string_buffer(bytes(m)),size,1000),0)
    def test_actual_checksum_and_mapped_object_identity_are_independent(self):
        for i in range(7):
            for off in [0,8,16,24,28,500,4095]:
                b=fixture()[i+3];b[off]^=1;self.assertNotEqual(self.obj(i,b),0)
            for off,fmt,val in [(8,'Q',9000),(16,'Q',0),(16,'Q',TX+1),(24,'I',0x40000005),(28,'I',123)]:
                b=fixture()[i+3];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.obj(i,b),0)
    def test_previous_modification_xid_is_valid_future_xid_is_not(self):
        for i in range(7):
            b=fixture()[i+3];struct.pack_into('<Q',b,16,TX-10);af.stamp(b);self.assertEqual(self.obj(i,b),0)
    def test_spaceman_sizes_table_offsets_and_free_queue_links(self):
        for off,fmt,val in [(32,'I',8192),(36,'I',0),(40,'I',0),(44,'I',0),(48,'Q',513),(72,'Q',513),(80,'I',4095),(144,'I',2),(152,'Q',513),(208,'Q',9000)]:
            b=fixture()[3];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.obj(0,b),0,(off,val))
    def test_reaper_flags_buffer_and_list_identity_bounds(self):
        for off,fmt,val in [(40,'Q',3),(48,'Q',9000),(56,'Q',9000),(64,'I',0),(64,'I',4),(68,'I',8),(108,'I',4096)]:
            b=fixture()[6];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.obj(3,b),0,(off,val))
        for off,val in [(44,0),(44,101),(48,101),(52,100),(56,100),(60,100),(68,32)]:
            b=fixture()[7];struct.pack_into('<I',b,off,val);af.stamp(b);self.assertNotEqual(self.obj(4,b),0,(off,val))
    def test_btree_root_level_flags_table_and_footer_boundaries(self):
        for i in [1,2,5,6]:
            for off,fmt,val in [(32,'H',0x8000),(32,'H',8),(34,'H',33),(36,'I',0xffffffff),(40,'H',4095),(42,'H',4095),(44,'H',4095),(46,'H',4095)]:
                b=fixture()[i+3];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.obj(i,b),0,(i,off,val))
        for off,val in [(4060,8192),(4064,0),(4068,0),(4072,8192),(4076,8192)]:
            b=fixture()[4];struct.pack_into('<I',b,off,val);af.stamp(b);self.assertNotEqual(self.obj(1,b),0)
    def test_btree_record_overlap_unsorted_keys_and_value_offsets(self):
        for off,fmt,val in [(56,'H',65535),(58,'H',65535),(58,'H',1),(60,'H',0),(62,'H',8),(72,'Q',TX)]:
            b=fixture()[4];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.obj(1,b),0,(off,val))
    def test_btree_child_and_reaper_chain_cross_references(self):
        blocks=fixture();struct.pack_into('<Q',blocks[4],4048,9000);af.stamp(blocks[4]);self.assertEqual(self.graph(blocks),0)
        blocks=fixture();struct.pack_into('<H',blocks[8],34,1);af.stamp(blocks[8]);self.assertEqual(self.graph(blocks),0)
        blocks=fixture();struct.pack_into('<Q',blocks[7],32,1028);af.stamp(blocks[7]);self.assertEqual(self.graph(blocks),0)
        blocks=fixture();struct.pack_into('<I',blocks[6],68,0);af.stamp(blocks[6]);self.assertEqual(self.graph(blocks),0)
    def test_omap_identity_tree_type_bounds_and_transition_flags(self):
        for off,fmt,val in [(8,'Q',101),(16,'Q',0),(16,'Q',TX+1),(24,'I',0x8000000b),(28,'I',1),(32,'I',2),(40,'I',2),(48,'Q',512),(48,'Q',0),(64,'Q',TX+1),(72,'Q',1),(80,'Q',1),(56,'Q',512)]:
            b=fixture()[-1];struct.pack_into('<'+fmt,b,off,val);af.stamp(b);self.assertNotEqual(self.omap(b)[0],0,(off,val))
    def test_variable_toc_representation_and_duplicate_child_shape(self):
        b=tree(1029,False,0,[(TX-2,100,1)])
        struct.pack_into('<H',b,32,2);struct.pack_into('<HHHH',b,56,0,16,8,8);af.stamp(b)
        self.assertEqual(self.obj(5,b),0)

if __name__=='__main__':unittest.main()
