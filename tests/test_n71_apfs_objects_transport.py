# SPDX-License-Identifier: MIT
"""Fixed 11-Read object transport, independent CPU wire/admission/runtime fixtures."""
from pathlib import Path
import tempfile,subprocess,unittest
import test_n71_multiblock as mb
ROOT=Path(__file__).resolve().parents[1]
COMMON=r'''
#define N71_APFS_OBJECT_PLAN 1
#define N71_OBJECT_COUNT 11U
#define N71_OBJECT_FIRST 4000ULL
#define N71_OBJECT_PARTITION_BLOCKS 1000ULL
#define N71_OBJECT_REL_LIST {0,1,2,20,22,24,26,28,30,32,100}
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <errno.h>
#include "experimental/port0/n71_s3e_ro_block_core.h"
'''
WIRE=COMMON+r'''
static unsigned submitted,acked,arrived,snapshots,checks,fail_step=999,fail_stage=999;
static const unsigned expected[]={4000,4001,4002,4020,4022,4024,4026,4028,4030,4032,4100};
static struct n71_s3e_ro_io_layout L={0x80010000ULL,0x80011000ULL,0x80012000ULL,0x80013000ULL,0x40800000ULL};
static int qualified(void*c,unsigned s){(void)c;assert(s==submitted);return !(s==fail_step&&fail_stage==0);}
static int submit(void*c,unsigned s,const unsigned char*b){(void)c;assert(s==submitted);assert(b[0]==2&&b[1]==32&&n71_ro_get_le32(b+4)==1);assert(n71_ro_get_le64(b+40)==expected[s]);assert(!n71_ro_get_le32(b+48));assert(n71_ro_get_le64(b+24)==(0x40000000ULL|((uint64_t)(s+1)<<23)));if(s==fail_step&&fail_stage==1)return -7;submitted++;return 0;}
static int cq(void*c,unsigned s,unsigned*o,struct n71_s3e_admin_cqe_fields*v){(void)c;if(s==fail_step&&fail_stage==2)return -7;*o=1;*v=(struct n71_s3e_admin_cqe_fields){1,s+1,1,s+1};if(s==fail_step&&fail_stage==3)v->sq_head=99;return 0;}
static int ack(void*c,unsigned s){(void)c;assert(acked==s);if(s==fail_step&&fail_stage==4)return -7;acked++;return 0;}
static int data(void*c,unsigned s){(void)c;assert(arrived==s);if(s==fail_step&&fail_stage==5)return -7;arrived++;return 0;}
static int snap(void*c,unsigned s){(void)c;assert(snapshots==s);if(s==fail_step&&fail_stage==6)return -7;snapshots++;return 0;}
static int stable(void*c,unsigned n){(void)c;if(n-1==fail_step&&fail_stage==7)return -7;checks++;return 0;}
static int compare(void*c){(void)c;return fail_stage==8?-7:0;}
int main(void){unsigned i,j,status;unsigned char b[64],copy[64];struct n71_read_series_result r;struct n71_read_series_ops ops={qualified,submit,cq,ack,data,snap,stable,compare};
 assert(N71_READ_SERIES_COUNT==11U&&N71_READ_CPU_BYTES==16384U&&!N71_QUEUE_WRAP_PLAN);
 assert(n71_object_io_plan_valid(4000));assert(!n71_object_io_plan_valid(4001));
 for(i=0;i<11;i++){
  assert(n71_read_payload_bytes(i)==4096);assert(!n71_read_pair_command(b,i,&L,15625000,4096,32,4000));
  for(j=0;j<64;j++){memcpy(copy,b,64);copy[j]^=1;assert(!n71_read_pair_command_valid(copy,i,&L,15625000,4096,32,4000));}
  for(status=0;status<65536;status++){struct n71_s3e_admin_cqe_fields c={status,i+1,1,i+1};assert(n71_read_series_cqe_valid(status,&c,i)==(status==1));}
 }
 for(fail_step=0;fail_step<11;fail_step++)for(fail_stage=0;fail_stage<9;fail_stage++){
  submitted=acked=arrived=snapshots=checks=0;assert(n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,4000));assert(submitted<=fail_step+1||fail_stage==8);assert(acked<=submitted&&arrived<=acked&&snapshots<=arrived);
 }
 fail_step=fail_stage=999;submitted=acked=arrived=snapshots=checks=0;assert(!n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,4000));assert(r.accepted==11&&r.snapshotted==11&&r.stability_checks==12);
 assert(n71_cq_wrap_mode_valid(1,1,1,1,4000,0,0,0));assert(!n71_cq_wrap_mode_valid(0,1,1,1,4000,0,0,0));return 0;}
'''
STAGE=COMMON+r'''
static unsigned char table[16384],saved[16384],sgl[11][16384];static unsigned char*p[11];static struct n71_read_series_frames f;
int main(void){unsigned i,j;memset(table,0x3c,sizeof(table));memset(table+128,0,11*128);n71_ro_le32(table,0x200);n71_ro_le32(table+4,1);n71_ro_le32(table+8,0x1111);n71_ro_le64(table+16,0x700000);
 for(i=0;i<11;i++){f.data[i]=0x1000000ULL+i*0x20000ULL;f.sgl[i]=0x3000000ULL+i*0x4000ULL;p[i]=sgl[i];}memcpy(saved,table,sizeof(table));
 assert(!n71_read_series_stage(table,p,&f,0,0));assert(!memcmp(table,saved,128));assert(!memcmp(table+12*128,saved+12*128,sizeof(table)-12*128));
 for(i=0;i<11;i++){assert(n71_ro_get_le32(table+(i+1)*128+4)==1);assert(n71_ro_get_le32(sgl[i])==(f.data[i]>>12));for(j=4;j<16384;j++)assert(!sgl[i][j]);}
 return 0;}
'''
BIO=COMMON+r'''
int main(void){unsigned i;struct n71_ro_block_flow f={.active=1};for(i=0;i<11;i++){struct n71_ro_block_request r={.sector=8ULL*n71_read_pair_lba(4000,i),.is_read=1,.bytes=4096,.segments=1,.trusted_bio=1,.trusted_page=1},bad=r;bad.bytes=16384;assert(n71_ro_block_pair_admit(&f,&bad,4000));bad=r;bad.is_read=0;assert(n71_ro_block_pair_admit(&f,&bad,4000));bad=r;bad.sector+=8;assert(n71_ro_block_pair_admit(&f,&bad,4000));assert(f.admitted==i);assert(!n71_ro_block_pair_admit(&f,&r,4000));assert(!n71_ro_block_deliver(&f,i));assert(n71_ro_probe_request_valid(1,0,i,4000,4096ULL*n71_read_pair_lba(4000,i),4096));}n71_ro_block_close(&f,0);assert(n71_ro_block_flow_complete(&f));assert(!n71_ro_probe_request_valid(1,0,11,4000,0,4096));return 0;}
'''
RUNTIME_MAIN=r'''
static unsigned char data[11][16384],snapshots[11][16384];
static void setup(void){unsigned i,j;memset(&n71_read_series_memory,0,sizeof(n71_read_series_memory));memset(snapshots,0,sizeof(snapshots));for(i=0;i<11;i++){
 n71_read_series_memory.page[2*i]=data[i];n71_read_series_memory.page[22+i]=snapshots[i];n71_read_series_memory.seed[i]=100+i;n71_read_series_memory.valid[i]=n71_read_series_memory.acked[i]=true;
 for(j=0;j<16384/8;j++){n71_ro_le64(data[i]+8*j,n71_lba0_mark_word(100+i,j));}
 for(j=0;j<4096;j++)data[i][j]=(unsigned char)(i*19+j*7);
 assert(!n71_read_series_wait_data(0,i));assert(!n71_read_series_snapshot(0,i));assert(!n71_read_series_stable(0,i+1));
 }}
int main(void){setup();assert(!n71_read_series_compare(0));assert(n71_descriptor_scan_coverage_complete);assert(!n71_read_series_memory.lba0_equal&&!n71_read_series_memory.lba1_equal);
 data[10][4096]^=1;assert(n71_read_series_stable(0,11)==-EUCLEAN);setup();n71_read_series_memory.snapshot_valid[10]=false;assert(n71_read_series_compare(0)==-EUCLEAN);return 0;}
'''
class ObjectTransportTests(unittest.TestCase):
 def run_c(self,code):return mb.MultiBlockTests.compile_run(self,code)
 def test_all_command_bytes_cqe_statuses_and_fault_stages(self):self.run_c(WIRE)
 def test_all_fresh_tag_staging_and_other_slot_preservation(self):self.run_c(STAGE)
 def test_trusted_bios_and_private_probe_exact_plan_admission(self):self.run_c(BIO)
 def test_actual_snapshot_guards_and_complete_copies_without_pair_comparison(self):
  text=(ROOT/'experimental/port0/n71_s3e_read_series_runtime.h').read_text();a=text.index('static struct {');b=text.index('} n71_read_series_memory;',a)+len('} n71_read_series_memory;');state=text[a:b];a=text.index('static int n71_read_series_wait_data');b=text.index('static int n71_read_series_completed_safely',a)
  prelude=mb.RUNTIME_PRELUDE.replace(mb.COMMON,COMMON,1).replace('n==32768','n==16384')+'\nstatic bool n71_descriptor_scan_coverage_complete;\n'
  self.run_c(prelude+state+'\n'+text[a:b]+RUNTIME_MAIN)
 def test_mixed_over_budget_duplicate_and_out_of_bounds_plans_refuse(self):
  for code in ['#define N71_CQ_WRAP_PLAN 1\n'+COMMON,COMMON.replace('N71_OBJECT_COUNT 11U','N71_OBJECT_COUNT 16U')]:
   with tempfile.TemporaryDirectory() as d:
    p=Path(d);(p/'x.c').write_text(code+'int main(void){return 0;}');q=subprocess.run(['cc','-std=c11','-I',str(ROOT),'-c',str(p/'x.c'),'-o',str(p/'x.o')],capture_output=True);self.assertNotEqual(q.returncode,0)
  for code in [COMMON.replace(',32,100}',',32,32}'),COMMON.replace(',32,100}',',32,1000}')]:
   self.run_c(code+'int main(void){assert(!n71_object_io_plan_valid(4000));return 0;}')
if __name__=='__main__':unittest.main()
