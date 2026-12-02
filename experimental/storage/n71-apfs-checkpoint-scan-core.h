/* SPDX-License-Identifier: MIT */
#ifndef N71_APFS_CHECKPOINT_SCAN_CORE_H
#define N71_APFS_CHECKPOINT_SCAN_CORE_H
#include "n71-apfs-checkpoint-pair-core.h"
#include "n71-descriptor-scan-plan-core.h"
/* Userspace CPU-only parser: never include in a kernel-stack callback.
 * Apple File System Reference, Container/Mounting and checkpoint maps:
 * https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf
 * A descriptor-complete candidate is NOT a mounted/ephemeral-object-validated
 * checkpoint. All identifiers/references below are owner-private, never logged. */
#define N71_APFS_SCAN_MAX_MAPPINGS 1024U
struct n71_apfs_scan_result {
 unsigned full_coverage,anchor_valid,same_container_uuid;
 unsigned nxsb_candidates,complete_groups,incomplete_groups,foreign_uuid_candidates;
 unsigned newest_descriptor_complete_found,mapping_count,volume_slots;
 unsigned wrapped_group,multi_map_group;
};
struct n71_apfs_scan_private {
 struct n71_apfs_checkpoint_pair_refs refs;
 unsigned long long xid;
 unsigned selected_slot,descriptor_index,descriptor_length,data_index,data_length;
};
struct n71_apfs_scan_map_key {
 unsigned long long fs,oid,physical;
 unsigned blocks;
};
static inline int n71_apfs_scan_uuid_equal(const unsigned char *a,const unsigned char *b)
{
 unsigned i;for(i=72;i<88;i++)if(a[i]!=b[i])return 0;return 1;
}
/* 0: complete supported descriptor group; 1: incomplete/malformed; 2: a
 * supported-size scan cannot evaluate this candidate. Never silently select
 * an older group when an unevaluated candidate has an equal/newer XID. */
