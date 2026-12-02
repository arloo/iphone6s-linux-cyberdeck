/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef N71_S3E_READ_SERIES_CORE_H
#define N71_S3E_READ_SERIES_CORE_H
#include "n71_s3e_lba0_read_once_core.h"
#include "n71_s3e_ro_flatdma_tag1_stage.h"
#ifndef N71_GPT_FULL_PLAN
#define N71_GPT_FULL_PLAN 0
#endif
#if N71_GPT_FULL_PLAN != 0 && N71_GPT_FULL_PLAN != 1
#error Unsupported read qualification plan
#endif
#ifndef N71_CQ_WRAP_PLAN
#define N71_CQ_WRAP_PLAN 0
#endif
#if (N71_CQ_WRAP_PLAN != 0 && N71_CQ_WRAP_PLAN != 1) || (N71_CQ_WRAP_PLAN && N71_GPT_FULL_PLAN)
#error Unsupported or mixed CQ wrap qualification plan
#endif
#ifndef N71_MULTIBLOCK_PLAN
#define N71_MULTIBLOCK_PLAN 0
#endif
#if (N71_MULTIBLOCK_PLAN != 0 && N71_MULTIBLOCK_PLAN != 1) || (N71_MULTIBLOCK_PLAN && (N71_CQ_WRAP_PLAN || N71_GPT_FULL_PLAN))
#error Unsupported or mixed multiblock qualification plan
#endif
#ifndef N71_DESCRIPTOR_SCAN_PLAN
#define N71_DESCRIPTOR_SCAN_PLAN 0
#endif
#if (N71_DESCRIPTOR_SCAN_PLAN != 0 && N71_DESCRIPTOR_SCAN_PLAN != 1) || (N71_DESCRIPTOR_SCAN_PLAN && (N71_MULTIBLOCK_PLAN || N71_CQ_WRAP_PLAN || N71_GPT_FULL_PLAN))
#error Unsupported or mixed descriptor scan plan
#endif
#ifndef N71_APFS_OBJECT_PLAN
#define N71_APFS_OBJECT_PLAN 0
#endif
#if (N71_APFS_OBJECT_PLAN != 0 && N71_APFS_OBJECT_PLAN != 1) || (N71_APFS_OBJECT_PLAN && (N71_DESCRIPTOR_SCAN_PLAN || N71_MULTIBLOCK_PLAN || N71_CQ_WRAP_PLAN || N71_GPT_FULL_PLAN))
#error Unsupported or mixed APFS object plan
#endif
#define N71_LARGE_READ_PLAN (N71_MULTIBLOCK_PLAN || N71_DESCRIPTOR_SCAN_PLAN)
#define N71_QUEUE_WRAP_PLAN (N71_CQ_WRAP_PLAN || N71_DESCRIPTOR_SCAN_PLAN)
#if N71_APFS_OBJECT_PLAN
#include "../storage/n71-apfs-object-io-plan-core.h"
#define N71_READ_SERIES_COUNT N71_OBJECT_COUNT
#elif N71_DESCRIPTOR_SCAN_PLAN
#include "../storage/n71-descriptor-scan-plan-core.h"
#if !defined(N71_SCAN_DESCRIPTOR_BLOCKS) || !defined(N71_SCAN_DESCRIPTOR_REL)
#error Descriptor scan requires owner-private compile-time geometry
#endif
#define N71_READ_SERIES_COUNT (1U+N71_SCAN_DESCRIPTOR_BLOCKS/4U+N71_SCAN_DESCRIPTOR_BLOCKS%4U)
#if N71_SCAN_DESCRIPTOR_BLOCKS < 1 || N71_SCAN_DESCRIPTOR_BLOCKS > 504 || N71_SCAN_DESCRIPTOR_REL < 1 || N71_READ_SERIES_COUNT > 127
#error Descriptor scan exceeds its fresh-tag bound
#endif
#else
#define N71_READ_SERIES_COUNT (N71_MULTIBLOCK_PLAN ? 6U : N71_CQ_WRAP_PLAN ? 17U : N71_GPT_FULL_PLAN ? 5U : 4U)
#endif
/* Original bounded arithmetic following standard NVMe queue semantics.
 * Slots/doorbells wrap; tags, CIDs and data/SGL/snapshot frames do not. */
