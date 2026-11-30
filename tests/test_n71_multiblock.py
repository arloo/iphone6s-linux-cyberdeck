# SPDX-License-Identifier: MIT
"""Execute the real mixed-size core, staging, runtime and private helper offline."""
import subprocess
import tempfile
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
COMMON=r'''
#define N71_MULTIBLOCK_PLAN 1
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <errno.h>
#include "experimental/port0/n71_s3e_ro_block_core.h"
static const unsigned literal_bytes[6] __attribute__((unused))={4096,4096,4096,4096,16384,16384};
static const unsigned literal_relative[6] __attribute__((unused))={0,1,2,3,0,0};
'''
WIRE=COMMON+r'''
static unsigned submitted,acked,data_seen,snapshots,checks,fail_step,fail_stage;
static struct n71_s3e_ro_io_layout L={0x80010000ULL,0x80011000ULL,0x80012000ULL,0x80013000ULL,0x40800000ULL};
static int qualified(void*c,unsigned s){(void)c;assert(s==submitted);return !(s==fail_step&&fail_stage==0);}
static int submit(void*c,unsigned s,const unsigned char*b){(void)c;assert(s==submitted);assert(b[0]==2&&b[1]==32&&n71_ro_get_le32(b+4)==1);assert(n71_ro_get_le64(b+40)==4001+literal_relative[s]);assert(n71_ro_get_le32(b+48)==(s<4?0U:3U));assert(n71_ro_get_le64(b+24)==(0x40000000ULL|((uint64_t)(s+1)<<23)));if(s==fail_step&&fail_stage==1)return -7;submitted++;return 0;}
static int cq(void*c,unsigned s,unsigned*o,struct n71_s3e_admin_cqe_fields*v){(void)c;if(s==fail_step&&fail_stage==2)return -7;*o=1;*v=(struct n71_s3e_admin_cqe_fields){1,s+1,1,s+1};if(s==fail_step&&fail_stage==3)v->sq_head=0;return 0;}
static int ack(void*c,unsigned s){(void)c;assert(acked==s);if(s==fail_step&&fail_stage==4)return -7;acked++;return 0;}
static int arrived(void*c,unsigned s){(void)c;assert(data_seen==s);if(s==fail_step&&fail_stage==5)return -7;data_seen++;return 0;}
static int snapshot(void*c,unsigned s){(void)c;assert(snapshots==s);if(s==fail_step&&fail_stage==6)return -7;snapshots++;return 0;}
static int stable(void*c,unsigned n){(void)c;if(n-1==fail_step&&fail_stage==7)return -7;checks++;return 0;}
static int compare(void*c){(void)c;return fail_stage==8?-7:0;}
int main(void){unsigned char b[64],copy[64];unsigned i,j,status;struct n71_read_series_result r;struct n71_read_series_ops ops={qualified,submit,cq,ack,arrived,snapshot,stable,compare};
 assert(N71_READ_SERIES_COUNT==6);
 for(i=0;i<6;i++){
  assert(n71_read_payload_bytes(i)==literal_bytes[i]);assert(n71_read_pair_lba(4001,i)==4001+literal_relative[i]);
  assert(!n71_read_pair_command(b,i,&L,15625000,4096,32,4001));
  assert(b[2]==i+1&&b[3]==0&&b[48]==(i<4?0:3)&&b[49]==0);
  for(j=0;j<64;j++){memcpy(copy,b,64);copy[j]^=1;assert(!n71_read_pair_command_valid(copy,i,&L,15625000,4096,32,4001));}
  for(status=0;status<65536;status++){struct n71_s3e_admin_cqe_fields c={status,i+1,1,i+1};assert(n71_read_series_cqe_valid(status,&c,i)==(status==1));}
 }
 memset(b,0xa5,64);memcpy(copy,b,64);assert(n71_read_pair_command(b,6,&L,15625000,4096,32,4001));assert(!memcmp(b,copy,64));
 assert(n71_read_pair_base_valid(15624996));assert(!n71_read_pair_base_valid(15624997));
 for(fail_step=0;fail_step<6;fail_step++)for(fail_stage=0;fail_stage<9;fail_stage++){
  submitted=acked=data_seen=snapshots=checks=0;assert(n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,4001));assert(submitted<=fail_step+1||fail_stage==8);assert(acked<=submitted&&data_seen<=acked&&snapshots<=data_seen);
 }
 fail_step=99;fail_stage=99;submitted=acked=data_seen=snapshots=checks=0;assert(!n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,4001));assert(r.submitted==6&&r.accepted==6&&r.snapshotted==6&&r.stability_checks==7&&r.pairs_valid==1);
 return 0;}
'''
STAGE=COMMON+r'''
static unsigned char table[16384],saved[16384],sgl[6][16384],old_sgl[6][16384];
static unsigned char *pointers[6];
static struct n71_read_series_frames f;
static void reset(void){unsigned i;memset(table,0x3c,sizeof(table));memset(table+128,0,6*128);n71_ro_le32(table,0x200);n71_ro_le32(table+4,1);n71_ro_le32(table+8,0x1111);n71_ro_le64(table+16,0x700000);for(i=0;i<6;i++){f.data[i]=0x1000000ULL+i*0x20000ULL;f.sgl[i]=0x2000000ULL+i*0x4000ULL;pointers[i]=sgl[i];}memset(sgl,0,sizeof(sgl));}
static void refused_unchanged(const struct n71_s3e_ro_foreign_range*range,unsigned n){memcpy(saved,table,sizeof(table));memcpy(old_sgl,sgl,sizeof(sgl));assert(n71_read_series_stage(table,pointers,&f,range,n));assert(!memcmp(table,saved,sizeof(table)));assert(!memcmp(sgl,old_sgl,sizeof(sgl)));}
int main(void){unsigned i,j;struct n71_s3e_ro_foreign_range foreign;
 reset();memcpy(saved,table,sizeof(table));assert(!n71_read_series_stage(table,pointers,&f,0,0));assert(!memcmp(table,saved,128));assert(!memcmp(table+7*128,saved+7*128,sizeof(table)-7*128));
 for(i=0;i<6;i++){unsigned pages=i<4?1:4;assert(n71_ro_get_le32(table+(i+1)*128+4)==pages);assert(n71_ro_get_le32(table+(i+1)*128)==0x200);for(j=0;j<pages;j++)assert(n71_ro_get_le32(sgl[i]+4*j)==(f.data[i]>>12)+j);for(j=4*pages;j<16384;j++)assert(!sgl[i][j]);}
 for(i=0;i<6*128;i++){reset();table[128+i]=1;refused_unchanged(0,0);}
 for(i=0;i<6;i++)for(j=0;j<2;j++){reset();foreign=(struct n71_s3e_ro_foreign_range){f.data[i]+j*16384+16383,1};refused_unchanged(&foreign,1);}
 reset();f.sgl[5]=f.data[0]+16384;refused_unchanged(0,0);
 reset();f.data[4]=f.data[0]+16384;refused_unchanged(0,0);
 for(i=0;i<6;i++){reset();sgl[i][16383]=1;refused_unchanged(0,0);}
 reset();f.data[1]=(1ULL<<36)-16384;refused_unchanged(0,0);
 return 0;}
'''
GUARD=COMMON+r'''
static unsigned char data[32768];
int main(void){unsigned s,i,changed;uint64_t seed=0x1020304050607080ULL;
 for(s=0;s<6;s++){unsigned words=literal_bytes[s]/8;n71_multiblock_mark(data,seed);assert(n71_multiblock_data_state(data,s,seed,&changed)==0&&changed==0);
  for(i=0;i<words;i++)n71_ro_le64(data+8*i,n71_lba0_mark_word(seed,i)^1ULL);
  assert(n71_multiblock_data_state(data,s,seed,&changed)==1&&changed==words);
  for(i=words;i<4096;i++){data[8*i]^=1;assert(n71_multiblock_data_state(data,s,seed,&changed)==-1);data[8*i]^=1;}
  for(i=0;i<words;i++){n71_ro_le64(data+8*i,n71_lba0_mark_word(seed,i));assert(n71_multiblock_data_state(data,s,seed,&changed)==0&&changed==words-1);n71_ro_le64(data+8*i,n71_lba0_mark_word(seed,i)^1ULL);}
 }
 assert(n71_multiblock_data_state(data,6,seed,&changed)==-1);
 return 0;}
'''
RUNTIME_PRELUDE=COMMON+r'''
typedef uint64_t u64;typedef unsigned char u8;typedef uint64_t dma_addr_t;
struct device {int unused;};static struct device dev;
static struct {struct device *dev;} n71_nvmmu_memory={&dev};
#define PAGE_SIZE 16384U
#define DMA_BIDIRECTIONAL 0
#define dma_rmb() ((void)0)
#define pr_info(...) ((void)0)
static unsigned sync_calls;
static void dma_sync_single_for_cpu(struct device*d,dma_addr_t a,size_t n,int dir){(void)a;(void)dir;assert(d==&dev&&n==32768);sync_calls++;}
static void dma_sync_single_for_device(struct device*d,dma_addr_t a,size_t n,int dir){dma_sync_single_for_cpu(d,a,n,dir);}
static int n71_admin_csts(void*c){(void)c;return 1;}
static void usleep_range(unsigned a,unsigned b){(void)a;(void)b;}
static void *memchr_inv(const void*p,int value,size_t n){const unsigned char*b=p;size_t i;for(i=0;i<n;i++)if(b[i]!=(unsigned char)value)return (void*)(b+i);return 0;}
'''
RUNTIME_MAIN=r'''
static unsigned char data[6][32768],snap[6][32768];
static void setup(void){unsigned i,j;memset(&n71_read_series_memory,0,sizeof(n71_read_series_memory));memset(snap,0,sizeof(snap));for(i=0;i<6;i++){
 n71_read_series_memory.page[2*i]=data[i];n71_read_series_memory.page[12+i]=snap[i];n71_read_series_memory.seed[i]=100+i;n71_read_series_memory.valid[i]=n71_read_series_memory.acked[i]=true;
 n71_multiblock_mark(data[i],100+i);for(j=0;j<literal_bytes[i];j++)data[i][j]=(unsigned char)(1+((i<4?i:j/4096)*53)+(j%4096)*7);
 assert(!n71_read_series_wait_data(0,i));assert(n71_read_series_memory.changed[i]==literal_bytes[i]/8);assert(!n71_read_series_snapshot(0,i));assert(!n71_read_series_stable(0,i+1));
 }}
int main(void){unsigned i;setup();assert(!n71_read_series_compare(0));assert(sync_calls>0);
 for(i=0;i<6;i++){setup();data[i][literal_bytes[i]]^=1;assert(n71_read_series_stable(0,6)==-EUCLEAN);data[i][literal_bytes[i]]^=1;assert(n71_read_series_stable(0,6)==-EUCLEAN);}
 for(i=0;i<6;i++){setup();snap[i][32767]=1;assert(n71_read_series_stable(0,6)==-EUCLEAN);}
 for(i=0;i<4;i++){setup();snap[5][4096*i+4095]^=1;assert(n71_read_series_compare(0)==-EUCLEAN);}
 setup();n71_ro_le64(data[5]+16376,n71_lba0_mark_word(105,2047));n71_read_series_memory.data_arrived[5]=false;assert(n71_read_series_wait_data(0,5)==-ENODATA);
 return 0;}
'''

