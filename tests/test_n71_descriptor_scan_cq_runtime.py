"""Exercise the actual queue runtime through four wraps, with finite CPU fixtures."""
from pathlib import Path
import unittest
import test_n71_cq_wrap as prior
ROOT=Path(__file__).resolve().parents[1]
PREFIX=prior.RUNTIME_PREFIX.replace('#define N71_CQ_WRAP_PLAN 1','#define N71_DESCRIPTOR_SCAN_PLAN 1\n#define N71_SCAN_DESCRIPTOR_BLOCKS 256U\n#define N71_SCAN_DESCRIPTOR_REL 16U',1).replace('[17]','[65]').replace('return 4001;','return 42;')
START=PREFIX.index('static void publish(')
PREFIX=PREFIX[:START]+r'''
static void publish(unsigned i){unsigned slot=i%16,phase=1U^((i/16U)&1U),head=(i+1)%16;cq[slot]=(struct nvme_completion){0x1234ULL+i,head,1,i+1,phase};}
static void n71_admin_write(unsigned reg,unsigned value){if(reg==0x1008){sq_writes++;last_sq=value;pending_step=n71_read_series_memory.issued-1;assert(value==(pending_step+1)%16);if(pending_step<16)publish(pending_step);}else{assert(reg==0x100c);cq_writes++;last_cq=value;}}
static void usleep_range(unsigned a,unsigned b){(void)a;(void)b;if(publish_on_sleep){publish(pending_step);publish_on_sleep=0;}}
'''
MAIN=r'''
static void reset(void){memset(sq,0,sizeof(sq));memset(cq,0,sizeof(cq));memset(&n71_read_series_memory,0,sizeof(n71_read_series_memory));n71_read_series_memory.prepared=true;sq_writes=cq_writes=publish_on_sleep=0;csts=1;}
static void run_prefix(unsigned count){unsigned i;for(i=0;i<count;i++){unsigned char command[64];unsigned status;struct n71_s3e_admin_cqe_fields v;assert(!n71_read_pair_command(command,i,&n71_io_layout,15625000,4096,32,42));assert(!n71_read_series_submit(0,i,command));if(i>=16){assert(cq[i%16].command_id==i-15);publish_on_sleep=1;}assert(!n71_read_series_wait_cqe(0,i,&status,&v));assert(n71_read_series_cqe_valid(status,&v,i));assert(!n71_read_series_ack(0,i));n71_read_series_memory.data_arrived[i]=n71_read_series_memory.guard_ok[i]=n71_read_series_memory.snapshot_valid[i]=true;n71_read_series_memory.completed=i+1;}}
int main(void){unsigned i,f;reset();run_prefix(65);assert(sq_writes==65&&cq_writes==65&&last_sq==1&&last_cq==1);assert(n71_read_series_memory.sq_wraps==4&&n71_read_series_memory.cq_wraps==4&&n71_read_series_memory.reused_slot_checks==49);assert(cq[0].command_id==65&&cq[0].status==1);
 for(i=16;i<65;i++)for(f=0;f<6;f++){unsigned char command[64];unsigned before;reset();run_prefix(i);if(f==0)cq[i%16].result^=1;if(f==1)sq[(i%16)*64+23]^=1;if(f==2)n71_read_series_memory.snapshot_valid[i-16]=false;if(f==3)n71_read_series_memory.cqe[i-1].sq_head=99;if(f==4)n71_read_series_memory.data_arrived[i-16]=false;if(f==5)n71_read_series_memory.guard_ok[i-16]=false;assert(!n71_read_pair_command(command,i,&n71_io_layout,15625000,4096,32,42));before=sq_writes;assert(n71_read_series_submit(0,i,command)==-EPROTO);assert(sq_writes==before);}
 return 0;}
'''
class Tests(unittest.TestCase):
 def test_actual_queue_runtime_four_wraps_and_every_reused_slot_preimage(self):
  s=(ROOT/'experimental/port0/n71_s3e_read_series_runtime.h').read_text();a=s.index('static int n71_read_series_running');b=s.index('static int n71_read_series_wait_data',a)
  prior.CQWrapTests.compile_run(self,PREFIX+s[a:b]+MAIN)
if __name__=='__main__':unittest.main()