static inline unsigned int n71_read_queue_slot(unsigned int step)
{
    return step % N71_RO_Q_ENTRIES;
}
static inline unsigned int n71_read_queue_next(unsigned int step)
{
    return (step+1U) % N71_RO_Q_ENTRIES;
}
static inline unsigned int n71_read_cq_phase(unsigned int step)
{
    return 1U ^ ((step/N71_RO_Q_ENTRIES)&1U);
}
#define N71_READ_SERIES_DMA_PAGES (2U*N71_READ_SERIES_COUNT)
#define N71_READ_SERIES_PAGES (3U*N71_READ_SERIES_COUNT)
#define N71_READ_MAX_BYTES (N71_LARGE_READ_PLAN ? 16384U : 4096U)
#define N71_READ_CPU_BYTES (N71_LARGE_READ_PLAN ? 32768U : N71_RO_HOST_FRAME_BYTES)
/* Four 4KiB references then two 16KiB Reads, all independent allocations.
 * TCB/SGL pages remain 16KiB; data/snapshot/target guards have 32KiB backing. */
static inline unsigned int n71_read_extent_lbas(unsigned int step)
{
#if N71_DESCRIPTOR_SCAN_PLAN
    return n71_scan_extent_lbas(N71_SCAN_DESCRIPTOR_BLOCKS,step);
#else
    return step<N71_READ_SERIES_COUNT ? (N71_MULTIBLOCK_PLAN && step>=4U ? 4U : 1U) : 0U;
#endif
}
static inline unsigned int n71_read_payload_bytes(unsigned int step)
{
    return 4096U*n71_read_extent_lbas(step);
}
static inline unsigned int n71_read_allocation_bytes(unsigned int index)
{
    return N71_LARGE_READ_PLAN && (index>=N71_READ_SERIES_DMA_PAGES || !(index&1U)) ? 32768U : N71_RO_HOST_FRAME_BYTES;
}
static inline unsigned int n71_read_staged_frame_bytes(unsigned int index)
{
    return N71_LARGE_READ_PLAN && index<N71_READ_SERIES_COUNT ? 32768U : N71_RO_HOST_FRAME_BYTES;
}
#if N71_LARGE_READ_PLAN
static inline void n71_multiblock_mark(unsigned char *p,unsigned long long seed)
{
    unsigned int i;
    for(i=0;i<32768U/8U;i++)n71_ro_le64(p+8U*i,n71_lba0_mark_word(seed,i));
}
static inline int n71_multiblock_data_state(const unsigned char *p,unsigned int step,
        unsigned long long seed,unsigned int *changed)
{
    unsigned int i,n=0,words=n71_read_payload_bytes(step)/8U;
    if(!p || !changed || !words)return -1;
    for(i=0;i<words;i++)if(n71_ro_get_le64(p+8U*i)!=n71_lba0_mark_word(seed,i))n++;
    *changed=n;
    for(i=words;i<32768U/8U;i++)if(n71_ro_get_le64(p+8U*i)!=n71_lba0_mark_word(seed,i))return -1;
    return n==words;
}
static inline int n71_multiblock_mode_valid(unsigned int enabled,unsigned int block,
        unsigned int probe,unsigned int pair,unsigned int base,unsigned int tail,
        unsigned int series,unsigned int single)
{
    return enabled==1U && block==1U && probe==1U && pair==1U &&
        base<=N71_RO_PHYSICAL_NSZE-4U && !tail && !series && !single;
}
#endif
/* One explicit consecutive pair per epoch, within the accepted namespace.
 * Legacy wrappers still bind base0; runtime separately gates new selection. */