class MultiBlockTests(unittest.TestCase):
 def compile_run(self,source,args=()):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'test.c').write_text(source)
   q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT),str(p/'test.c'),'-o',str(p/'test')],text=True,capture_output=True)
   self.assertEqual(q.returncode,0,q.stderr)
   q=subprocess.run([str(p/'test'),*map(str,args)],text=True,capture_output=True)
   self.assertEqual(q.returncode,0,q.stdout+q.stderr)
   return q
 def test_actual_wire_core_literal_sizes_all_bytes_all_statuses_and_failure_stages(self):self.compile_run(WIRE)
 def test_actual_shadow_staging_four_PFNs_guards_overlap_and_dirty_preimages(self):self.compile_run(STAGE)
 def test_every_guard_word_and_partial_payload_witness_for_both_read_sizes(self):self.compile_run(GUARD)
 def test_actual_runtime_cache_extent_snapshot_guard_and_all_slice_comparisons(self):
  text=(ROOT/'experimental/port0/n71_s3e_read_series_runtime.h').read_text();a=text.index('static struct {');b=text.index('} n71_read_series_memory;',a)+len('} n71_read_series_memory;');state=text[a:b]
  a=text.index('static int n71_read_series_wait_data');b=text.index('static int n71_read_series_completed_safely',a)
  self.compile_run(RUNTIME_PRELUDE+state+'\n'+text[a:b]+RUNTIME_MAIN)
 def test_gate_default_off_and_mutually_exclusive_plans(self):
  text=(ROOT/'experimental/port0/n71_s3e_p0_asserted_reset_rootstart.c').read_text();self.assertIn('static bool ans_ro_multiblock_once;',text);self.assertLess(text.index('if (!n71_multiblock_mode_valid'),text.index('if (!n71_board_gate())',text.index('static int __init')))
  self.compile_run(COMMON+'int main(void){assert(n71_multiblock_mode_valid(1,1,1,1,1001,0,0,0));assert(!n71_multiblock_mode_valid(0,1,1,1,1001,0,0,0));assert(!n71_multiblock_mode_valid(1,1,1,1,15624997,0,0,0));return 0;}')
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'mixed.c';f.write_text('#define N71_CQ_WRAP_PLAN 1\n'+COMMON+'int main(void){return 0;}');q=subprocess.run(['cc','-std=c11','-I',str(ROOT),'-c',str(f),'-o',str(Path(d)/'x.o')],capture_output=True);self.assertNotEqual(q.returncode,0)

