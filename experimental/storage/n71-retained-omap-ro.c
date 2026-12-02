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
static bool closed_complete_nine(const struct n71_failed_object_owner *s)
{
 unsigned i;
 if(s->disk||s->pending_bio||s->client||s->major||s->rejected||
    s->client_completed!=9||!s->prepared||!s->registered||!s->removed||!s->passed||s->pairs_equal||
    s->flow.active||!s->flow.closed||s->flow.failed||s->flow.pending||
    s->flow.admitted!=9||s->flow.delivered!=9||
    s->client_rc)return false;
 for(i=0;i<N71_READ_SERIES_COUNT;i++)if(s->bio[i])return false;
 return true;
}
static unsigned char checked_plan[N71_OBJ_META_MAX_BYTES];
static int diagnose(const unsigned char *copies)
{
 const unsigned char *m=checked_plan,*b=copies+8U*PAGE_SIZE,*objects[N71_OBJ_READ_MAX_MAPS];
 struct n71_obj_omap_refs refs;struct n71_obj_result v;
 unsigned bytes=0,i,j,n,local=0,ghosts=0;int rc,graph;
 rc=n71_obj_plan_from_pair(copies,copies+PAGE_SIZE,copies+2U*PAGE_SIZE,
  N71_OBJECT_PARTITION_BLOCKS,n71_object_relative[1],checked_plan,sizeof(checked_plan),&bytes);
 if(rc||bytes!=sizeof(n71_expected_object_plan)||memcmp(m,n71_expected_object_plan,bytes)||
    !n71_obj_metadata_valid(m,bytes,N71_OBJECT_PARTITION_BLOCKS))return -EINVAL;
 n=n71_obj_count(m);if(n!=5U)return -EINVAL;
 for(i=0;i<n;i++) {
  unsigned type=n71_layout_le32(n71_obj_entry(m,i))&65535U;
  objects[i]=copies+(3U+i)*PAGE_SIZE;
  if(!n71_obj_validate(m,i,objects[i],4096U,&v))local++;
  if(type==2U||type==3U)for(j=0;j<n71_layout_le32(objects[i]+36);j++) {
   struct n71_obj_record record;if(!n71_obj_btree_record(objects[i],4096U,j,&record))return -EINVAL;
   ghosts+=record.ghost;
  }
 }
 graph=n71_obj_graph_valid(m,objects);rc=n71_obj_omap_validate(m,b,4096U,&refs);
 pr_info("n71-omap-cpu: EPHEMERAL_GRAPH binding_equal=1 mapped_objects=%u local_valid=%u complete_reference_graph_valid=%u free_queue_ghost_records=%u\n",n,local,graph,ghosts);
 pr_info("n71-omap-cpu: OMAP_HEADER validator_rc=%d checksum_ok=%u physical_type_ok=%u subtype_ok=%u physical_identity_ok=%u xid_nonzero=%u xid_not_future=%u xid_matches_checkpoint=%u\n",
  rc,n71_apfs_fletcher64(b,4096U)==n71_layout_le64(b),n71_layout_le32(b+24)==0x4000000bU,
  !n71_layout_le32(b+28),n71_layout_le64(b+8)==n71_layout_le64(m+56),!!n71_layout_le64(b+16),
  n71_layout_le64(b+16)<=n71_layout_le64(m+32),n71_layout_le64(b+16)==n71_layout_le64(m+32));
 pr_info("n71-omap-cpu: OMAP_FIELDS flags_supported=%u tree_type_supported=%u tree_bounded=%u snapshot_present=%u snapshot_type_supported=%u snapshot_bounded=%u pending_revert_zero=%u pending_revert_max_zero=%u most_recent_snapshot_not_future=%u\n",
  !(n71_layout_le32(b+32)&~1U),n71_layout_le32(b+40)==0x40000002U,
  n71_apfs_extent_valid(n71_layout_le64(b+48),1U,n71_layout_le64(m+80)),!!n71_layout_le64(b+56),
  n71_layout_le32(b+44)==0x40000002U,n71_apfs_extent_valid(n71_layout_le64(b+56),1U,n71_layout_le64(m+80)),
  !n71_layout_le64(b+72),!n71_layout_le64(b+80),n71_layout_le64(b+64)<=n71_layout_le64(b+16));
 memzero_explicit(checked_plan,sizeof(checked_plan));return 0;
}
static unsigned char metadata[N71_OBJ_META_MAX_BYTES];
static int __init diagnose_init(void)
{
 struct module *owner=(struct module *)owner_module_addr,*meta=NULL;
 struct n71_failed_object_owner *state=NULL;unsigned char *copies=NULL;
 unsigned i,j;bool held=false;int rc=-EPERM;
 BUILD_BUG_ON(PAGE_SIZE!=16384U||N71_READ_SERIES_COUNT!=9U);
 BUILD_BUG_ON(sizeof(struct n71_failed_object_owner)!=256U);
 BUILD_BUG_ON(offsetof(struct n71_failed_object_owner,target)!=88U);
 if(!armed){pr_info("n71-omap-cpu: INERT hardware_commands=0\n");return 0;}
 if(!owner_hash_attested||!module_ram(owner_module_addr,sizeof(*owner)))goto out;
 meta=kzalloc(sizeof(*meta),GFP_KERNEL);state=kvzalloc(2*sizeof(*state),GFP_KERNEL);
 copies=kvzalloc(18U*PAGE_SIZE,GFP_KERNEL);
 if(!meta||!state||!copies){rc=-ENOMEM;goto out;}
 if(copy_from_kernel_nofault(meta,owner,sizeof(*meta))||strncmp(meta->name,OWNER_NAME,MODULE_NAME_LEN)||
    meta->state!=MODULE_STATE_LIVE||
    !n71_cpu_range_inside(owner_module_addr,sizeof(*owner),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !n71_cpu_range_inside(owner_state_addr,sizeof(*state),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !module_ram(owner_state_addr,sizeof(*state)))goto out;
 if(!try_module_get(owner))goto out;
 held=true;
 if(copy_from_kernel_nofault(state,(void *)owner_state_addr,sizeof(*state))||!closed_complete_nine(state))goto out;
 for(i=0;i<N71_READ_SERIES_COUNT;i++) {
  unsigned long a=(unsigned long)state->target[i];struct page *page;
  if(!a||(a&~PAGE_MASK)||!virt_addr_valid((void *)a)||!virt_addr_valid((void *)(a+PAGE_SIZE-1)))goto out;
  page=virt_to_page((void *)a);
  if(!pfn_valid(page_to_pfn(page))||PageReserved(page)||PageSlab(page)||PageTail(page)||page_count(page)<1)goto out;
  for(j=0;j<i;j++)if(state->target[i]==state->target[j])goto out;
 }
 for(j=0;j<2;j++) {
  for(i=0;i<9;i++)if(copy_from_kernel_nofault(copies+(j*9U+i)*PAGE_SIZE,state->target[i],PAGE_SIZE))goto out;
  if(!j)msleep(50);
 }
 if(copy_from_kernel_nofault(state+1,(void *)owner_state_addr,sizeof(*state))||
    memcmp(state,state+1,sizeof(*state))||!closed_complete_nine(state+1))goto out;
 for(i=0;i<9;i++)if(memcmp(copies+i*PAGE_SIZE,copies+(9U+i)*PAGE_SIZE,PAGE_SIZE)||
    memchr_inv(copies+i*PAGE_SIZE+4096U,0,PAGE_SIZE-4096U))goto out;
 pr_info("n71-omap-cpu: CPU_COPY_PASS completed_targets=9 samples=2 interval_ms=50 guards_intact=1 owner_state_unchanged=1 additional_NAND_commands=0\n");
 rc=diagnose(copies);
 out:
 if(copies){memzero_explicit(copies,18U*PAGE_SIZE);kvfree(copies);}
 memzero_explicit(metadata,sizeof(metadata));kvfree(state);kfree(meta);
 pr_info("n71-omap-cpu: RESULT rc=%d owner_reference_acquired=%u owner_reference_retained=YES CPU_only=YES no_owner_call_or_MMIO=YES DMA_release=NO\n",rc,held);
 return rc;
}
static void __exit diagnose_exit(void) { }
module_init(diagnose_init);module_exit(diagnose_exit);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("N71 closed three-read binding-refusal CPU-only diagnostics, no NAND operation or data export");
