/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef N71_APFS_OBJECT_IO_PLAN_CORE_H
#define N71_APFS_OBJECT_IO_PLAN_CORE_H
/* Owner-private compile-time references; never a general request interface.
 * One anchor, selected map/NXSB, complete single-block mapped objects, OMAP.
 * At most fifteen commands, all fresh tags/backing and no ring/data reuse. */
#if !defined(N71_OBJECT_COUNT) || !defined(N71_OBJECT_FIRST) || !defined(N71_OBJECT_PARTITION_BLOCKS) || !defined(N71_OBJECT_REL_LIST)
#error Explicit object plan requires a private geometry header
#endif
#if N71_OBJECT_COUNT < 5 || N71_OBJECT_COUNT > 15
#error Object plan must fit one bounded nonwrapping queue cycle
#endif
static const unsigned long long n71_object_relative[N71_OBJECT_COUNT]=N71_OBJECT_REL_LIST;
static inline int n71_object_io_plan_valid(unsigned long long first)
{
 unsigned i,j;
 if(first!=N71_OBJECT_FIRST||first<6ULL||first>=15625000ULL||
    N71_OBJECT_PARTITION_BLOCKS<2ULL||N71_OBJECT_PARTITION_BLOCKS>15625000ULL-first||
    n71_object_relative[0]||!n71_object_relative[1]||
    n71_object_relative[2]!=n71_object_relative[1]+1ULL)return 0;
 for(i=0;i<N71_OBJECT_COUNT;i++) {
  if(n71_object_relative[i]>=N71_OBJECT_PARTITION_BLOCKS)return 0;
  for(j=0;j<i;j++)if(n71_object_relative[i]==n71_object_relative[j])return 0;
 }
 return 1;
}
static inline unsigned long long n71_object_io_lba(unsigned long long first,unsigned step)
{ return n71_object_io_plan_valid(first)&&step<N71_OBJECT_COUNT ? first+n71_object_relative[step] : ~0ULL; }
#endif