BIO=COMMON+r'''
int main(void){unsigned i;struct n71_ro_block_flow f={.active=1};struct n71_ro_block_request r,bad;for(i=0;i<6;i++){
 r=(struct n71_ro_block_request){.sector=8ULL*(4001+literal_relative[i]),.is_read=1,.bytes=literal_bytes[i],.segments=1,.trusted_bio=1,.trusted_page=1};
 bad=r;bad.is_read=0;assert(n71_ro_block_pair_admit(&f,&bad,4001));bad=r;bad.bytes=(i<4?16384:4096);assert(n71_ro_block_pair_admit(&f,&bad,4001));bad=r;bad.sector+=8;assert(n71_ro_block_pair_admit(&f,&bad,4001));bad=r;bad.trusted_page=0;assert(n71_ro_block_pair_admit(&f,&bad,4001));bad=r;bad.segments=2;assert(n71_ro_block_pair_admit(&f,&bad,4001));assert(f.admitted==i&&f.delivered==i&&!f.pending);
 assert(!n71_ro_block_pair_admit(&f,&r,4001));assert(f.pending&&f.admitted==i+1);assert(!n71_ro_block_deliver(&f,i));
 }n71_ro_block_close(&f,0);assert(n71_ro_block_flow_complete(&f));return 0;}
'''
CHAR_PRELUDE=COMMON+r'''
typedef long long loff_t;typedef long ssize_t;
struct file {int unused;};
#define __user
#define CAP_SYS_RAWIO 1
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,y) ((x)=(y))
#define msecs_to_jiffies(x) (x)
static unsigned complete_calls,copied_bytes;
static bool allowed=true,locked;
static int copy_fault;
static struct {unsigned next,requested,copied;int read_lock,reply,request,consumed,reply_rc;bool active,failed;} n71_ro_probe={.active=true};
static struct {void *target[6];} n71_ro_block_memory;
static unsigned int n71_series_base(void){return 4001;}
static int capable(int x){(void)x;return allowed;}
static int mutex_trylock(int*p){(void)p;if(locked)return 0;locked=true;return 1;}
static void mutex_unlock(int*p){(void)p;assert(locked);locked=false;}
static void reinit_completion(int*p){(void)p;}
static void complete(int*p){(void)p;complete_calls++;}
static int wait_for_completion_timeout(int*p,unsigned t){(void)p;(void)t;return 1;}
static int copy_to_user(void*out,const void*in,size_t n){assert(n==literal_bytes[n71_ro_probe.next]);if(copy_fault)return 1;copied_bytes+=n;memcpy(out,in,n);return 0;}
'''
CHAR_MAIN=r'''
static unsigned char target[6][32768],out[16384];
int main(void){unsigned i;loff_t pos;struct file file={0};for(i=0;i<6;i++){n71_ro_block_memory.target[i]=target[i];memset(target[i],i+1,sizeof(target[i]));}
 allowed=false;pos=4001LL*4096;assert(n71_ro_probe_read(&file,(char*)out,4096,&pos)==-EACCES);allowed=true;
 for(i=0;i<6;i++){unsigned before=complete_calls;pos=(4001LL+literal_relative[i])*4096;
  assert(n71_ro_probe_read(&file,(char*)out,literal_bytes[i]==4096?16384:4096,&pos)==-EINVAL);assert(n71_ro_probe.next==i&&complete_calls==before);
  assert(n71_ro_probe_read(&file,(char*)out,literal_bytes[i],&pos)==literal_bytes[i]);assert(pos==(4001LL+literal_relative[i])*4096+literal_bytes[i]);assert(out[0]==i+1&&out[literal_bytes[i]-1]==i+1);
 }
 assert(n71_ro_probe.copied==6&&n71_ro_probe.requested==6&&copied_bytes==49152);pos=4001LL*4096;assert(n71_ro_probe_read(&file,(char*)out,4096,&pos)==-EINVAL);
 n71_ro_probe.next=n71_ro_probe.requested=n71_ro_probe.copied=0;copy_fault=1;pos=4001LL*4096;
 assert(n71_ro_probe_read(&file,(char*)out,4096,&pos)==-EFAULT);assert(n71_ro_probe.failed&&!n71_ro_probe.copied);
 assert(n71_ro_probe_read(&file,(char*)out,4096,&pos)==-EINVAL);return 0;}
'''
HELPER=r'''
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <sys/sysmacros.h>
#include <linux/magic.h>
#include <time.h>
#include <unistd.h>
static int scenario,actual_reads,total_calls,closed,unlinked,wiped,created;
static uid_t fake_uid(void){return scenario==10?1000:0;}
static int fake_limits(int r,const struct rlimit*l){assert(r==RLIMIT_CORE&&!l->rlim_cur&&!l->rlim_max);return 0;}
static int fake_prctl(int option,...){assert(option==PR_SET_DUMPABLE);return 0;}
static int fake_statfs(const char*p,struct statfs*s){assert(!strcmp(p,"/dev"));memset(s,0,sizeof(*s));s->f_type=scenario==9?0xef53:TMPFS_MAGIC;return 0;}
static int fake_lstat(const char*p,struct stat*s){(void)s;assert(!strcmp(p,"/dev/n71nand-probe"));errno=ENOENT;return -1;}
static FILE*fake_fopen(const char*p,const char*m){static char text[]="Character devices:\n240 n71nand_probe\n";assert(!strcmp(p,"/proc/devices")&&!strcmp(m,"r"));return fmemopen(text,sizeof(text)-1,"r");}
static int fake_mknod(const char*p,mode_t mode,dev_t dev){assert(!strcmp(p,"/dev/n71nand-probe")&&mode==(S_IFCHR|0600)&&major(dev)==240);created++;return 0;}
static int fake_open(const char*p,int flags,...){assert(!strcmp(p,"/dev/n71nand-probe"));if((flags&O_ACCMODE)==O_RDWR){errno=EACCES;return -1;}assert((flags&O_ACCMODE)==O_RDONLY);return 77;}
static int fake_fstat(int fd,struct stat*s){assert(fd==77);memset(s,0,sizeof(*s));s->st_mode=S_IFCHR|0600;s->st_rdev=makedev(240,0);return 0;}
static ssize_t fake_pread(int fd,void*buf,size_t n,off_t off){unsigned i;assert(fd==77);total_calls++;
 if(total_calls==1){assert(n==1&&off==1001LL*4096);errno=EINVAL;return -1;}
 if(total_calls==2){assert(n==4096&&off==1002LL*4096);errno=EINVAL;return -1;}
 i=actual_reads++;assert(i<6&&n==(i<4?4096U:16384U)&&off==(1001LL+(i<4?i:0))*4096);
 if(scenario>=1&&scenario<=6&&i==(unsigned)(scenario-1)){errno=EIO;return -1;}
 for(size_t j=0;j<n;j++)((unsigned char*)buf)[j]=(unsigned char)(5+37*(i<4?i:j/4096)+(j%4096)*11);
 if(scenario==8&&i==5)((unsigned char*)buf)[16383]^=1;
 return scenario==7&&i==5?(ssize_t)n-1:(ssize_t)n;}
static int fake_close(int fd){assert(fd==77);closed++;return 0;}
static int fake_unlink(const char*p){assert(!strcmp(p,"/dev/n71nand-probe"));unlinked++;return 0;}
static void fake_wipe(void*p,size_t n){assert(n==6*16384);memset(p,0,n);wiped++;}
#define geteuid fake_uid
#define setrlimit fake_limits
#define prctl fake_prctl
#define statfs(...) fake_statfs(__VA_ARGS__)
#define lstat fake_lstat
#define fopen fake_fopen
#define mknod fake_mknod
#define open fake_open
#define fstat fake_fstat
#define pread fake_pread
#define close fake_close
#define unlink fake_unlink
#define explicit_bzero fake_wipe
#define main probe_main
#include "experimental/storage/n71-nand-multiblock-probe.c"
#undef main
int main(int argc,char**argv){unsigned base;int rc;char*a[]={"probe","--multiblock","1000","100000","1",0};scenario=argc>1?atoi(argv[1]):0;
 const char *invalid[]={"","-1","+1","1 ","1x","18446744073709551616","99999999999999999999999999"};
 for(unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++){a[4]=(char*)invalid[i];assert(select_span(5,a,&base));}a[4]="1";assert(!select_span(5,a,&base)&&base==1001);
 rc=probe_main(5,a);
 if(scenario==0){assert(!rc&&actual_reads==6&&total_calls==8);}
 else if(scenario<=6){assert(rc==1&&actual_reads==scenario&&total_calls==scenario+2);}
 else if(scenario<=8){assert(rc==1&&actual_reads==6&&total_calls==8);}
 else{assert(rc==2&&!actual_reads&&!created&&!closed&&!unlinked&&!wiped);return 0;}
 assert(created==1&&closed==1&&unlinked==1&&wiped==1);return 0;}
'''