static inline int n71_apfs_scan_group(const unsigned char *ring,unsigned slots,
 unsigned at,unsigned long long partition_blocks,
 const struct n71_apfs_superblock_result *anchor,
 struct n71_apfs_scan_private *out,unsigned *mapping_count,unsigned *volume_slots)
{
 const unsigned char *nx=ring+4096ULL*at;
 struct n71_apfs_superblock_result a;
 struct n71_apfs_scan_private p={0};
 struct n71_apfs_scan_map_key keys[N71_APFS_SCAN_MAX_MAPPINGS];
 unsigned di,dl,ai,al,k,i,j,total=0,spaceman_found=0,reaper_found=0;
 unsigned long long xid=n71_layout_le64(nx+16),spaceman,reaper;
 int rc=n71_apfs_superblock_parse(nx,4096U,partition_blocks,&a);
 if(rc)return rc==-7||rc==-8 ? 2 : 1;
 if(a.container_blocks!=anchor->container_blocks||a.desc_base!=anchor->desc_base||
    a.desc_blocks!=anchor->desc_blocks||a.data_base!=anchor->data_base||
    a.data_blocks!=anchor->data_blocks)return 2;
 di=n71_layout_le32(nx+136);dl=n71_layout_le32(nx+140);
 ai=n71_layout_le32(nx+144);al=n71_layout_le32(nx+148);
 if(di>=slots||dl<2U||dl>slots||
    (di+(unsigned long long)dl-1ULL)%slots!=at||
    n71_layout_le32(nx+128)>=slots||n71_layout_le32(nx+132)>=a.data_blocks||
    !n71_apfs_ring_contains(ai,al,a.data_blocks,ai)||!a.omap_block)return 1;
 spaceman=n71_layout_le64(nx+152);reaper=n71_layout_le64(nx+168);
 if(!spaceman)return 1;
 p.refs.container_blocks=a.container_blocks;p.refs.desc_base=a.desc_base;
 p.refs.desc_blocks=a.desc_blocks;p.refs.data_base=a.data_base;
 p.refs.data_blocks=a.data_blocks;p.refs.omap_block=a.omap_block;
 for(k=0;k<dl-1U;k++) {
  unsigned slot=(unsigned)((di+(unsigned long long)k)%slots);
  const unsigned char *map=ring+4096ULL*slot;
  unsigned count=n71_layout_le32(map+36),flags=n71_layout_le32(map+32);
  if(n71_apfs_fletcher64(map,4096U)!=n71_layout_le64(map)||
     n71_layout_le32(map+24)!=0x4000000cU||n71_layout_le32(map+28)||
     n71_layout_le64(map+8)!=a.desc_base+slot||
     n71_layout_le64(map+16)!=xid||count>(4096U-40U)/40U)return 1;
  if(flags&~1U)return 2;
  if(!!(flags&1U)!=(k==dl-2U))return 1;
  if(count>N71_APFS_SCAN_MAX_MAPPINGS-total)return 2;
  for(i=0;i<count;i++) {
   const unsigned char *m=map+40U+40U*i;
   unsigned type=n71_layout_le32(m),size=n71_layout_le32(m+8);
   unsigned blocks=(unsigned)((size+4095ULL)/4096ULL);
   unsigned long long physical=n71_layout_le64(m+32),fs=n71_layout_le64(m+16);
   unsigned long long oid=n71_layout_le64(m+24);
   if(!size||!oid||(type&0xc0000000U)!=0x80000000U||!(type&0xffffU)||
      !n71_apfs_extent_valid(physical,blocks,a.container_blocks)||
      physical<a.data_base||physical-a.data_base>=a.data_blocks||
      !n71_apfs_ring_extent(ai,al,a.data_blocks,(unsigned)(physical-a.data_base),blocks))return 1;
   for(j=0;j<total;j++)if((keys[j].fs==fs&&keys[j].oid==oid)||
      (physical<keys[j].physical+keys[j].blocks&&keys[j].physical<physical+blocks))return 1;
   keys[total].fs=fs;keys[total].oid=oid;keys[total].physical=physical;keys[total].blocks=blocks;total++;
   if(!fs&&oid==spaceman) {
    if((type&0xffffU)!=5U||n71_layout_le32(m+4)||size<32U)return 1;
    spaceman_found=1;p.refs.spaceman_block=physical;p.refs.spaceman_blocks=blocks;
   }
   if(reaper&&!fs&&oid==reaper) {
    if((type&0xffffU)!=17U||n71_layout_le32(m+4)||size<32U)return 1;
    reaper_found=1;p.refs.reaper_block=physical;p.refs.reaper_blocks=blocks;
   }
  }
 }
 if(!total||!spaceman_found||(reaper&&!reaper_found))return 1;
 p.xid=xid;p.selected_slot=at;p.descriptor_index=di;p.descriptor_length=dl;
 p.data_index=ai;p.data_length=al;*out=p;*mapping_count=total;*volume_slots=a.used_volume_slots;
 return 0;
}
static inline int n71_apfs_checkpoint_scan(const unsigned char *block_zero,
 const unsigned char *ring,unsigned long long ring_bytes,
 unsigned long long partition_blocks,struct n71_apfs_scan_result *out,
 struct n71_apfs_scan_private *selected)
{
 struct n71_apfs_scan_result v={0};struct n71_apfs_scan_private best={0};
 struct n71_apfs_superblock_result a;unsigned at,tied=0;
 unsigned long long unsupported_xid=0;
 if(out)*out=v;
 if(selected)*selected=best;
 if(!out||!selected||!block_zero||!ring||
    n71_apfs_superblock_parse(block_zero,4096U,partition_blocks,&a)||
    !a.desc_blocks||a.desc_blocks>N71_SCAN_MAX_BLOCKS||
    ring_bytes!=4096ULL*a.desc_blocks)return -1;
 v.anchor_valid=v.full_coverage=1;
 for(at=0;at<a.desc_blocks;at++) {
  const unsigned char *nx=ring+4096ULL*at;
  struct n71_apfs_scan_private candidate={0};unsigned maps=0,volumes=0;
  unsigned long long xid;int rc;
  if(!n71_layout_magic(nx+32,"NXSB",4)||
     n71_apfs_fletcher64(nx,4096U)!=n71_layout_le64(nx)||
     n71_layout_le32(nx+24)!=0x80000001U||n71_layout_le32(nx+28)||
     n71_layout_le64(nx+8)!=1ULL||!n71_layout_le64(nx+16))continue;
  if(!n71_apfs_scan_uuid_equal(block_zero,nx)){v.foreign_uuid_candidates++;continue;}
  v.nxsb_candidates++;xid=n71_layout_le64(nx+16);
  rc=n71_apfs_scan_group(ring,a.desc_blocks,at,partition_blocks,&a,&candidate,&maps,&volumes);
  if(rc==2){if(xid>unsupported_xid)unsupported_xid=xid;continue;}
  if(rc){v.incomplete_groups++;continue;}
  v.complete_groups++;
  if(xid>best.xid){best=candidate;v.mapping_count=maps;v.volume_slots=volumes;tied=0;}
  else if(xid==best.xid)tied=1;
 }
 if(!best.xid){*out=v;return -2;}
 if(tied||unsupported_xid>=best.xid){*out=v;return -3;}
 v.same_container_uuid=v.newest_descriptor_complete_found=1;
 v.wrapped_group=best.descriptor_index+best.descriptor_length>a.desc_blocks;
 v.multi_map_group=best.descriptor_length>2U;
 *out=v;*selected=best;return 0;
}
#endif
