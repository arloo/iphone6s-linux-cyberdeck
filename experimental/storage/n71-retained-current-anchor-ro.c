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
#include <linux/kobject.h>
#include <linux/sysfs.h>
static unsigned char anchor_metadata[128];
static atomic_t anchor_read=ATOMIC_INIT(0);
static struct kobject *anchor_kobj;
static ssize_t anchor_refs_read(struct file *file,struct kobject *kobj,
 const struct bin_attribute *attr,char *buffer,loff_t offset,size_t count)
{
 (void)file;(void)kobj;(void)attr;
 if(offset||count!=128U)return -EINVAL;
 if(atomic_cmpxchg(&anchor_read,0,1))return -EPERM;
 memcpy(buffer,anchor_metadata,128U);return 128;
}
static struct bin_attribute anchor_attr={.attr={.name="private_anchor",.mode=0400},.size=128,.read=anchor_refs_read};
static int export_anchor(const unsigned char *anchor)
{
 struct n71_apfs_superblock_result a;unsigned i,di,dl,ai,al;
 unsigned long long rel;int rc;
 if(n71_apfs_superblock_parse(anchor,4096U,N71_OBJECT_PARTITION_BLOCKS,&a)||
    memcmp(anchor+72,n71_expected_object_plan+8,16)||!n71_layout_le64(anchor+16))return -EINVAL;
 di=n71_layout_le32(anchor+136);dl=n71_layout_le32(anchor+140);
 ai=n71_layout_le32(anchor+144);al=n71_layout_le32(anchor+148);
 if(dl!=2U||di>=a.desc_blocks||di+1U>=a.desc_blocks||
    !n71_apfs_ring_contains(di,dl,a.desc_blocks,di+1U)||
    !n71_apfs_ring_contains(ai,al,a.data_blocks,ai))return -EINVAL;
 rel=a.desc_base+di;
 if(!rel||rel>=N71_OBJECT_PARTITION_BLOCKS-1ULL)return -EINVAL;
 memcpy(anchor_metadata,"N71REF1",8);
 for(i=0;i<16;i++)anchor_metadata[8+i]=anchor[72+i];
 n71_obj_put64(anchor_metadata+24,N71_OBJECT_PARTITION_BLOCKS);
 n71_obj_put64(anchor_metadata+32,n71_layout_le64(anchor+16));
 n71_obj_put64(anchor_metadata+40,rel);n71_obj_put64(anchor_metadata+48,rel+1ULL);
 n71_obj_put64(anchor_metadata+56,a.container_blocks);n71_obj_put64(anchor_metadata+64,a.desc_base);
 n71_obj_put64(anchor_metadata+72,a.data_base);n71_obj_put32(anchor_metadata+80,a.desc_blocks);
 n71_obj_put32(anchor_metadata+84,a.data_blocks);n71_obj_put32(anchor_metadata+88,di);
 n71_obj_put32(anchor_metadata+92,dl);n71_obj_put32(anchor_metadata+96,ai);n71_obj_put32(anchor_metadata+100,al);
 anchor_kobj=kobject_create_and_add("n71_checkpoint_refresh",kernel_kobj);
 if(!anchor_kobj)return -ENOMEM;
 rc=sysfs_create_bin_file(anchor_kobj,&anchor_attr);
 if(rc){kobject_put(anchor_kobj);anchor_kobj=NULL;return rc;}
 pr_info("n71-anchor-cpu: ANCHOR_METADATA_READY bytes=128 adjacent_complete_pair_shape=1 private_mode=0400 read_budget=1 hardware_commands=0 raw_payload_export=NO\n");
 return 0;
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
 if(!armed){pr_info("n71-anchor-cpu: INERT hardware_commands=0\n");return 0;}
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
 pr_info("n71-anchor-cpu: CPU_COPY_PASS completed_targets=3 samples=2 interval_ms=50 guards_intact=1 owner_state_unchanged=1 additional_NAND_commands=0\n");
 rc=export_anchor(copies);
 out:
 if(copies){memzero_explicit(copies,6U*PAGE_SIZE);kvfree(copies);}
 memzero_explicit(metadata,sizeof(metadata));kvfree(state);kfree(meta);
 pr_info("n71-anchor-cpu: RESULT rc=%d owner_reference_acquired=%u owner_reference_retained=YES CPU_only=YES no_owner_call_or_MMIO=YES DMA_release=NO\n",rc,held);
 return rc;
}
static void __exit diagnose_exit(void) { if(anchor_kobj){sysfs_remove_bin_file(anchor_kobj,&anchor_attr);kobject_put(anchor_kobj);}memzero_explicit(anchor_metadata,sizeof(anchor_metadata)); }
module_init(diagnose_init);module_exit(diagnose_exit);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("N71 closed three-read binding-refusal CPU-only diagnostics, no NAND operation or data export");