static inline int n71_read_pair_base_valid(unsigned int base)
{
#if N71_APFS_OBJECT_PLAN
    return n71_object_io_plan_valid(base);
#elif N71_DESCRIPTOR_SCAN_PLAN
    return n71_scan_plan_valid(base,N71_SCAN_NSZE-1ULL,N71_SCAN_DESCRIPTOR_REL,N71_SCAN_DESCRIPTOR_BLOCKS);
#else
    return N71_MULTIBLOCK_PLAN ? base<=N71_RO_PHYSICAL_NSZE-4U : N71_GPT_FULL_PLAN ? base==1U : base<=N71_RO_PHYSICAL_NSZE-2U;
#endif
}
static inline unsigned int n71_read_pair_lba(unsigned int base,unsigned int step)
{
#if N71_APFS_OBJECT_PLAN
    return (unsigned)n71_object_io_lba(base,step);
#elif N71_DESCRIPTOR_SCAN_PLAN
    return (unsigned)n71_scan_request_lba(base,N71_SCAN_DESCRIPTOR_REL,N71_SCAN_DESCRIPTOR_BLOCKS,step);
#else
    return N71_MULTIBLOCK_PLAN ? base+(step<4U ? step : 0U) : N71_GPT_FULL_PLAN ? base+step : base+(step&1U);
#endif
}
static inline unsigned int n71_read_series_lba(unsigned int step)
{
#if N71_APFS_OBJECT_PLAN
    return (unsigned)n71_object_io_lba(N71_OBJECT_FIRST,step);
#elif N71_DESCRIPTOR_SCAN_PLAN
    return (unsigned)n71_scan_request_lba(0,N71_SCAN_DESCRIPTOR_REL,N71_SCAN_DESCRIPTOR_BLOCKS,step);
#else
    return N71_MULTIBLOCK_PLAN ? (step<4U ? step : 0U) : N71_GPT_FULL_PLAN ? 1U+step : step & 1U;
#endif
}
static inline unsigned long long n71_read_series_tag(unsigned int step)
{
    return step<N71_READ_SERIES_COUNT ?
        N71_RO_FLATDMA_VBASE | ((unsigned long long)(step+1U)<<23) : 0;
}
static inline int n71_read_series_mode_valid(unsigned int enabled,
        unsigned int flags,unsigned int identify,unsigned int queues,
        unsigned int delete_queues,unsigned int queue_flags,
        unsigned int single_read)
{
    return enabled ? flags==N71_LBA0_READ_FLAGS && identify && queues &&
        delete_queues && queue_flags==0U && !single_read :
        flags==N71_IO_QUEUE_FLAGS_UNSELECTED;
}
static inline int n71_read_pair_command(unsigned char *out,unsigned int step,
        const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags,
        unsigned int base)
{
    unsigned char command[N71_RO_CMD_BYTES];
    unsigned int i;
    if (!n71_read_pair_base_valid(base) || !out || step>=N71_READ_SERIES_COUNT || flags!=N71_LBA0_READ_FLAGS ||
        n71_s3e_ro_verify_queue_iova(layout) ||
        nsze!=N71_RO_PHYSICAL_NSZE || lba_bytes!=N71_RO_BLOCK_BYTES)
        return -1;
    if (n71_s3e_ro_encode_one_sector(command,layout,nsze,lba_bytes,
                                    n71_read_pair_lba(base,step))) return -1;
    command[1]=(unsigned char)flags;
    n71_ro_le16(command+2,step+1U);
    n71_ro_le64(command+24,n71_read_series_tag(step));
#if N71_LARGE_READ_PLAN
    n71_ro_le16(command+48,n71_read_extent_lbas(step)-1U); /* standard zero-based NLB */
#endif
    for (i=0;i<N71_RO_CMD_BYTES;i++) out[i]=command[i];
    return 0;
}
static inline int n71_read_series_command(unsigned char *out,unsigned int step,
        const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags)
{
    return n71_read_pair_command(out,step,layout,nsze,lba_bytes,flags,N71_GPT_FULL_PLAN ? 1U : 0U);
}
static inline int n71_read_pair_command_valid(const unsigned char *b,
        unsigned int step,const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags,
        unsigned int base)
{
    unsigned char expected[N71_RO_CMD_BYTES];
    unsigned int i;
    if (!b || n71_read_pair_command(expected,step,layout,nsze,lba_bytes,flags,base))
        return 0;
    for (i=0;i<N71_RO_CMD_BYTES;i++) if (b[i]!=expected[i]) return 0;
    return 1;
}
static inline int n71_read_series_command_valid(const unsigned char *b,
        unsigned int step,const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags)
{
    return n71_read_pair_command_valid(b,step,layout,nsze,lba_bytes,flags,N71_GPT_FULL_PLAN ? 1U : 0U);
}
static inline int n71_read_series_cqe_valid(unsigned int observed,
        const struct n71_s3e_admin_cqe_fields *v,unsigned int step)
{
    return step<N71_READ_SERIES_COUNT && v && observed==n71_read_cq_phase(step) &&
        v->status==observed && v->command_id==step+1U &&
        v->sq_id==1U && v->sq_head==n71_read_queue_next(step);
}
static inline int n71_cq_wrap_mode_valid(unsigned int enabled,unsigned int block,
        unsigned int probe,unsigned int pair,unsigned int base,unsigned int tail,
        unsigned int series,unsigned int single)
{
    return enabled==1U && block==1U && probe==1U && pair==1U &&
        n71_read_pair_base_valid(base) && !tail && !series && !single;
}
#if N71_DESCRIPTOR_SCAN_PLAN
static inline int n71_descriptor_scan_mode_valid(unsigned enabled,unsigned block,
        unsigned probe,unsigned pair,unsigned base,unsigned tail,unsigned series,unsigned single)
{
    return enabled==1U&&block==1U&&probe==1U&&pair==1U&&
        n71_read_pair_base_valid(base)&&!tail&&!series&&!single;
}
#endif
struct n71_read_series_frames {
    unsigned long long data[N71_READ_SERIES_COUNT],sgl[N71_READ_SERIES_COUNT];
};
static inline unsigned long long n71_read_series_frame(
        const struct n71_read_series_frames *f,unsigned int i)
{
    return !f || i>=N71_READ_SERIES_DMA_PAGES ? 0 :
        i<N71_READ_SERIES_COUNT ? f->data[i] : f->sgl[i-N71_READ_SERIES_COUNT];
}
static inline int n71_read_series_frames_valid(
        const struct n71_read_series_frames *f,
        const struct n71_s3e_ro_foreign_range *foreign,unsigned int count)
{
    unsigned int i,j;
    if (!f || count>128U || (count&&!foreign)) return 0;
    for (i=0;i<N71_READ_SERIES_DMA_PAGES;i++) {
        unsigned long long pa=n71_read_series_frame(f,i);
        if (!n71_ro_valid_host_frame(pa) || pa>N71_RO_DMA_ADDRESS_LIMIT-n71_read_staged_frame_bytes(i)) return 0;
#if N71_LARGE_READ_PLAN
        for(j=0;j<i;j++) {
            unsigned long long q=n71_read_series_frame(f,j);
            if(pa<q+n71_read_staged_frame_bytes(j) && q<pa+n71_read_staged_frame_bytes(i))return 0;
        }
#else
        for (j=0;j<i;j++) if (pa==n71_read_series_frame(f,j)) return 0;
#endif
        for (j=0;j<count;j++) {
            unsigned long long p=foreign[j].pa,n=foreign[j].bytes;
            if (!n || p>=N71_RO_DMA_ADDRESS_LIMIT ||
                n>N71_RO_DMA_ADDRESS_LIMIT-p ||
                (pa<p+n && p<pa+n71_read_staged_frame_bytes(i))) return 0;
        }
    }
    return 1;
}
/* CPU-only all-or-nothing shadow staging. Selected tags are distinct; tag0 and
 * every other slot remain unchanged. Runtime publishes page counts last. */
