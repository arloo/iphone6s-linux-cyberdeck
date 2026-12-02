/* SPDX-License-Identifier: MIT */
#ifndef N71_DESCRIPTOR_SCAN_PLAN_CORE_H
#define N71_DESCRIPTOR_SCAN_PLAN_CORE_H
/* CPU-only plan: one container block-zero Read, complete non-overlapping
 * four-sector descriptor Reads, then singleton tail blocks. No tag reuse. */
#define N71_SCAN_MAX_READS 127U
#define N71_SCAN_MAX_BLOCKS 504U
#define N71_SCAN_NSZE 15625000ULL
static inline unsigned n71_scan_request_count(unsigned blocks)
{
 return blocks&&blocks<=N71_SCAN_MAX_BLOCKS ? 1U+blocks/4U+blocks%4U : 0U;
}
static inline int n71_scan_plan_valid(unsigned long long first,
 unsigned long long last,unsigned long long relative,unsigned blocks)
{
 unsigned count=n71_scan_request_count(blocks);
 return first>=6ULL&&first<N71_SCAN_NSZE&&last>=first&&last<N71_SCAN_NSZE&&
  relative>0&&relative<=last-first&&blocks<=last-first-relative+1ULL&&
  count>1U&&count<=N71_SCAN_MAX_READS;
}
static inline unsigned n71_scan_extent_lbas(unsigned blocks,unsigned step)
{
 unsigned count=n71_scan_request_count(blocks);
 return !count||count>N71_SCAN_MAX_READS||step>=count ? 0U :
  step&&step<=blocks/4U ? 4U : 1U;
}
static inline unsigned long long n71_scan_request_lba(unsigned long long first,
 unsigned long long relative,unsigned blocks,unsigned step)
{
 if(!n71_scan_extent_lbas(blocks,step))return N71_SCAN_NSZE;
 if(!step)return first;
 return first+relative+(step<=blocks/4U ? 4ULL*(step-1U) :
  4ULL*(blocks/4U)+(step-1U-blocks/4U));
}
#endif