class MultiBlockCopyTests(unittest.TestCase):
 compile_run=MultiBlockTests.compile_run
 def test_actual_block_admission_matches_each_private_extent_and_never_consumes_invalid_requests(self):self.compile_run(BIO)
 def test_actual_kernel_character_read_copies_full_16KiB_and_rejects_wrong_size_or_order(self):
  text=(ROOT/'experimental/port0/n71_s3e_ro_probe_runtime.h').read_text();a=text.index('static ssize_t n71_ro_probe_read');b=text.index('static const struct file_operations',a);self.compile_run(CHAR_PRELUDE+text[a:b]+CHAR_MAIN)
 def test_actual_new_helper_six_complete_copies_and_no_payload_output(self):
  q=self.compile_run(HELPER);self.assertIn('MULTIBLOCK_PREAD_PASS completed=6',q.stdout);self.assertNotIn('1001',q.stdout+q.stderr)
 def test_actual_helper_every_failed_Read_short_bulk_bad_data_and_non_RAM_directory_stop(self):
  for case in range(1,11):
   with self.subTest(case=case):
    q=self.compile_run(HELPER,[case]);self.assertNotIn('MULTIBLOCK_PREAD_PASS',q.stdout);self.assertNotIn('1001',q.stdout+q.stderr)

CLAIM_PRELUDE=COMMON+r'''
typedef uint64_t u64;
#define PAGE_SIZE 16384U
#define virt_to_phys(p) ((u64)(uintptr_t)(p))
static struct {void *page[N71_READ_SERIES_PAGES];} n71_read_series_memory;
static unsigned calls;
static u64 observed[4];
static int n71_ro_io_dma_claim_valid(u64 pa,const struct n71_s3e_ro_foreign_range*f,unsigned count,unsigned io){unsigned i;assert(io==4);observed[calls++]=pa;if(!n71_ro_valid_host_frame(pa))return -EPERM;for(i=0;i<count;i++)if(pa<f[i].pa+f[i].bytes&&f[i].pa<pa+16384)return -EBUSY;return 0;}
'''
CLAIM_MAIN=r'''
int main(void){struct n71_s3e_ro_foreign_range foreign={0x100000+32767,1};calls=0;assert(n71_multiblock_claim(0x100000,32768,&foreign,1,0)==-EBUSY);assert(calls==2&&observed[0]==0x100000&&observed[1]==0x104000);
 calls=0;assert(!n71_multiblock_claim(0x100000,32768,0,0,0));assert(calls==2);
 calls=0;assert(n71_multiblock_claim((1ULL<<36)-16384,32768,0,0,0)==-EPERM);assert(calls==2);
 n71_read_series_memory.page[0]=(void*)(uintptr_t)0x100000;calls=0;assert(n71_multiblock_claim(0x104000,16384,0,0,1)==-EBUSY);
 n71_read_series_memory.page[1]=(void*)(uintptr_t)0x200000;calls=0;assert(n71_multiblock_claim(0x1fc000,32768,0,0,2)==-EBUSY);
 calls=0;assert(n71_multiblock_claim(0x300000,8192,0,0,0)==-EPERM&&!calls);
 return 0;}
'''
class MultiBlockSpanTests(unittest.TestCase):
 compile_run=MultiBlockTests.compile_run
 def test_actual_runtime_claim_checks_second_guard_page_previous_intervals_and_address_limit(self):
  text=(ROOT/'experimental/port0/n71_s3e_read_series_runtime.h').read_text();a=text.index('static int n71_multiblock_claim(');b=text.index('\n#endif',a);self.compile_run(CLAIM_PRELUDE+text[a:b]+CLAIM_MAIN)
