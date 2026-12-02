// SPDX-License-Identifier: GPL-2.0-only
/* CPU-only metadata extraction from the accepted closed descriptor-scan owner.
 * No owner call, MMIO, hardware command, target write or backing release.
 * Exact source/ELF/boot/symbol attestation is mandatory; every acquired original
 * owner reference is intentionally retained, including all error paths. */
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
#include <linux/kobject.h>
#include <linux/sysfs.h>
#define N71_DESCRIPTOR_SCAN_PLAN 1
#include "../port0/n71_s3e_ro_block_core.h"
#include "n71-apfs-object-plan-core.h"
#define OWNER_NAME "n71_s3e_descriptor_scan_once"
struct n71_retained_scan_owner {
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
static unsigned long long partition_blocks,expected_xid,expected_spaceman_block;
static unsigned long long expected_reaper_block,expected_omap_block;
static unsigned descriptor_index,selected_slot;
module_param(armed,bool,0400);module_param(owner_hash_attested,bool,0400);
module_param(owner_module_addr,ulong,0400);module_param(owner_state_addr,ulong,0400);
module_param(partition_blocks,ullong,0400);module_param(expected_xid,ullong,0400);
module_param(expected_spaceman_block,ullong,0400);module_param(expected_reaper_block,ullong,0400);
module_param(expected_omap_block,ullong,0400);
module_param(descriptor_index,uint,0400);module_param(selected_slot,uint,0400);
static unsigned char metadata[N71_OBJ_META_MAX_BYTES];
static unsigned metadata_bytes;
static atomic_t metadata_read=ATOMIC_INIT(0);
static struct kobject *refs_kobj;
static ssize_t refs_read(struct file *file,struct kobject *kobj,
 const struct bin_attribute *attr,char *buffer,loff_t offset,size_t count)
{
 (void)file;(void)kobj;(void)attr;
 if(offset||count!=metadata_bytes||!metadata_bytes)return -EINVAL;
 if(atomic_cmpxchg(&metadata_read,0,1))return -EPERM;
 memcpy(buffer,metadata,metadata_bytes);return metadata_bytes;
}
static struct bin_attribute refs_attr={.attr={.name="private_plan",.mode=0400},.read=refs_read};
static bool module_ram(unsigned long address,size_t bytes)
{
 unsigned long at,end;
 if(!address||!bytes||address>ULONG_MAX-(bytes-1)||
    !is_vmalloc_or_module_addr((void *)address)||
    !is_vmalloc_or_module_addr((void *)(address+bytes-1)))return false;
 end=(address+bytes-1)&PAGE_MASK;
 for(at=address&PAGE_MASK;;at+=PAGE_SIZE) {
  struct page *p=vmalloc_to_page((void *)at);
  if(!p||!pfn_valid(page_to_pfn(p))||PageReserved(p)||PageSlab(p))return false;
  if(at==end)break;
 }
 return true;
}
static bool closed(const struct n71_retained_scan_owner *s)
{
 unsigned i;
 if(s->disk||s->pending_bio||s->client||s->major||s->client_rc||s->rejected||
    s->client_completed!=N71_READ_SERIES_COUNT||!s->prepared||!s->registered||
    !s->removed||s->pairs_equal||!s->passed||!n71_ro_block_flow_complete(&s->flow))return false;
 for(i=0;i<N71_READ_SERIES_COUNT;i++)if(s->bio[i])return false;
 return true;
}
static int __init refs_init(void)
{
 struct module *owner=(struct module *)owner_module_addr,*meta=NULL;
 struct n71_retained_scan_owner *state=NULL;
 struct n71_apfs_checkpoint_pair_result pair;
 struct n71_apfs_checkpoint_pair_refs refs;
 unsigned char *copies=NULL;unsigned steps[3],offsets[3],i,j;
 unsigned long long relative;int rc=-EPERM;bool held=false;unsigned stage=0;
 BUILD_BUG_ON(PAGE_SIZE!=16384);
 BUILD_BUG_ON(sizeof(struct n71_retained_scan_owner)!=16U*N71_READ_SERIES_COUNT+112U);
 BUILD_BUG_ON(offsetof(struct n71_retained_scan_owner,target)!=8U*(N71_READ_SERIES_COUNT+2U));
 if(!armed){pr_info("n71-retained-objects: INERT hardware_commands=0\n");return 0;}
 if(!owner_hash_attested||partition_blocks<2ULL||partition_blocks>15625000ULL||
    !expected_xid||!expected_spaceman_block||!expected_reaper_block||!expected_omap_block||
    descriptor_index>=N71_SCAN_DESCRIPTOR_BLOCKS||selected_slot!=descriptor_index+1U||
    selected_slot>=N71_SCAN_DESCRIPTOR_BLOCKS||!module_ram(owner_module_addr,sizeof(*owner)))goto out;
 meta=kzalloc(sizeof(*meta),GFP_KERNEL);state=kvzalloc(2*sizeof(*state),GFP_KERNEL);
 copies=kvzalloc(6U*N71_READ_CPU_BYTES,GFP_KERNEL);
 if(!meta||!state||!copies){rc=-ENOMEM;goto out;}
 if(copy_from_kernel_nofault(meta,owner,sizeof(*meta))||
    strncmp(meta->name,OWNER_NAME,MODULE_NAME_LEN)||meta->state!=MODULE_STATE_LIVE||
    !n71_cpu_range_inside(owner_module_addr,sizeof(*owner),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !n71_cpu_range_inside(owner_state_addr,sizeof(*state),(unsigned long)meta->mem[MOD_DATA].base,meta->mem[MOD_DATA].size)||
    !module_ram(owner_state_addr,sizeof(*state)))goto out;
 if(!try_module_get(owner))goto out;
 held=true;stage=1;
 if(copy_from_kernel_nofault(state,(void *)owner_state_addr,sizeof(*state))||!closed(state))goto out;
 stage=2;
 for(i=0;i<N71_READ_SERIES_COUNT;i++) {
  unsigned long a=(unsigned long)state->target[i];struct page *page;
  if(!a||(a&~PAGE_MASK)||!virt_addr_valid((void *)a)||
     !virt_addr_valid((void *)(a+N71_READ_CPU_BYTES-1U)))goto out;
  page=virt_to_page((void *)a);
  if(PageReserved(page)||PageSlab(page)||PageTail(page)||page_count(page)<1)goto out;
  /* The pinned owner uses __get_free_pages(GFP_KERNEL,1), without
   * __GFP_COMP. Such retained order-1 allocations are contiguous RAM but
   * are not compound pages; compound_order() would incorrectly reject them.
   * Exact owner provenance supplies allocation size; verify every CPU page. */
  for(j=0;j<N71_READ_CPU_BYTES/PAGE_SIZE;j++) {
   struct page *part=virt_to_page((void *)(a+j*PAGE_SIZE));
   if(!pfn_valid(page_to_pfn(part))||PageReserved(part)||PageSlab(part)||
      PageTail(part)||page_to_pfn(part)!=page_to_pfn(page)+j)goto out;
  }
  for(j=0;j<i;j++)if(state->target[i]==state->target[j])goto out;
 }
 stage=3;steps[0]=0;offsets[0]=0;
 steps[1]=1U+descriptor_index/4U;offsets[1]=4096U*(descriptor_index%4U);
 steps[2]=1U+selected_slot/4U;offsets[2]=4096U*(selected_slot%4U);
 for(i=0;i<3;i++)if(steps[i]>=N71_READ_SERIES_COUNT||offsets[i]+4096U>n71_read_payload_bytes(steps[i]))goto out;
 for(j=0;j<2;j++) {
  for(i=0;i<3;i++)if(copy_from_kernel_nofault(copies+(j*3U+i)*N71_READ_CPU_BYTES,
                                         state->target[steps[i]],N71_READ_CPU_BYTES))goto out;
  if(!j)msleep(50);
 }
 if(copy_from_kernel_nofault(state+1,(void *)owner_state_addr,sizeof(*state))||
    memcmp(state,state+1,sizeof(*state))||!closed(state+1))goto out;
 for(i=0;i<3;i++)if(memcmp(copies+i*N71_READ_CPU_BYTES,copies+(i+3U)*N71_READ_CPU_BYTES,N71_READ_CPU_BYTES)||
   memchr_inv(copies+i*N71_READ_CPU_BYTES+n71_read_payload_bytes(steps[i]),0,N71_READ_CPU_BYTES-n71_read_payload_bytes(steps[i])))goto out;
 stage=4;relative=N71_SCAN_DESCRIPTOR_REL+(unsigned long long)descriptor_index;
 if(n71_apfs_checkpoint_pair_parse(copies+N71_READ_CPU_BYTES+offsets[1],copies+2U*N71_READ_CPU_BYTES+offsets[2],4096U,
     partition_blocks,relative,&pair,&refs)||
    refs.spaceman_block!=expected_spaceman_block||refs.reaper_block!=expected_reaper_block||
    refs.omap_block!=expected_omap_block||
    n71_layout_le64(copies+2U*N71_READ_CPU_BYTES+offsets[2]+16U)!=expected_xid)goto out;
 stage=5;rc=n71_obj_plan_from_pair(copies,copies+N71_READ_CPU_BYTES+offsets[1],
    copies+2U*N71_READ_CPU_BYTES+offsets[2],partition_blocks,relative,metadata,sizeof(metadata),&metadata_bytes);
 if(rc)goto out;
 stage=6;refs_attr.size=metadata_bytes;refs_kobj=kobject_create_and_add("n71_apfs_next_refs",kernel_kobj);
 if(!refs_kobj){rc=-ENOMEM;goto out;}
 rc=sysfs_create_bin_file(refs_kobj,&refs_attr);
 if(rc){kobject_put(refs_kobj);refs_kobj=NULL;goto out;}
 pr_info("n71-retained-objects: METADATA_READY mappings=%u bytes=%u CPU_samples=2 interval_ms=50 guards_intact=1 owner_state_unchanged=1 root_mode=0400 read_budget=1 hardware_commands=0 owner_buffer_writes=0 raw_payload_export=NO\n",pair.mapping_count,metadata_bytes);
 out:
 if(copies){memzero_explicit(copies,6U*N71_READ_CPU_BYTES);kvfree(copies);}
 kvfree(state);kfree(meta);
 if(rc){memzero_explicit(metadata,sizeof(metadata));metadata_bytes=0;}
 pr_info("n71-retained-objects: RESULT rc=%d owner_reference_acquired=%u stage=%u owner_reference_retained=YES CPU_only=YES no_owner_call_or_MMIO=YES DMA_release=NO\n",rc,held,stage);
 return rc;
}
static void __exit refs_exit(void)
{
 if(refs_kobj){sysfs_remove_bin_file(refs_kobj,&refs_attr);kobject_put(refs_kobj);}
 memzero_explicit(metadata,sizeof(metadata));
 /* Do not drop the intentionally retained original-owner reference. */
}
module_init(refs_init);module_exit(refs_exit);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("N71 closed scan-owner CPU-only parsed object references; no NAND command or raw sector export");
