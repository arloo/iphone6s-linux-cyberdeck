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
static bool closed_failed_three(const struct n71_failed_object_owner *s)
{
 unsigned i;
 if(s->disk||s->pending_bio||s->client||s->major||s->rejected||
    s->client_completed!=3||!s->prepared||!s->registered||!s->removed||s->passed||s->pairs_equal||
    s->flow.active||!s->flow.closed||!s->flow.failed||s->flow.pending||
    s->flow.admitted!=3||s->flow.delivered!=3||
    (s->client_rc&&s->client_rc!=-ETIMEDOUT))return false;
 for(i=0;i<N71_READ_SERIES_COUNT;i++)if(s->bio[i])return false;
 return true;
}
static unsigned char binding_actual[N71_OBJ_META_MAX_BYTES];
static void diagnose(const unsigned char *anchor,const unsigned char *map,const unsigned char *nx)
{
 struct n71_apfs_superblock_result a,nx_result;
 struct n71_apfs_checkpoint_pair_result pair;
 struct n71_apfs_checkpoint_pair_refs refs;
 unsigned char *actual=binding_actual;unsigned bytes=0,i,changed_coordinates=0;
 int ar=n71_apfs_superblock_parse(anchor,4096U,N71_OBJECT_PARTITION_BLOCKS,&a);
 int nr=n71_apfs_superblock_parse(nx,4096U,N71_OBJECT_PARTITION_BLOCKS,&nx_result);
 int pr=n71_apfs_checkpoint_pair_parse(map,nx,4096U,N71_OBJECT_PARTITION_BLOCKS,n71_object_relative[1],&pair,&refs);
 int rc=n71_obj_plan_from_pair(anchor,map,nx,N71_OBJECT_PARTITION_BLOCKS,n71_object_relative[1],actual,sizeof(binding_actual),&bytes);
 pr_info("n71-binding-cpu: BLOCK_VALIDITY anchor_parse_rc=%d nx_parse_rc=%d pair_parse_rc=%d reencode_rc=%d anchor_checksum_ok=%u map_checksum_ok=%u nx_checksum_ok=%u\n",
  ar,nr,pr,rc,n71_apfs_fletcher64(anchor,4096U)==n71_layout_le64(anchor),n71_apfs_fletcher64(map,4096U)==n71_layout_le64(map),n71_apfs_fletcher64(nx,4096U)==n71_layout_le64(nx));
 pr_info("n71-binding-cpu: TRANSACTION_FLAGS anchor_matches_saved=%u map_matches_saved=%u nx_matches_saved=%u map_matches_nx=%u anchor_matches_nx=%u UUID_anchor_matches_nx=%u\n",
  n71_layout_le64(anchor+16)==n71_layout_le64(n71_expected_object_plan+32),
  n71_layout_le64(map+16)==n71_layout_le64(n71_expected_object_plan+32),
  n71_layout_le64(nx+16)==n71_layout_le64(n71_expected_object_plan+32),
  n71_layout_le64(map+16)==n71_layout_le64(nx+16),n71_layout_le64(anchor+16)==n71_layout_le64(nx+16),!memcmp(anchor+72,nx+72,16));
 if(!rc&&n71_obj_metadata_valid(actual,bytes,N71_OBJECT_PARTITION_BLOCKS)) {
  unsigned same_size=bytes==sizeof(n71_expected_object_plan);
  unsigned n=n71_obj_count(actual),expected=n71_obj_count(n71_expected_object_plan);
  if(n==expected)for(i=0;i<n;i++)if(n71_layout_le64(n71_obj_entry(actual,i)+32)!=n71_layout_le64(n71_obj_entry(n71_expected_object_plan,i)+32))changed_coordinates++;
  pr_info("n71-binding-cpu: PLAN_COMPARISON metadata_valid=1 size_matches=%u entire_plan_matches=%u selected_transaction_matches=%u physical_omap_matches=%u data_geometry_matches=%u mapping_count_matches=%u mapping_entries_match=%u changed_mapping_coordinates=%u raw_identifiers_or_payload_exported=NO\n",
   same_size,same_size&&!memcmp(actual,n71_expected_object_plan,bytes),
   !memcmp(actual+32,n71_expected_object_plan+32,8),!memcmp(actual+56,n71_expected_object_plan+56,8),
   !memcmp(actual+80,n71_expected_object_plan+80,32),n==expected,
   same_size&&!memcmp(actual+128,n71_expected_object_plan+128,bytes-128),changed_coordinates);
 }
 memzero_explicit(actual,sizeof(binding_actual));
}
static unsigned char metadata[N71_OBJ_META_MAX_BYTES];
static int __init diagnose_init(void)
{
 struct module *owner=(struct module *)owner_module_addr,*meta=NULL;
 struct n71_failed_object_owner *state=NULL;unsigned char *copies=NULL;
 unsigned i,j;bool held=false;int rc=-EPERM;
 BUILD_BUG_ON(PAGE_SIZE!=16384U||N71_READ_SERIES_COUNT!=11U);
 BUILD_BUG_ON(sizeof(struct n71_failed_object_owner)!=288U);
 BUILD_BUG_ON(offsetof(struct n71_failed_object_owner,target)!=104U);
 if(!armed){pr_info("n71-binding-cpu: INERT hardware_commands=0\n");return 0;}
 if(!owner_hash_attested||!module_ram(owner_module_addr,sizeof(*owner)))goto out;
 meta=kzalloc(sizeof(*meta),GFP_KERNEL);state=kvzalloc(2*sizeof(*state),GFP_KERNEL);
 copies=kvzalloc(6U*PAGE_SIZE,GFP_KERNEL);
 if(!meta||!state||!copies){rc=-ENOMEM;goto out;}
 if(copy_from_kernel_nofault(meta,owner,sizeof(*meta))||strncmp(meta->name,OWNER_NAME,MODULE_NAME_LEN)||
    meta->state!=MODULE_STATE_LIVE||
    !n71_cpu_range_inside(owner_module_addr,sizeof(*owner),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !n71_cpu_range_inside(owner_state_addr,sizeof(*state),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !module_ram(owner_state_addr,sizeof(*state)))goto out;
 if(!try_module_get(owner))goto out;
 held=true;
 if(copy_from_kernel_nofault(state,(void *)owner_state_addr,sizeof(*state))||!closed_failed_three(state))goto out;
 for(i=0;i<N71_READ_SERIES_COUNT;i++) {
  unsigned long a=(unsigned long)state->target[i];struct page *page;
  if(!a||(a&~PAGE_MASK)||!virt_addr_valid((void *)a)||!virt_addr_valid((void *)(a+PAGE_SIZE-1)))goto out;
  page=virt_to_page((void *)a);
  if(!pfn_valid(page_to_pfn(page))||PageReserved(page)||PageSlab(page)||PageTail(page)||page_count(page)<1)goto out;
  for(j=0;j<i;j++)if(state->target[i]==state->target[j])goto out;
 }
 for(j=0;j<2;j++) {
  for(i=0;i<3;i++)if(copy_from_kernel_nofault(copies+(j*3U+i)*PAGE_SIZE,state->target[i],PAGE_SIZE))goto out;
  if(!j)msleep(50);
 }
 if(copy_from_kernel_nofault(state+1,(void *)owner_state_addr,sizeof(*state))||
    memcmp(state,state+1,sizeof(*state))||!closed_failed_three(state+1))goto out;
 for(i=0;i<3;i++)if(memcmp(copies+i*PAGE_SIZE,copies+(3U+i)*PAGE_SIZE,PAGE_SIZE)||
    memchr_inv(copies+i*PAGE_SIZE+4096U,0,PAGE_SIZE-4096U))goto out;
 pr_info("n71-binding-cpu: CPU_COPY_PASS completed_targets=3 samples=2 interval_ms=50 guards_intact=1 owner_state_unchanged=1 additional_NAND_commands=0\n");
 diagnose(copies,copies+PAGE_SIZE,copies+2U*PAGE_SIZE);
 rc=0;
 out:
 if(copies){memzero_explicit(copies,6U*PAGE_SIZE);kvfree(copies);}
 memzero_explicit(metadata,sizeof(metadata));kvfree(state);kfree(meta);
 pr_info("n71-binding-cpu: RESULT rc=%d owner_reference_acquired=%u owner_reference_retained=YES CPU_only=YES no_owner_call_or_MMIO=YES DMA_release=NO\n",rc,held);
 return rc;
}
static void __exit diagnose_exit(void) { }
module_init(diagnose_init);module_exit(diagnose_exit);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("N71 closed three-read binding-refusal CPU-only diagnostics, no NAND operation or data export");