static inline int n71_read_series_stage(unsigned char *tcb,
        unsigned char *const sgl[N71_READ_SERIES_COUNT],const struct n71_read_series_frames *f,
        const struct n71_s3e_ro_foreign_range *foreign,unsigned int count)
{
    unsigned int i,j,k;
    if (!tcb || !sgl || !n71_read_series_frames_valid(f,foreign,count) ||
        n71_ro_get_le32(tcb)!=0x200U || n71_ro_get_le32(tcb+4)!=1U ||
        !n71_ro_get_le32(tcb+8) || !n71_ro_get_le64(tcb+16)) return -1;
    for (i=0;i<N71_READ_SERIES_COUNT;i++) {
        unsigned long a,b;
        if (!sgl[i]) return -1;
        a=(unsigned long)sgl[i];b=(unsigned long)tcb;
        if ((a<=b&&b-a<N71_RO_HOST_FRAME_BYTES) ||
            (b<a&&a-b<N71_RO_HOST_FRAME_BYTES)) return -1;
        for (j=0;j<i;j++) {
            b=(unsigned long)sgl[j];
            if ((a<=b&&b-a<N71_RO_HOST_FRAME_BYTES) ||
                (b<a&&a-b<N71_RO_HOST_FRAME_BYTES)) return -1;
        }
        for (k=0;k<N71_RO_TCB_BYTES;k++)
            if (tcb[(i+1U)*N71_RO_TCB_BYTES+k]) return -1;
        for (k=0;k<N71_RO_HOST_FRAME_BYTES;k++) if (sgl[i][k]) return -1;
    }
    for (i=0;i<N71_READ_SERIES_COUNT;i++) {
        unsigned char *slot=tcb+(i+1U)*N71_RO_TCB_BYTES;
        #if N71_LARGE_READ_PLAN
        for(j=0;j<n71_read_extent_lbas(i);j++)
            n71_ro_le32(sgl[i]+4U*j,(unsigned int)((f->data[i]>>12)+j));
#else
        n71_ro_le32(sgl[i],(unsigned int)(f->data[i]>>12));
#endif
        n71_ro_le32(slot,0x200U);
        n71_ro_le32(slot+8,(unsigned int)(f->data[i]>>12));
        n71_ro_le64(slot+16,f->sgl[i]);
        #if N71_LARGE_READ_PLAN
        n71_ro_le32(slot+4,n71_read_extent_lbas(i));
#else
        n71_ro_le32(slot+4,1U);
#endif
    }
    return 0;
}
struct n71_read_series_ops {
    int (*qualified)(void *,unsigned int);
    int (*submit)(void *,unsigned int,const unsigned char *);
    int (*wait_cqe)(void *,unsigned int,unsigned int *,
                    struct n71_s3e_admin_cqe_fields *);
    int (*ack_cq)(void *,unsigned int);
    int (*wait_data)(void *,unsigned int);
    int (*snapshot)(void *,unsigned int);
    int (*stable)(void *,unsigned int);
    int (*compare_pairs)(void *);
};
struct n71_read_series_result {
    unsigned int submitted,accepted,snapshotted,stability_checks,pairs_valid;
};
/* Compile-time bounded single-sector Reads with distinct tags/data/SGL frames.
 * Only the separately selected 17-Read mode wraps SQ/CQ slots once; it never
 * reuses a data/SGL/target/snapshot frame or authorizes DMA release. */
