"""Actual scan transport wire/staging/runtime on CPU fixtures; no hardware."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_n71_multiblock as mb
ROOT=Path(__file__).resolve().parents[1]
COMMON=r'''
#define N71_DESCRIPTOR_SCAN_PLAN 1
#define N71_SCAN_DESCRIPTOR_BLOCKS 256U
#define N71_SCAN_DESCRIPTOR_REL 16U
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
static struct n71_s3e_ro_io_layout L={0x80010000ULL,0x80011000ULL,0x80012000ULL,0x80013000ULL,0x40800000ULL};
static int qualified(void*c,unsigned s){(void)c;assert(s==submitted);return !(s==fail_step&&fail_stage==0);}
static int submit(void*c,unsigned s,const unsigned char*b){(void)c;assert(s==submitted);assert(b[0]==2&&b[1]==32&&n71_ro_get_le32(b+4)==1);assert(n71_ro_get_le64(b+40)==(s?58ULL+4ULL*(s-1):42ULL));assert(n71_ro_get_le32(b+48)==(s?3U:0U));assert(n71_ro_get_le64(b+24)==(0x40000000ULL|((uint64_t)(s+1)<<23)));if(s==fail_step&&fail_stage==1)return -7;submitted++;return 0;}
static int cq(void*c,unsigned s,unsigned*o,struct n71_s3e_admin_cqe_fields*v){(void)c;if(s==fail_step&&fail_stage==2)return -7;*o=1U^((s/16U)&1U);*v=(struct n71_s3e_admin_cqe_fields){*o,s+1,1,(s+1)%16};if(s==fail_step&&fail_stage==3)v->sq_head=99;return 0;}
static int ack(void*c,unsigned s){(void)c;assert(acked==s);if(s==fail_step&&fail_stage==4)return -7;acked++;return 0;}
static int data(void*c,unsigned s){(void)c;assert(arrived==s);if(s==fail_step&&fail_stage==5)return -7;arrived++;return 0;}
static int snap(void*c,unsigned s){(void)c;assert(snapshots==s);if(s==fail_step&&fail_stage==6)return -7;snapshots++;return 0;}
static int stable(void*c,unsigned n){(void)c;if(n-1==fail_step&&fail_stage==7)return -7;checks++;return 0;}
static int compare(void*c){(void)c;return fail_stage==8?-7:0;}
int main(void){unsigned i,j,status;unsigned char b[64],copy[64];struct n71_read_series_result r;struct n71_read_series_ops ops={qualified,submit,cq,ack,data,snap,stable,compare};
 assert(N71_READ_SERIES_COUNT==65U);
 for(i=0;i<65;i++){
  assert(n71_read_payload_bytes(i)==(i?16384U:4096U));assert(!n71_read_pair_command(b,i,&L,15625000,4096,32,42));
  assert(b[2]==i+1&&b[3]==0&&b[48]==(i?3:0)&&b[49]==0);
  for(j=0;j<64;j++){memcpy(copy,b,64);copy[j]^=1;assert(!n71_read_pair_command_valid(copy,i,&L,15625000,4096,32,42));}
  for(status=0;status<65536;status++){struct n71_s3e_admin_cqe_fields c={status,i+1,1,(i+1)%16};assert(n71_read_series_cqe_valid(status,&c,i)==(status==(1U^((i/16U)&1U))));}
 }
 for(fail_step=0;fail_step<65;fail_step++)for(fail_stage=0;fail_stage<9;fail_stage++){
  submitted=acked=arrived=snapshots=checks=0;assert(n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,42));assert(submitted<=fail_step+1||fail_stage==8);assert(acked<=submitted&&arrived<=acked&&snapshots<=arrived);
 }
 fail_step=fail_stage=999;submitted=acked=arrived=snapshots=checks=0;assert(!n71_read_pair_core(&ops,0,&L,15625000,4096,32,&r,42));assert(r.accepted==65&&r.snapshotted==65&&r.stability_checks==66);
 assert(n71_descriptor_scan_mode_valid(1,1,1,1,42,0,0,0));assert(!n71_descriptor_scan_mode_valid(0,1,1,1,42,0,0,0));assert(!n71_descriptor_scan_mode_valid(1,1,1,1,0,0,0,0));return 0;}
'''
STAGE=COMMON+r'''
static unsigned char table[16384],saved[16384],sgl[65][16384];static unsigned char*p[65];static struct n71_read_series_frames f;
int main(void){unsigned i,j;memset(table,0x3c,sizeof(table));memset(table+128,0,65*128);n71_ro_le32(table,0x200);n71_ro_le32(table+4,1);n71_ro_le32(table+8,0x1111);n71_ro_le64(table+16,0x700000);
 for(i=0;i<65;i++){f.data[i]=0x1000000ULL+i*0x20000ULL;f.sgl[i]=0x3000000ULL+i*0x4000ULL;p[i]=sgl[i];}memcpy(saved,table,sizeof(table));
 assert(!n71_read_series_stage(table,p,&f,0,0));assert(!memcmp(table,saved,128));assert(!memcmp(table+66*128,saved+66*128,sizeof(table)-66*128));
 for(i=0;i<65;i++){unsigned n=i?4:1;assert(n71_ro_get_le32(table+(i+1)*128+4)==n);for(j=0;j<n;j++)assert(n71_ro_get_le32(sgl[i]+j*4)==(f.data[i]>>12)+j);for(j=n*4;j<16384;j++)assert(!sgl[i][j]);}
 assert(n71_read_allocation_bytes(0)==32768);assert(n71_read_allocation_bytes(1)==16384);assert(n71_read_allocation_bytes(130)==32768);return 0;}
'''
BIO=COMMON+r'''
int main(void){unsigned i;struct n71_ro_block_flow f={.active=1};for(i=0;i<65;i++){struct n71_ro_block_request r={.sector=8ULL*n71_read_pair_lba(42,i),.is_read=1,.bytes=n71_read_payload_bytes(i),.segments=1,.trusted_bio=1,.trusted_page=1},bad=r;bad.bytes=i?4096:16384;assert(n71_ro_block_pair_admit(&f,&bad,42));bad=r;bad.is_read=0;assert(n71_ro_block_pair_admit(&f,&bad,42));bad=r;bad.sector+=8;assert(n71_ro_block_pair_admit(&f,&bad,42));assert(f.admitted==i);assert(!n71_ro_block_pair_admit(&f,&r,42));assert(!n71_ro_block_deliver(&f,i));}n71_ro_block_close(&f,0);assert(n71_ro_block_flow_complete(&f));return 0;}
'''
RUNTIME_MAIN=r'''
static unsigned char data[65][32768],snapshots[65][32768];
static void setup(void){unsigned i,j;memset(&n71_read_series_memory,0,sizeof(n71_read_series_memory));memset(snapshots,0,sizeof(snapshots));for(i=0;i<65;i++){
 n71_read_series_memory.page[2*i]=data[i];n71_read_series_memory.page[130+i]=snapshots[i];n71_read_series_memory.seed[i]=100+i;n71_read_series_memory.valid[i]=n71_read_series_memory.acked[i]=true;
 n71_multiblock_mark(data[i],100+i);for(j=0;j<n71_read_payload_bytes(i);j++)data[i][j]=(unsigned char)(i*19+j*7);
 assert(!n71_read_series_wait_data(0,i));assert(!n71_read_series_snapshot(0,i));assert(!n71_read_series_stable(0,i+1));
 }}
int main(void){setup();assert(!n71_read_series_compare(0));assert(n71_descriptor_scan_coverage_complete);assert(!n71_read_series_memory.lba0_equal&&!n71_read_series_memory.lba1_equal);
 data[64][16384]^=1;assert(n71_read_series_stable(0,65)==-EUCLEAN);setup();n71_read_series_memory.snapshot_valid[64]=false;assert(n71_read_series_compare(0)==-EUCLEAN);return 0;}
'''
class TransportTests(unittest.TestCase):
 def run_c(self,code):return mb.MultiBlockTests.compile_run(self,code)
 def test_actual_wire_65_commands_all_statuses_all_bytes_and_failures(self):self.run_c(WIRE)
 def test_actual_65_tag_staging_and_full_allocation_sizes(self):self.run_c(STAGE)
 def test_actual_65_bio_admission_rejects_write_size_order(self):self.run_c(BIO)
 def test_actual_runtime_full_copies_guards_and_coverage_no_false_pair_claim(self):
  text=(ROOT/'experimental/port0/n71_s3e_read_series_runtime.h').read_text();a=text.index('static struct {');b=text.index('} n71_read_series_memory;',a)+len('} n71_read_series_memory;');state=text[a:b];a=text.index('static int n71_read_series_wait_data');b=text.index('static int n71_read_series_completed_safely',a)
  prelude=mb.RUNTIME_PRELUDE.replace(mb.COMMON,COMMON,1)+'\nstatic bool n71_descriptor_scan_coverage_complete;\nstruct nvme_completion {uint64_t result;uint16_t sq_head,sq_id,command_id,status;};\n'
  self.run_c(prelude+state+'\n'+text[a:b]+RUNTIME_MAIN)
 def test_compile_refuses_mixed_plans_and_over_budget(self):
  for code in ['#define N71_MULTIBLOCK_PLAN 1\n'+COMMON,COMMON.replace('256U','503U')]:
   with tempfile.TemporaryDirectory() as d:
    p=Path(d);(p/'x.c').write_text(code+'int main(void){return 0;}');q=subprocess.run(['cc','-std=c11','-I',str(ROOT),'-c',str(p/'x.c'),'-o',str(p/'x.o')],capture_output=True);self.assertNotEqual(q.returncode,0)
if __name__=='__main__':unittest.main()
