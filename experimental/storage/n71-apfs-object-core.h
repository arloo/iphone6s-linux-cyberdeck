/* SPDX-License-Identifier: MIT */
#ifndef N71_APFS_OBJECT_CORE_H
#define N71_APFS_OBJECT_CORE_H
#include "n71-apfs-object-plan-core.h"
/* CPU-only structural checks from Apple File System Reference: objects,
 * free-queue B-trees, spaceman, reaper and OMAP. No allocator action, child
 * disk read, mount, raw payload/hash output or transaction-ID logging. */
#define N71_OBJ_READ_MAX_MAPS 11U
struct n71_obj_result { unsigned checksum_header,mapping_identity,local_shape; };
struct n71_obj_omap_refs { unsigned long long tree,snapshot_tree; unsigned tree_type; };
static inline unsigned n71_obj_le16(const unsigned char *p)
{ return (unsigned)p[0]|((unsigned)p[1]<<8); }
static inline unsigned n71_obj_count(const unsigned char *m)
{ return n71_layout_le32(m+112); }
static inline const unsigned char *n71_obj_entry(const unsigned char *m,unsigned i)
{ return m+128U+40U*i; }
static inline int n71_obj_metadata_valid(const unsigned char *m,unsigned bytes,
 unsigned long long partition_blocks)
{
 unsigned i,j,n;unsigned long long container;
 if(!m||bytes<128U||!n71_layout_magic(m,"N71OBJ1",7)||m[7]||
    n71_layout_le32(m+116)!=128U||n71_layout_le64(m+120)||
    n71_layout_le64(m+24)!=partition_blocks||partition_blocks<2ULL||
    partition_blocks>15625000ULL||!n71_layout_le64(m+32))return 0;
 n=n71_obj_count(m);container=n71_layout_le64(m+80);
 if(!n||n>N71_OBJ_READ_MAX_MAPS||bytes!=128U+40U*n||
    !container||container>partition_blocks||
    !n71_apfs_extent_valid(n71_layout_le64(m+88),n71_layout_le32(m+104),container)||
    !n71_apfs_extent_valid(n71_layout_le64(m+96),n71_layout_le32(m+108),container)||
    n71_layout_le64(m+40)<n71_layout_le64(m+88)||
    n71_layout_le64(m+48)!=n71_layout_le64(m+40)+1ULL||
    n71_layout_le64(m+48)-n71_layout_le64(m+88)>=n71_layout_le32(m+104)||
    !n71_apfs_extent_valid(n71_layout_le64(m+56),1U,container)||
    !n71_layout_le64(m+64)||!n71_layout_le64(m+72))return 0;
 for(i=0;i<n;i++) {
  const unsigned char *e=n71_obj_entry(m,i);unsigned type=n71_layout_le32(e);
  unsigned long long at=n71_layout_le64(e+32);
  if((type&0xffff0000U)!=0x80000000U||n71_layout_le32(e+8)!=4096U||
     n71_layout_le32(e+12)||n71_layout_le64(e+16)||!n71_layout_le64(e+24)||
     !n71_apfs_extent_valid(at,1U,container)||
     at<n71_layout_le64(m+96)||at-n71_layout_le64(m+96)>=n71_layout_le32(m+108))return 0;
  for(j=0;j<i;j++) {
   const unsigned char *q=n71_obj_entry(m,j);
   if(n71_layout_le64(q+24)==n71_layout_le64(e+24)||n71_layout_le64(q+32)==at)return 0;
  }
 }
 /* Every planned single-block target must be distinct, including OMAP. */
 for(i=0;i<n+4U;i++) {
  unsigned long long a=i==0?0:i==1?n71_layout_le64(m+40):i==2?n71_layout_le64(m+48):
   i==n+3U?n71_layout_le64(m+56):n71_layout_le64(n71_obj_entry(m,i-3U)+32);
  if(a>=container)return 0;
  for(j=0;j<i;j++) {
   unsigned long long b=j==0?0:j==1?n71_layout_le64(m+40):j==2?n71_layout_le64(m+48):
    j==n+3U?n71_layout_le64(m+56):n71_layout_le64(n71_obj_entry(m,j-3U)+32);
   if(a==b)return 0;
  }
 }
 return 1;
}
static inline int n71_obj_find(const unsigned char *m,unsigned long long oid,unsigned type,unsigned subtype)
{
 unsigned i;
 for(i=0;i<n71_obj_count(m);i++) {
  const unsigned char *e=n71_obj_entry(m,i);
  if(n71_layout_le64(e+24)==oid&&(n71_layout_le32(e)&65535U)==type&&n71_layout_le32(e+4)==subtype)return (int)i;
 }
 return -1;
}
struct n71_obj_record { unsigned key,key_bytes,value,value_bytes,ghost; };
static inline int n71_obj_btree_record(const unsigned char *b,unsigned bytes,unsigned i,
 struct n71_obj_record *out)
{
 unsigned flags=n71_obj_le16(b+32),n=n71_layout_le32(b+36),root=flags&1U;
 unsigned table=56U+n71_obj_le16(b+40),table_bytes=n71_obj_le16(b+42);
 unsigned end=bytes-(root?40U:0U),keybase=table+table_bytes;
 unsigned free_at=keybase+n71_obj_le16(b+44),free_end=free_at+n71_obj_le16(b+46);
 unsigned entry=(flags&4U)?4U:8U,koff,voff,klen,vlen;
 const unsigned char *p;
 if(!out||i>=n||table>end||table_bytes>end-table||keybase>end||
    free_at<keybase||free_at>end||free_end<free_at||free_end>end||n>table_bytes/entry)return 0;
 p=b+table+entry*i;koff=n71_obj_le16(p);voff=n71_obj_le16(p+((flags&4U)?2U:4U));
 klen=(flags&4U)?16U:n71_obj_le16(p+2);vlen=(flags&4U)?8U:n71_obj_le16(p+6);
 if(klen!=16U||koff==65535U||koff>free_at-keybase||klen>free_at-keybase-koff)return 0;
 out->key=keybase+koff;out->key_bytes=klen;out->ghost=0;
 if(voff==65535U) {
  /* Apple BTREE_ALLOW_GHOSTS: a free-queue leaf ghost is an implicit
   * one-block extent, not missing data and never a pointer to read.
   * Nonroot leaf syntax is provisional; graph validation below MUST
   * establish the owning root's permission. Never permit index ghosts. */
  if(!(flags&2U)||n71_obj_le16(b+34)||n71_layout_le32(b+28)!=9U||
     (!(flags&4U)&&vlen!=0U)||
     (root&&!(n71_layout_le32(b+bytes-40U)&4U)))return 0;
  out->value=out->value_bytes=0;out->ghost=1;return 1;
 }
 if(vlen!=8U||voff>end-free_end||voff<vlen)return 0;
 out->value=end-voff;out->value_bytes=vlen;return 1;
}
static inline int n71_obj_btree_local(const unsigned char *b,unsigned bytes,unsigned type)
{
 unsigned flags=n71_obj_le16(b+32),level=n71_obj_le16(b+34),n=n71_layout_le32(b+36),i,j;
 unsigned root=flags&1U,entry=(flags&4U)?4U:8U;
 unsigned table=56U+n71_obj_le16(b+40),table_bytes=n71_obj_le16(b+42),end=bytes-(root?40U:0U),keybase;
 unsigned long long previous_xid=0,previous_addr=0;
 if((flags&~7U)||!!root!=(type==2U)||!!(flags&2U)!=(level==0U)||level>32U||
    n71_layout_le32(b+28)!=9U||table>end||table_bytes>end-table||n>table_bytes/entry)return 0;
 keybase=table+table_bytes;
 if(n71_obj_le16(b+44)>end-keybase||
    n71_obj_le16(b+46)>end-keybase-n71_obj_le16(b+44))return 0;
 if(root) {
  const unsigned char *f=b+bytes-40U;
  if(n71_layout_le32(f+4)!=bytes||n71_layout_le32(f+8)!=16U||n71_layout_le32(f+12)!=8U||
     n71_layout_le32(f+16)>bytes||n71_layout_le32(f+20)>bytes||
     n71_layout_le64(f+24)<n||!n71_layout_le64(f+32))return 0;
 }
 for(i=0;i<n;i++) {
  struct n71_obj_record a;unsigned long long xid,address;
  if(!n71_obj_btree_record(b,bytes,i,&a))return 0;
  xid=n71_layout_le64(b+a.key);address=n71_layout_le64(b+a.key+8);
  if(i&&(xid<previous_xid||(xid==previous_xid&&address<=previous_addr)))return 0;
  previous_xid=xid;previous_addr=address;
  for(j=0;j<i;j++) {
   struct n71_obj_record q;if(!n71_obj_btree_record(b,bytes,j,&q))return 0;
   if((a.key<q.key+q.key_bytes&&q.key<a.key+a.key_bytes)||
      (a.value<q.value+q.value_bytes&&q.value<a.value+a.value_bytes))return 0;
  }
 }
 return 1;
}
static inline int n71_obj_spaceman_local(const unsigned char *m,const unsigned char *b,unsigned bytes)
{
 unsigned i;unsigned long long container=n71_layout_le64(m+80);
 if(bytes<344U||n71_layout_le32(b+32)!=4096U||!n71_layout_le32(b+36)||
    !n71_layout_le32(b+40)||!n71_layout_le32(b+44)||(n71_layout_le32(b+144)&~1U))return 0;
 for(i=0;i<2;i++) {
  const unsigned char *d=b+48U+48U*i;
  unsigned long long blocks=n71_layout_le64(d),chunks=n71_layout_le64(d+8);
  unsigned cibs=n71_layout_le32(d+16),cabs=n71_layout_le32(d+20),offset=n71_layout_le32(d+32),count=cabs?cabs:cibs;
  if(blocks>container||n71_layout_le64(d+24)>blocks||chunks>blocks||cibs>chunks||cabs>cibs)return 0;
  if(!i&&!blocks)return 0;
  if(count&&(offset<344U||offset>bytes||count>(bytes-offset)/8U))return 0;
 }
 if(n71_layout_le32(b+144)&1U) {
  unsigned size=n71_layout_le32(b+340);
  if(!n71_layout_le32(b+336)||size<344U||size>bytes)return 0;
 }
 if(n71_layout_le64(b+152)>container||
    (n71_layout_le32(b+164)&&!n71_apfs_extent_valid(n71_layout_le64(b+168),n71_layout_le32(b+164),container))||
    (n71_layout_le64(b+152)&&!n71_apfs_extent_valid(n71_layout_le64(b+176),n71_layout_le64(b+152),container)))return 0;
 for(i=0;i<3;i++) {
  unsigned long long oid=n71_layout_le64(b+200U+40U*i+8U);
  if(oid&&n71_obj_find(m,oid,2U,9U)<0)return 0;
 }
 return 1;
}
static inline int n71_obj_reaper_local(const unsigned char *m,const unsigned char *b,unsigned bytes)
{
 unsigned count=n71_layout_le32(b+68),flags=n71_layout_le32(b+64);
 unsigned long long head=n71_layout_le64(b+48),tail=n71_layout_le64(b+56);
 if(bytes<112U||!(flags&1U)||(flags&~3U)||n71_layout_le64(b+40)>n71_layout_le64(b+32)||
    n71_layout_le32(b+108)>bytes-112U||count>n71_obj_count(m))return 0;
 if(!count)return !head&&!tail;
 return head&&tail&&n71_obj_find(m,head,18U,0U)>=0&&n71_obj_find(m,tail,18U,0U)>=0;
}
static inline int n71_obj_reap_list_local(const unsigned char *m,const unsigned char *b,unsigned bytes)
{
 unsigned maximum=n71_layout_le32(b+44),count=n71_layout_le32(b+48),i;
 unsigned long long next=n71_layout_le64(b+32);
 if(bytes<64U||!maximum||maximum>(bytes-64U)/40U||count>maximum||
    (next&&n71_obj_find(m,next,18U,0U)<0))return 0;
 for(i=52;i<=60;i+=4) {
  unsigned at=n71_layout_le32(b+i);if(at!=0xffffffffU&&at>=maximum)return 0;
 }
 for(i=0;i<maximum;i++) {
  const unsigned char *e=b+64U+40U*i;unsigned flags=n71_layout_le32(e+4);
  if(flags&~31U)return 0;
  if(flags&1U) {
   unsigned next_index=n71_layout_le32(e);
   if(next_index!=0xffffffffU&&next_index>=maximum)return 0;
  }
 }
 return 1;
}
static inline int n71_obj_validate(const unsigned char *m,unsigned index,const unsigned char *b,unsigned bytes,
 struct n71_obj_result *out)
{
 struct n71_obj_result v={0};const unsigned char *e;unsigned type;unsigned long long xid;
 if(out)*out=v;
 if(!m||!b||!out||index>=n71_obj_count(m)||bytes!=4096U)return -1;
 e=n71_obj_entry(m,index);type=n71_layout_le32(e)&65535U;xid=n71_layout_le64(b+16);
 if(n71_apfs_fletcher64(b,bytes)!=n71_layout_le64(b)||
    n71_layout_le32(b+24)!=n71_layout_le32(e)||n71_layout_le32(b+28)!=n71_layout_le32(e+4)||
    n71_layout_le64(b+8)!=n71_layout_le64(e+24)||!xid||xid>n71_layout_le64(m+32))return -2;
 v.checksum_header=v.mapping_identity=1;
 if(type==5U) { if(!n71_obj_spaceman_local(m,b,bytes))return -3; }
 else if(type==17U) { if(!n71_obj_reaper_local(m,b,bytes))return -3; }
 else if(type==18U) { if(!n71_obj_reap_list_local(m,b,bytes))return -3; }
 else if(type==2U||type==3U) { if(!n71_obj_btree_local(b,bytes,type))return -3; }
 else return -4;
 v.local_shape=1;*out=v;return 0;
}
static inline int n71_obj_graph_valid(const unsigned char *m,const unsigned char *const *data)
{
 unsigned i,j,n=n71_obj_count(m),owner[N71_OBJ_READ_MAX_MAPS];
 if(!n||n>N71_OBJ_READ_MAX_MAPS||!data)return 0;
 for(i=0;i<n;i++)owner[i]=~0U;
 /* Resolve each root's own policy along validated child identities/levels.
  * A different tree's permission cannot authorize an orphan/shared node. */
 for(i=0;i<n;i++)if((n71_layout_le32(data[i]+24)&65535U)==2U) {
  unsigned queue[N71_OBJ_READ_MAX_MAPS],head=0,tail=0,seen=0;
  unsigned allow_ghosts=!!(n71_layout_le32(data[i]+4096U-40U)&4U);
  queue[tail++]=i;
  while(head<tail) {
   unsigned at=queue[head++];const unsigned char *b=data[at];
   if(seen&(1U<<at))return 0;
   seen|=1U<<at;
   if(owner[at]!=~0U&&owner[at]!=i)return 0;
   owner[at]=i;
   for(j=0;j<n71_layout_le32(b+36);j++) {
    struct n71_obj_record rec;
    if(!n71_obj_btree_record(b,4096U,j,&rec))return 0;
    if(rec.ghost&&!allow_ghosts)return 0;
    if(n71_obj_le16(b+34)) {
     int child;
     if(rec.ghost)return 0;
     child=n71_obj_find(m,n71_layout_le64(b+rec.value),3U,9U);
     if(child<0||n71_obj_le16(data[child]+34)+1U!=n71_obj_le16(b+34)||tail>=n)return 0;
     queue[tail++]=(unsigned)child;
    }
   }
  }
 }
 for(i=0;i<n;i++) {
  const unsigned char *b=data[i];unsigned type=n71_layout_le32(b+24)&65535U;
  if(type==3U)for(j=0;j<n71_layout_le32(b+36);j++) {
   struct n71_obj_record rec;
   if(!n71_obj_btree_record(b,4096U,j,&rec)||(rec.ghost&&owner[i]==~0U))return 0;
  }
  if(type==17U) {
   unsigned count=n71_layout_le32(b+68),seen=0;unsigned long long at=n71_layout_le64(b+48),last=0;
   while(at) {
    int pos=n71_obj_find(m,at,18U,0U);
    if(pos<0||seen>=n)return 0;
    last=at;at=n71_layout_le64(data[pos]+32);seen++;
   }
   if(seen!=count||last!=n71_layout_le64(b+56))return 0;
  }
 }
 return 1;
}
static inline int n71_obj_omap_validate(const unsigned char *m,const unsigned char *b,unsigned bytes,
 struct n71_obj_omap_refs *out)
{
 struct n71_obj_omap_refs v={0};unsigned long long xid;
 if(out)*out=v;
 if(!m||!b||!out||bytes!=4096U)return -1;
 xid=n71_layout_le64(b+16);
 if(n71_apfs_fletcher64(b,bytes)!=n71_layout_le64(b)||
    n71_layout_le32(b+24)!=0x4000000bU||n71_layout_le32(b+28)||
    n71_layout_le64(b+8)!=n71_layout_le64(m+56)||!xid||xid>n71_layout_le64(m+32))return -2;
 /* Only a non-transitioning, headered physical OMAP tree is supported here. */
 if((n71_layout_le32(b+32)&~1U)||n71_layout_le32(b+40)!=0x40000002U||
    !n71_apfs_extent_valid(n71_layout_le64(b+48),1U,n71_layout_le64(m+80))||
    n71_layout_le64(b+72)||n71_layout_le64(b+80)||
    n71_layout_le64(b+64)>xid)return -3;
 v.tree=n71_layout_le64(b+48);v.snapshot_tree=n71_layout_le64(b+56);v.tree_type=n71_layout_le32(b+40);
 if(v.snapshot_tree&&(n71_layout_le32(b+44)!=0x40000002U||
    !n71_apfs_extent_valid(v.snapshot_tree,1U,n71_layout_le64(m+80))))return -3;
 *out=v;return 0;
}
#endif