static inline int n71_read_pair_core(const struct n71_read_series_ops *o,
        void *ctx,const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags,
        struct n71_read_series_result *r,unsigned int base)
{
    unsigned char command[64];
    unsigned int i,observed;
    struct n71_s3e_admin_cqe_fields v;
    int rc;
    if (!r) return -1;
    r->submitted=r->accepted=r->snapshotted=r->stability_checks=r->pairs_valid=0;
    if (!n71_read_pair_base_valid(base) || !o || !o->qualified || !o->submit || !o->wait_cqe || !o->ack_cq ||
        !o->wait_data || !o->snapshot || !o->stable || !o->compare_pairs)
        return -1;
    for (i=0;i<N71_READ_SERIES_COUNT;i++) {
        if (n71_read_pair_command(command,i,layout,nsze,lba_bytes,flags,base) ||
            !o->qualified(ctx,i)) return -1;
        rc=o->submit(ctx,i,command);
        if (rc) return rc;
        r->submitted++;
        observed=0;v=(struct n71_s3e_admin_cqe_fields){0};
        rc=o->wait_cqe(ctx,i,&observed,&v);
        if (rc) return rc;
        if (!n71_read_series_cqe_valid(observed,&v,i)) return -2;
        rc=o->ack_cq(ctx,i);
        if (rc) return rc;
        rc=o->wait_data(ctx,i);
        if (rc) return rc;
        r->accepted++;
        rc=o->snapshot(ctx,i);
        if (rc) return rc;
        r->snapshotted++;
        rc=o->stable(ctx,i+1U);
        if (rc) return rc;
        r->stability_checks++;
    }
    rc=o->compare_pairs(ctx);
    if (rc) return rc;
    r->pairs_valid=1;
    rc=o->stable(ctx,N71_READ_SERIES_COUNT);
    if (rc) return rc;
    r->stability_checks++;
    return 0;
}
static inline int n71_read_series_core(const struct n71_read_series_ops *o,
        void *ctx,const struct n71_s3e_ro_io_layout *layout,
        unsigned long long nsze,unsigned int lba_bytes,unsigned int flags,
        struct n71_read_series_result *r)
{
    return n71_read_pair_core(o,ctx,layout,nsze,lba_bytes,flags,r,N71_GPT_FULL_PLAN ? 1U : 0U);
}
#endif
