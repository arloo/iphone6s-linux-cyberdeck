# SPDX-License-Identifier: MIT
"""APFS free-queue ghosts: implicit one-block leaf values and root-scoped permission."""
import struct,unittest
import test_n71_apfs_objects as obj
import test_n71_apfs_superblock as af
class GhostTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):obj.ObjectCoreTests.setUpClass.__func__(cls)
 @classmethod
 def tearDownClass(cls):obj.ObjectCoreTests.tearDownClass.__func__(cls)
 def meta(self,blocks=None):return obj.ObjectCoreTests.meta(self,blocks)
 def validate(self,index,b,m=None):return obj.ObjectCoreTests.obj(self,index,b,m)
 def graph(self,blocks,m=None):return obj.ObjectCoreTests.graph(self,blocks,m)
 def ghost(self,b,root_permission=True,variable=False):
  if variable:
   flags=struct.unpack_from('<H',b,32)[0]&~4
   struct.pack_into('<H',b,32,flags);struct.pack_into('<HHHH',b,56,0,16,0xffff,0)
  else:struct.pack_into('<H',b,58,0xffff)
  if struct.unpack_from('<H',b,32)[0]&1:
   old=struct.unpack_from('<I',b,4056)[0]
   struct.pack_into('<I',b,4056,(old|4) if root_permission else (old&~4))
  af.stamp(b);return b
 def test_root_leaf_fixed_ghost_is_an_implicit_value(self):
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]))
  self.assertEqual(self.validate(2,b),0)
 def test_ghost_without_root_permission_or_in_an_index_node_refuses(self):
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]),False)
  self.assertNotEqual(self.validate(2,b),0)
  b=self.ghost(obj.fixture()[4]);self.assertNotEqual(self.validate(1,b),0)
 def test_nonroot_leaf_inherits_only_its_actual_root_policy(self):
  blocks=obj.fixture();blocks[8]=self.ghost(blocks[8]);struct.pack_into('<I',blocks[4],4056,12);af.stamp(blocks[4])
  self.assertEqual(self.validate(5,blocks[8]),0);self.assertEqual(self.graph(blocks),1)
  struct.pack_into('<I',blocks[4],4056,8);af.stamp(blocks[4]);self.assertEqual(self.graph(blocks),0)
  struct.pack_into('<I',blocks[5],4056,12);af.stamp(blocks[5]);self.assertEqual(self.graph(blocks),0)
 def test_orphan_or_ambiguously_owned_ghost_node_refuses(self):
  blocks=obj.fixture();blocks[8]=self.ghost(blocks[8]);blocks[4]=obj.tree(1025,True,0,[])
  self.assertEqual(self.graph(blocks),0)
  blocks=obj.fixture();blocks[8]=self.ghost(blocks[8]);struct.pack_into('<I',blocks[4],4056,12);af.stamp(blocks[4])
  blocks[5]=obj.tree(1026,True,1,[(obj.TX-2,100,1029)]);struct.pack_into('<I',blocks[5],4056,12);af.stamp(blocks[5])
  self.assertEqual(self.graph(blocks),0)
 def test_ghost_key_bounds_and_sort_order_remain_mandatory(self):
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1),(obj.TX-1,200,1)]))
  self.assertEqual(self.validate(2,b),0)
  struct.pack_into('<Q',b,72,obj.TX);af.stamp(b);self.assertNotEqual(self.validate(2,b),0)
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]));struct.pack_into('<H',b,56,0xffff);af.stamp(b);self.assertNotEqual(self.validate(2,b),0)
 def test_only_the_documented_invalid_value_offset_is_a_ghost(self):
  for offset in [0,1,4095,65534]:
   b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]));struct.pack_into('<H',b,58,offset);af.stamp(b)
   self.assertNotEqual(self.validate(2,b),0,offset)
 def test_variable_toc_ghost_has_no_value_length(self):
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]),variable=True);self.assertEqual(self.validate(2,b),0)
  struct.pack_into('<H',b,62,8);af.stamp(b);self.assertNotEqual(self.validate(2,b),0)
 def test_ghost_payload_bytes_are_not_interpreted_or_followed(self):
  b=self.ghost(obj.tree(1026,True,0,[(obj.TX-2,100,1)]));b[4048:4056]=b'\xff'*8;af.stamp(b)
  self.assertEqual(self.validate(2,b),0)
if __name__=='__main__':unittest.main()
