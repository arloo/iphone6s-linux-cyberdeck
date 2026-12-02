/* SPDX-License-Identifier: MIT */
#ifndef N71_APFS_OBJECT_PLAN_CORE_H
#define N71_APFS_OBJECT_PLAN_CORE_H
#include "n71-apfs-checkpoint-pair-core.h"
/* Owner-private PARSED metadata, never sector payload or checksum material.
 * Fixed 128-byte header, then 40-byte typed references. Reserved bytes are zero.
 * A bounded pair from the accepted descriptor scan is reused, not rescanned.
 * Original implementation from Apple File System Reference wire facts. */
#define N71_OBJ_META_HEADER 128U
#define N71_OBJ_META_MAX_MAPS 101U
#define N71_OBJ_META_MAX_BYTES (N71_OBJ_META_HEADER+40U*N71_OBJ_META_MAX_MAPS)
static inline void n71_obj_put32(unsigned char *p,unsigned v)
{ unsigned i;for(i=0;i<4;i++)p[i]=(unsigned char)(v>>(8U*i)); }
static inline void n71_obj_put64(unsigned char *p,unsigned long long v)
{ unsigned i;for(i=0;i<8;i++)p[i]=(unsigned char)(v>>(8U*i)); }
static inline int n71_obj_plan_from_pair(const unsigned char *anchor,
 const unsigned char *map,const unsigned char *nx,unsigned long long partition_blocks,
 unsigned long long map_relative,unsigned char *out,unsigned capacity,unsigned *bytes)
{
 struct n71_apfs_checkpoint_pair_result v;
 struct n71_apfs_checkpoint_pair_refs p;
 struct n71_apfs_superblock_result a;
 unsigned i,j,n;
 if(bytes)*bytes=0;
 if(!anchor||!map||!nx||!out||!bytes||capacity<N71_OBJ_META_HEADER)return -1;
 if(n71_apfs_superblock_parse(anchor,4096U,partition_blocks,&a)||
    n71_apfs_checkpoint_pair_parse(map,nx,4096U,partition_blocks,map_relative,&v,&p))return -2;
 for(i=72;i<88;i++)if(anchor[i]!=nx[i])return -2;
 if(a.container_blocks!=p.container_blocks||a.desc_base!=p.desc_base||
    a.desc_blocks!=p.desc_blocks||a.data_base!=p.data_base||a.data_blocks!=p.data_blocks)return -2;
 n=v.mapping_count;
 if(!n||n>N71_OBJ_META_MAX_MAPS||capacity<N71_OBJ_META_HEADER+40U*n)return -3;
 /* This object-reading candidate supports complete objects up to four blocks.
  * No rounding-away of an object's final bytes or unchecked headerless object. */
 for(i=0;i<n;i++) {
  const unsigned char *e=map+40U+40U*i;unsigned type=n71_layout_le32(e),size=n71_layout_le32(e+8);
  if(size<4096U||size>16384U||(size%4096U)||
     (type&0xffff0000U)!=0x80000000U)return -4;
 }
 for(i=0;i<N71_OBJ_META_HEADER+40U*n;i++)out[i]=0;
 { const unsigned char magic[8]={'N','7','1','O','B','J','1',0};for(i=0;i<8;i++)out[i]=magic[i]; }
 for(i=0;i<16;i++)out[8+i]=anchor[72+i];
 n71_obj_put64(out+24,partition_blocks);n71_obj_put64(out+32,n71_layout_le64(nx+16));
 n71_obj_put64(out+40,map_relative);n71_obj_put64(out+48,map_relative+1ULL);
 n71_obj_put64(out+56,p.omap_block);n71_obj_put64(out+64,n71_layout_le64(nx+152));
 n71_obj_put64(out+72,n71_layout_le64(nx+168));n71_obj_put64(out+80,p.container_blocks);
 n71_obj_put64(out+88,p.desc_base);n71_obj_put64(out+96,p.data_base);
 n71_obj_put32(out+104,p.desc_blocks);n71_obj_put32(out+108,p.data_blocks);
 n71_obj_put32(out+112,n);n71_obj_put32(out+116,N71_OBJ_META_HEADER);
 for(i=0;i<n;i++) {
  const unsigned char *e=map+40U+40U*i;unsigned char *q=out+N71_OBJ_META_HEADER+40U*i;
  n71_obj_put32(q,n71_layout_le32(e));n71_obj_put32(q+4,n71_layout_le32(e+4));
  n71_obj_put32(q+8,n71_layout_le32(e+8));
  for(j=0;j<3;j++)n71_obj_put64(q+16U+8U*j,n71_layout_le64(e+16U+8U*j));
 }
 *bytes=N71_OBJ_META_HEADER+40U*n;return 0;
}
#endif
