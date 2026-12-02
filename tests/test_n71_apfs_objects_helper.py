# SPDX-License-Identifier: MIT
"""Execute the real ARM reader source on synthetic CPU fixtures and mocked I/O."""
from pathlib import Path
import tempfile,subprocess,unittest
import test_n71_apfs_objects as obj
ROOT=Path(__file__).resolve().parents[1]
PREFIX=r'''
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <unistd.h>
#include <sys/prctl.h>
#include <time.h>
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <sys/resource.h>
#include <sys/sysmacros.h>
#include <linux/magic.h>
#include "experimental/storage/n71-apfs-object-core.h"
static unsigned char metadata[4168],next_metadata[928];
static unsigned metadata_bytes,reads,rejected,created,removed,next_writes;
static int fail_at,short_at,bad_plan,fail_save;
static const unsigned positions[]={4000,4001,4002,4020,4022,4024,4026,4028,4030,4032,4100};
static unsigned fake_geteuid(void){return 0;}
static int fake_setrlimit(int resource,const struct rlimit *lim){(void)resource;(void)lim;return 0;}
static int fake_prctl(int option,...){(void)option;return 0;}
static int fake_statfs(const char*p,struct statfs*s){(void)p;memset(s,0,sizeof(*s));s->f_type=TMPFS_MAGIC;return 0;}
static int fake_lstat(const char*p,struct stat*s){(void)p;(void)s;errno=ENOENT;return -1;}
static int fake_open(const char*p,int flags,...){
 if(!strcmp(p,"/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin"))return 10;
 if(!strcmp(p,"/run/n71-apfs-object-next-PRIVATE.bin"))return 12;
 assert(!strcmp(p,"/dev/n71nand-probe"));
 if((flags&O_ACCMODE)==O_RDWR){errno=EACCES;return -1;}
 return 11;
}
static int fake_fstat(int fd,struct stat*s){
 memset(s,0,sizeof(*s));s->st_nlink=1;
 if(fd==10){s->st_mode=S_IFREG|(bad_plan?0644:0600);s->st_size=metadata_bytes;}
 else if(fd==11){s->st_mode=S_IFCHR|0600;s->st_rdev=makedev(240,0);}
 else {assert(fd==12);s->st_mode=S_IFREG|0600;}
 return 0;
}
static ssize_t fake_read(int fd,void*p,size_t n){assert(fd==10&&n==metadata_bytes);memcpy(p,metadata,n);return n;}
static ssize_t fake_write(int fd,const void*p,size_t n){assert(fd==12&&n==928);next_writes++;if(fail_save){errno=EIO;return -1;}memcpy(next_metadata,p,n);return n;}
static int fake_close(int fd){assert(fd>=10&&fd<=12);return 0;}
static int fake_mknod(const char*p,mode_t mode,dev_t dev){(void)p;assert(mode==(S_IFCHR|0600)&&dev==makedev(240,0));created++;return 0;}
static int fake_unlink(const char*p){(void)p;removed++;return 0;}
static FILE *fake_fopen(const char*p,const char*mode){static char text[]="240 n71nand_probe\n";assert(!strcmp(p,"/proc/devices")&&!strcmp(mode,"r"));return fmemopen(text,sizeof(text)-1,"r");}
'''
IO=r'''
static ssize_t fake_pread(int fd,void *out,size_t bytes,off_t offset){
 assert(fd==11);
 if(bytes!=4096||offset!=(off_t)(4096ULL*positions[reads])){rejected++;errno=EINVAL;return -1;}
 reads++;
 if(fail_at==(int)reads){errno=EIO;return -1;}
 if(short_at==(int)reads)return 2048;
 memcpy(out,blocks[reads-1],4096);return 4096;
}
#define geteuid fake_geteuid
#define setrlimit fake_setrlimit
#define prctl fake_prctl
#define statfs(...) fake_statfs(__VA_ARGS__)
#define lstat fake_lstat
#define open fake_open
#define fstat fake_fstat
#define read fake_read
#define write fake_write
#define close fake_close
#define mknod fake_mknod
#define unlink fake_unlink
#define fopen fake_fopen
#define pread fake_pread
#define main helper_main
#include "experimental/storage/n71-nand-apfs-objects-probe.c"
#undef main
static void reset(void){
 reads=rejected=created=removed=next_writes=0;fail_at=short_at=bad_plan=fail_save=0;
 memset(next_metadata,0,sizeof(next_metadata));
 assert(!n71_obj_plan_from_pair(blocks[0],blocks[1],blocks[2],1000,1,metadata,sizeof(metadata),&metadata_bytes));
}
'''
class ObjectHelperTests(unittest.TestCase):
 def run_c(self,main):
  blocks=obj.fixture()
  arrays='static unsigned char blocks[11][4096]={'+','.join('{'+','.join(str(v) for v in b)+'}' for b in blocks)+'};\n'
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);(d/'case.c').write_text(PREFIX+arrays+IO+main)
   q=subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT),str(d/'case.c'),'-o',str(d/'case')],capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)
   q=subprocess.run([str(d/'case')],capture_output=True,text=True,timeout=10);self.assertEqual(q.returncode,0,q.stderr);return q
 def test_real_helper_exact_eleven_reads_typed_export_and_every_failed_short_read(self):
  q=self.run_c(r'''
int main(void){unsigned i;char *a[]={"probe","--objects","4000","4999","/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin",0};
 reset();assert(helper_main(5,a)==0);assert(reads==11&&rejected==2&&created==1&&removed==1&&next_writes==1);
 assert(!memcmp(next_metadata,"N71TREE1",8));assert(n71_layout_le64(next_metadata+64)==101);assert(n71_layout_le32(next_metadata+104)==2);
 for(i=1;i<=11;i++){
  reset();fail_at=(int)i;assert(helper_main(5,a)==1);assert(reads==i&&created==1&&removed==1&&next_writes==0);
  reset();short_at=(int)i;assert(helper_main(5,a)==1);assert(reads==i&&created==1&&removed==1&&next_writes==0);
 }
 return 0;}
''')
  self.assertEqual(q.stdout.count('APFS_OBJECTS_PASS '),1)
  for forbidden in [str(obj.TX),'1024','1025','1026','1027','1028','1029','1030','UUID=','xid=','checksum_value=','paddr=']:
   self.assertNotIn(forbidden,q.stdout)
 def test_binding_invalid_object_and_metadata_write_fail_stop_without_retry(self):
  q=self.run_c(r'''
int main(void){char *a[]={"probe","--objects","4000","4999","/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin",0};unsigned char saved;
 reset();metadata[8]^=1;assert(helper_main(5,a)==1);assert(reads==3&&next_writes==0&&removed==1);
 reset();saved=blocks[3][500];blocks[3][500]^=1;assert(helper_main(5,a)==1);assert(reads==11&&next_writes==0&&removed==1);blocks[3][500]=saved;
 reset();fail_save=1;assert(helper_main(5,a)==1);assert(reads==11&&next_writes==1&&removed==2);
 reset();bad_plan=1;assert(helper_main(5,a)==1);assert(reads==0&&created==0);
 return 0;}
''')
  self.assertNotIn('APFS_OBJECTS_PASS ',q.stdout)
 def test_strict_arguments_reject_before_probe_or_nand(self):
  self.run_c(r'''
int main(void){unsigned i;char *a[]={"probe","--objects","4000","4999","/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin",0};
 const char *bad[]={"","-1","+1"," 4000","4000x","18446744073709551616","0","5"};
 for(i=0;i<sizeof(bad)/sizeof(bad[0]);i++){reset();a[2]=(char *)bad[i];assert(helper_main(5,a)==2);assert(reads==0&&created==0);}
 a[2]="4000";a[3]="15625000";assert(helper_main(5,a)==2);a[3]="4999";a[4]="/tmp/other";assert(helper_main(5,a)==2);return 0;}
''')
if __name__=='__main__':unittest.main()
