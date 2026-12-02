"""Run the actual full-scan helper with mocked syscalls and synthetic RAM data."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
import test_n71_apfs_checkpoint_scan as fixtures
ROOT=Path(__file__).resolve().parents[1]
SOURCE=r'''
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <sys/sysmacros.h>
#include <linux/magic.h>
#include <unistd.h>
static unsigned char fixture[17*4096];static unsigned real_reads,negative_reads,metadata_writes,metadata_unlinks;static int failure=-1;static const char*mode="success";static void*allocated;static size_t allocated_bytes;
static uid_t fake_geteuid(void){return 0;}
static int fake_setrlimit(int r,const struct rlimit*p){(void)r;(void)p;return 0;}
static int fake_prctl(int op,...){(void)op;return 0;}
static int fake_statfs(const char*p,struct statfs*s){assert(!strcmp(p,"/dev")||!strcmp(p,"/run"));memset(s,0,sizeof(*s));s->f_type=!strcmp(mode,"noram")?0xef53:TMPFS_MAGIC;return 0;}
static int fake_lstat(const char*p,struct stat*s){if((!strcmp(mode,"existing-node")&&strstr(p,"/dev/"))||(!strcmp(mode,"existing-refs")&&strstr(p,"/run/"))){memset(s,0,sizeof(*s));s->st_mode=S_IFLNK;return 0;}errno=ENOENT;return -1;}
static FILE*fake_fopen(const char*p,const char*m){static char devices[]="Character devices:\n240 n71nand_probe\n";assert(!strcmp(p,"/proc/devices"));return fmemopen(devices,strlen(devices),m);}
static int fake_mknod(const char*p,mode_t m,dev_t d){assert(!strcmp(p,"/dev/n71nand-probe")&&S_ISCHR(m)&&major(d)==240);return 0;}
static int fake_open(const char*p,int flags,...){
 if(!strcmp(p,"/dev/n71nand-probe")){if((flags&O_ACCMODE)==O_RDWR){if(!strcmp(mode,"write-open"))return 41;errno=EACCES;return -1;}assert((flags&O_ACCMODE)==O_RDONLY);return 41;}
 assert(!strcmp(p,"/run/n71-apfs-scan-refs-PRIVATE.bin"));assert((flags&(O_CREAT|O_EXCL|O_NOFOLLOW))==(O_CREAT|O_EXCL|O_NOFOLLOW));return 42;
}
static int fake_fstat(int fd,struct stat*s){memset(s,0,sizeof(*s));s->st_mode=(fd==41?S_IFCHR:S_IFREG)|0600;s->st_rdev=makedev(240,0);return 0;}
static ssize_t fake_pread(int fd,void*out,size_t bytes,off_t offset){unsigned step;unsigned long long lba;assert(fd==41);
 if(negative_reads<2){if(!negative_reads)assert(bytes==1&&offset==42LL*4096);else assert(bytes==16384&&offset==58LL*4096);negative_reads++;errno=EINVAL;return -1;}
 step=real_reads++;assert(step<5);lba=step?58ULL+4ULL*(step-1):42ULL;assert(offset==(off_t)(lba*4096));assert(bytes==(step?16384U:4096U));
 if((int)step==failure){if(!strcmp(mode,"short"))return (ssize_t)bytes-1;errno=EIO;return -1;}
 memcpy(out,fixture+(step?4096U+4096U*(size_t)(lba-58ULL):0U),bytes);return (ssize_t)bytes;
}
static ssize_t fake_write(int fd,const void*p,size_t n){const unsigned char*b=p;unsigned i;assert(fd==42&&n==184);assert(!memcmp(b,"N71RFX1",7));for(i=168;i<184;i++)assert(!b[i]);metadata_writes++;return !strcmp(mode,"metadata-write")?(ssize_t)n-1:(ssize_t)n;}
static int fake_close(int fd){assert(fd==41||fd==42);return 0;}
static int fake_unlink(const char*p){if(strstr(p,"/run/"))metadata_unlinks++;return 0;}
static void*fake_calloc(size_t n,size_t bytes){allocated=calloc(n,bytes);allocated_bytes=n*bytes;return allocated;}
static void fake_free(void*p){size_t i;assert(p==allocated);for(i=0;i<allocated_bytes;i++)assert(!((unsigned char*)p)[i]);free(p);}
#define geteuid fake_geteuid
#define setrlimit fake_setrlimit
#define prctl fake_prctl
#define statfs(...) fake_statfs(__VA_ARGS__)
#define lstat fake_lstat
#define fopen fake_fopen
#define mknod fake_mknod
#define open fake_open
#define fstat fake_fstat
#define pread fake_pread
#define write fake_write
#define close fake_close
#define unlink fake_unlink
#define calloc fake_calloc
#define free fake_free
#define main helper_main
#include "experimental/storage/n71-nand-descriptor-scan-probe.c"
#undef main
#undef fopen
int main(int argc,char**argv){char*a[]={"probe","--descriptor-scan","42","2089","16","16",0};FILE*f;int rc;assert(argc==4);mode=argv[2];failure=atoi(argv[3]);f=fopen(argv[1],"rb");assert(f&&fread(fixture,1,sizeof(fixture),f)==sizeof(fixture));fclose(f);
 if(!strcmp(mode,"bad-data"))fixture[4096+4096+72]^=1;
 rc=helper_main(6,a);
 if(!strcmp(mode,"success")){assert(rc==0&&real_reads==5&&negative_reads==2&&metadata_writes==1);}
 else if(!strcmp(mode,"fail")||!strcmp(mode,"short")){assert(rc==1&&real_reads==(unsigned)failure+1&&metadata_writes==0);}
 else if(!strcmp(mode,"noram")||!strcmp(mode,"existing-node")||!strcmp(mode,"existing-refs")){assert(rc==2&&real_reads==0&&negative_reads==0);}
 else if(!strcmp(mode,"write-open")){assert(rc==1&&real_reads==0&&negative_reads==0);}
 else if(!strcmp(mode,"metadata-write")){assert(rc==1&&real_reads==5&&metadata_writes==1&&metadata_unlinks==1);}
 else if(!strcmp(mode,"bad-data")){assert(rc==1&&real_reads==5&&metadata_writes==0);}
 else assert(0);
 return 0;
}
'''
class HelperTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();p=Path(cls.tmp.name);cls.base=p;(p/'helper.c').write_text(SOURCE)
  q=subprocess.run([os.environ.get('CC','cc'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT),str(p/'helper.c'),'-o',str(p/'helper')],capture_output=True,text=True)
  if q.returncode:raise RuntimeError(q.stderr)
  a=fixtures.anchor();ring=[bytearray(4096) for _ in range(16)];fixtures.group(a,ring,0,20);(p/'fixture.bin').write_bytes(bytes(a)+b''.join(ring))
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def call(self,mode='success',failure=-1):
  p=subprocess.run([str(self.base/'helper'),str(self.base/'fixture.bin'),mode,str(failure)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);return p
 def test_actual_helper_complete_area_and_private_metadata_only(self):
  p=self.call();self.assertIn('APFS_DESCRIPTOR_SCAN_PASS reads=5 full_area_coverage=1 same_epoch_anchor=1 same_container_uuid=1 newest_descriptor_complete=1',p.stdout)
  for forbidden in ['NXSB','512','513','checksum=','UUID=','xid=','hash=']:self.assertNotIn(forbidden,p.stdout)
 def test_each_failed_read_stops_without_retry(self):
  for i in range(5):
   with self.subTest(i=i):p=self.call('fail',i);self.assertIn('PREAD_FAILED_NO_RETRY',p.stderr);self.assertNotIn('SCAN_PASS',p.stdout)
 def test_each_short_read_stops_without_retry(self):
  for i in range(5):
   with self.subTest(i=i):self.assertIn('PREAD_FAILED_NO_RETRY',self.call('short',i).stderr)
 def test_non_ram_and_existing_or_symlink_paths_refuse_before_reads(self):
  for mode in ['noram','existing-node','existing-refs']:
   with self.subTest(mode=mode):self.assertNotIn('SCAN_PASS',self.call(mode).stdout)
 def test_unexpected_write_open_stops_before_reads(self):self.assertIn('WRITE_OPEN_UNEXPECTEDLY_ACCEPTED',self.call('write-open').stderr)
 def test_bad_descriptor_data_never_publishes_metadata_or_success(self):self.assertIn('DESCRIPTOR_GROUP_SELECTION_FAILED',self.call('bad-data').stderr)
 def test_metadata_short_write_is_removed_and_never_reports_success(self):self.assertIn('PRIVATE_REFERENCES_SAVE_FAILED',self.call('metadata-write').stderr)
if __name__=='__main__':unittest.main()
