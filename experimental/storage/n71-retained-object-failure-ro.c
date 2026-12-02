// SPDX-License-Identifier: GPL-2.0-only
/* CPU-only diagnosis of already copied targets from the closed failed object
 * trial. No owner callback/MMIO/DMA operation or original-frame modification.
 * Any acquired original-owner reference is permanently retained. */
#include <linux/module.h>
#include <linux/init.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/bio.h>
#include <linux/blkdev.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/spinlock.h>
#include <linux/delay.h>
#define N71_APFS_OBJECT_PLAN 1
#include "../port0/n71_s3e_ro_block_core.h"
#include "n71-apfs-object-core.h"
#define OWNER_NAME "n71_s3e_apfs_objects_once"
struct n71_failed_object_owner {
 struct gendisk *disk;
 struct bio *bio[N71_READ_SERIES_COUNT],*pending_bio;
 void *target[N71_READ_SERIES_COUNT];
 struct task_struct *client;
 struct completion request_ready;
 spinlock_t lock;
 struct n71_ro_block_flow flow;
 unsigned int rejected,client_completed;
 int major,client_rc;
 bool prepared,registered,removed,pairs_equal,passed;
};
static bool armed,owner_hash_attested;
static unsigned long owner_module_addr,owner_state_addr;
module_param(armed,bool,0400);module_param(owner_hash_attested,bool,0400);
module_param(owner_module_addr,ulong,0400);module_param(owner_state_addr,ulong,0400);
static bool module_ram(unsigned long a,size_t n)
{
 unsigned long at,end;
 if(!a||!n||a>ULONG_MAX-(n-1)||!is_vmalloc_or_module_addr((void *)a)||
    !is_vmalloc_or_module_addr((void *)(a+n-1)))return false;
 end=(a+n-1)&PAGE_MASK;
 for(at=a&PAGE_MASK;;at+=PAGE_SIZE){
  struct page *p=vmalloc_to_page((void *)at);
  if(!p||!pfn_valid(page_to_pfn(p))||PageReserved(p)||PageSlab(p))return false;
  if(at==end)break;
 }
 return true;
}
static bool closed_failed_five(const struct n71_failed_object_owner *s)
{
 unsigned i;
 if(s->disk||s->pending_bio||s->client||s->major||s->rejected||
    s->client_completed!=5||!s->prepared||!s->registered||!s->removed||s->passed||s->pairs_equal||
    s->flow.active||!s->flow.closed||!s->flow.failed||s->flow.pending||
    s->flow.admitted!=5||s->flow.delivered!=5||
    (s->client_rc&&s->client_rc!=-ETIMEDOUT))return false;
 for(i=0;i<N71_READ_SERIES_COUNT;i++)if(s->bio[i])return false;
 return true;
}
static void diagnose(const unsigned char *m,const unsigned char *b)
{
 const unsigned char *e=n71_obj_entry(m,1),*footer;
 struct n71_obj_result result;unsigned flags=n71_obj_le16(b+32),level=n71_obj_le16(b+34),n=n71_layout_le32(b+36);
 unsigned root=flags&1U,table=56U+n71_obj_le16(b+40),len=n71_obj_le16(b+42),end=4096U-(root?40U:0U);
 unsigned keybase=table+len,free_at=keybase+n71_obj_le16(b+44),free_end=free_at+n71_obj_le16(b+46);
 unsigned i,valid=0,ordered=1,disjoint=1,shape;unsigned long long previous_xid=0,previous_addr=0;
 int rc=n71_obj_validate(m,1,b,4096,&result);
 pr_info("n71-object-cpu: ROOT_HEADER validator_rc=%d checksum_ok=%u oid_match=%u type_match=%u subtype_match=%u xid_range_ok=%u\n",
  rc,n71_apfs_fletcher64(b,4096U)==n71_layout_le64(b),
  n71_layout_le64(b+8)==n71_layout_le64(e+24),n71_layout_le32(b+24)==n71_layout_le32(e),
  n71_layout_le32(b+28)==n71_layout_le32(e+4),
  !!n71_layout_le64(b+16)&&n71_layout_le64(b+16)<=n71_layout_le64(m+32));
 pr_info("n71-object-cpu: ROOT_LOCAL flags_supported=%u root_matches_type=%u leaf_level_ok=%u level_supported=%u subtype_supported=%u table_range_ok=%u table_capacity_ok=%u free_range_ok=%u\n",
  !(flags&~7U),!!root==((n71_layout_le32(b+24)&65535U)==2U),!!(flags&2U)==(level==0),level<=32U,
  n71_layout_le32(b+28)==9U,table<=end&&len<=end-table,n<=len/((flags&4U)?4U:8U),
  keybase<=end&&free_at>=keybase&&free_at<=end&&free_end>=free_at&&free_end<=end);
 if(root) {
  footer=b+4056U;
  pr_info("n71-object-cpu: ROOT_FOOTER node_size_ok=%u key_size_ok=%u value_size_ok=%u longest_key_bound=%u longest_value_bound=%u key_count_ok=%u node_count_ok=%u\n",
   n71_layout_le32(footer+4)==4096U,n71_layout_le32(footer+8)==16U,n71_layout_le32(footer+12)==8U,
   n71_layout_le32(footer+16)<=4096U,n71_layout_le32(footer+20)<=4096U,
   n71_layout_le64(footer+24)>=n,!!n71_layout_le64(footer+32));
  pr_info("n71-object-cpu: ROOT_SHAPE_COUNTS node_flags=%u level=%u keys=%u table_offset_bytes=%u table_bytes=%u shared_free_offset_bytes=%u shared_free_bytes=%u fixed_key_bytes=%u fixed_value_bytes=%u\n",
   flags,level,n,n71_obj_le16(b+40),len,n71_obj_le16(b+44),n71_obj_le16(b+46),
   n71_layout_le32(footer+8),n71_layout_le32(footer+12));
 }
 if(root&&n<=1024U&&table<=end&&len<=end-table&&n<=len/((flags&4U)?4U:8U)) {
  unsigned ghosts=0,bad_keys=0,record_bytes=(flags&4U)?4U:8U;
  for(i=0;i<n;i++) {
   const unsigned char *p=b+table+record_bytes*i;
   if(n71_obj_le16(p)==65535U)bad_keys++;
   if(n71_obj_le16(p+((flags&4U)?2U:4U))==65535U)ghosts++;
  }
  pr_info("n71-object-cpu: ROOT_GHOST_SHAPE root_allows_ghosts=%u ghost_records=%u invalid_key_offsets=%u first_key_offset_bytes=%u first_value_offset_bytes=%u\n",
   !!(n71_layout_le32(b+4056U)&4U),ghosts,bad_keys,n?n71_obj_le16(b+table):0U,
   n?n71_obj_le16(b+table+((flags&4U)?2U:4U)):0U);
 }
 shape=n<=1024U&&table<=end&&len<=end-table;
 if(shape)for(i=0;i<n;i++) {
  struct n71_obj_record a;unsigned j;unsigned long long xid,address;
  if(!n71_obj_btree_record(b,4096U,i,&a))break;
  valid++;xid=n71_layout_le64(b+a.key);address=n71_layout_le64(b+a.key+8);
  if(i&&(xid<previous_xid||(xid==previous_xid&&address<=previous_addr)))ordered=0;
  previous_xid=xid;previous_addr=address;
  for(j=0;j<i;j++) {
   struct n71_obj_record q;if(!n71_obj_btree_record(b,4096U,j,&q)){disjoint=0;break;}
   if((a.key<q.key+q.key_bytes&&q.key<a.key+a.key_bytes)||
      (a.value<q.value+q.value_bytes&&q.value<a.value+a.value_bytes))disjoint=0;
  }
 }
 pr_info("n71-object-cpu: ROOT_RECORD_FLAGS examined=%u all_records_bounded=%u ordered=%u disjoint=%u raw_keys_values_or_identifiers_exported=NO\n",valid,valid==n,ordered,disjoint);
}
static unsigned char metadata[N71_OBJ_META_MAX_BYTES];
static int __init diagnose_init(void)
{
 struct module *owner=(struct module *)owner_module_addr,*meta=NULL;
 struct n71_failed_object_owner *state=NULL;unsigned char *copies=NULL;
 unsigned i,j,bytes=0;bool held=false;int rc=-EPERM;
 BUILD_BUG_ON(PAGE_SIZE!=16384U||N71_READ_SERIES_COUNT!=11U);
 BUILD_BUG_ON(sizeof(struct n71_failed_object_owner)!=288U);
 BUILD_BUG_ON(offsetof(struct n71_failed_object_owner,target)!=104U);
 if(!armed){pr_info("n71-object-cpu: INERT hardware_commands=0\n");return 0;}
 if(!owner_hash_attested||!module_ram(owner_module_addr,sizeof(*owner)))goto out;
 meta=kzalloc(sizeof(*meta),GFP_KERNEL);state=kvzalloc(2*sizeof(*state),GFP_KERNEL);
 copies=kvzalloc(10U*PAGE_SIZE,GFP_KERNEL);
 if(!meta||!state||!copies){rc=-ENOMEM;goto out;}
 if(copy_from_kernel_nofault(meta,owner,sizeof(*meta))||strncmp(meta->name,OWNER_NAME,MODULE_NAME_LEN)||
    meta->state!=MODULE_STATE_LIVE||
    !n71_cpu_range_inside(owner_module_addr,sizeof(*owner),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !n71_cpu_range_inside(owner_state_addr,sizeof(*state),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !module_ram(owner_state_addr,sizeof(*state)))goto out;
 if(!try_module_get(owner))goto out;
 held=true;
 if(copy_from_kernel_nofault(state,(void *)owner_state_addr,sizeof(*state))||!closed_failed_five(state))goto out;
 for(i=0;i<N71_READ_SERIES_COUNT;i++) {
  unsigned long a=(unsigned long)state->target[i];struct page *page;
  if(!a||(a&~PAGE_MASK)||!virt_addr_valid((void *)a)||!virt_addr_valid((void *)(a+PAGE_SIZE-1)))goto out;
  page=virt_to_page((void *)a);
  if(!pfn_valid(page_to_pfn(page))||PageReserved(page)||PageSlab(page)||PageTail(page)||page_count(page)<1)goto out;
  for(j=0;j<i;j++)if(state->target[i]==state->target[j])goto out;
 }
 for(j=0;j<2;j++) {
  for(i=0;i<5;i++)if(copy_from_kernel_nofault(copies+(j*5U+i)*PAGE_SIZE,state->target[i],PAGE_SIZE))goto out;
  if(!j)msleep(50);
 }
 if(copy_from_kernel_nofault(state+1,(void *)owner_state_addr,sizeof(*state))||
    memcmp(state,state+1,sizeof(*state))||!closed_failed_five(state+1))goto out;
 for(i=0;i<5;i++)if(memcmp(copies+i*PAGE_SIZE,copies+(5U+i)*PAGE_SIZE,PAGE_SIZE)||
    memchr_inv(copies+i*PAGE_SIZE+4096U,0,PAGE_SIZE-4096U))goto out;
 rc=n71_obj_plan_from_pair(copies,copies+PAGE_SIZE,copies+2U*PAGE_SIZE,N71_OBJECT_PARTITION_BLOCKS,
                           n71_object_relative[1],metadata,sizeof(metadata),&bytes);
 if(rc||!n71_obj_metadata_valid(metadata,bytes,N71_OBJECT_PARTITION_BLOCKS))goto out;
 pr_info("n71-object-cpu: CPU_COPY_PASS completed_targets=5 samples=2 interval_ms=50 guards_intact=1 owner_state_unchanged=1 additional_NAND_commands=0\n");
 diagnose(metadata,copies+4U*PAGE_SIZE);
 rc=0;
 out:
 if(copies){memzero_explicit(copies,10U*PAGE_SIZE);kvfree(copies);}
 memzero_explicit(metadata,sizeof(metadata));kvfree(state);kfree(meta);
 pr_info("n71-object-cpu: RESULT rc=%d owner_reference_acquired=%u owner_reference_retained=YES CPU_only=YES no_owner_call_or_MMIO=YES DMA_release=NO\n",rc,held);
 return rc;
}
static void __exit diagnose_exit(void) { }
module_init(diagnose_init);module_exit(diagnose_exit);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("N71 closed failed-plan CPU-only structural diagnostics, no NAND operation or data export");
