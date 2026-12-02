/* SPDX-License-Identifier: MIT */
/* One bounded block-zero/whole-descriptor scan; never a general block opener.
 * Data stays in private RAM. Only parsed next-read metadata has a RAM file. */
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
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
static unsigned probe_major(void)
{
    unsigned n=0;char name[64],line[160];FILE *f=fopen("/proc/devices","r");
    if(!f)return 0;
    while(fgets(line,sizeof(line),f))if(sscanf(line,"%u %63s",&n,name)==2 && !strcmp(name,"n71nand_probe")){fclose(f);return n;}
    fclose(f);return 0;
}
static int parse_decimal(const char *s,unsigned long long *out)
{
    const char *p;char *end;unsigned long long n;
    if(!s || !*s || !out)return -1;
    for(p=s;*p;p++)if(*p<'0'||*p>'9')return -1;
    errno=0;n=strtoull(s,&end,10);if(errno||*end)return -1;*out=n;return 0;
}

#include "n71-apfs-checkpoint-scan-core.h"

static void put_private64(unsigned char *p,unsigned long long v)
{
 unsigned i;for(i=0;i<8;i++)p[i]=(unsigned char)(v>>(8U*i));
}
static int save_private_references(const unsigned char *anchor,
 unsigned long long first,unsigned long long last,const struct n71_apfs_scan_private *p)
{
 const char *path="/run/n71-apfs-scan-refs-PRIVATE.bin";
 unsigned char b[184]={0};struct stat st;struct statfs fs;int fd,rc=-1;
 unsigned i;unsigned long long values[]={first,last,p->xid,p->refs.container_blocks,
  p->refs.desc_base,p->refs.data_base,p->refs.omap_block,p->refs.spaceman_block,
  p->refs.reaper_block,p->refs.desc_blocks,p->refs.data_blocks,
  p->refs.spaceman_blocks,p->refs.reaper_blocks,p->selected_slot,
  p->descriptor_index,p->descriptor_length,p->data_index,p->data_length};
 if(statfs("/run",&fs)||(fs.f_type!=TMPFS_MAGIC&&fs.f_type!=RAMFS_MAGIC))return -1;
 memcpy(b,"N71RFX1",7);memcpy(b+8,anchor+72,16);
 for(i=0;i<sizeof(values)/sizeof(values[0]);i++)put_private64(b+24U+8U*i,values[i]);
 fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
 if(fd<0)goto done;
 if(!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==0&&(st.st_mode&0777)==0600&&
    write(fd,b,sizeof(b))==(ssize_t)sizeof(b))rc=0;
 if(close(fd))rc=-1;
 if(rc)unlink(path);
done:
 explicit_bzero(values,sizeof(values));explicit_bzero(b,sizeof(b));return rc;
}
int main(int argc,char **argv)
{
 const char *path="/dev/n71nand-probe";const char *refs="/run/n71-apfs-scan-refs-PRIVATE.bin";
 unsigned long long first,last,relative,blocks64;unsigned blocks,count,i,major=0;
 unsigned char *data=NULL;size_t bytes=0;struct stat st;struct statfs fs;
 struct n71_apfs_superblock_result anchor;struct n71_apfs_scan_result result;
 struct n71_apfs_scan_private selected;
 const struct rlimit no_core={0,0};struct timespec delay={0,100000000};
 int fd=-1,created=0,rc=1;
 memset(&anchor,0,sizeof(anchor));memset(&result,0,sizeof(result));memset(&selected,0,sizeof(selected));
 if(argc!=6||strcmp(argv[1],"--descriptor-scan")||parse_decimal(argv[2],&first)||
    parse_decimal(argv[3],&last)||parse_decimal(argv[4],&relative)||
    parse_decimal(argv[5],&blocks64)||blocks64>N71_SCAN_MAX_BLOCKS||
    !n71_scan_plan_valid(first,last,relative,(unsigned)blocks64)){
  fputs("DESCRIPTOR_SCAN_ARGUMENTS_REFUSED\n",stderr);return 2;
 }
 if(geteuid()!=0){fputs("ROOT_REQUIRED\n",stderr);return 2;}
 if(setrlimit(RLIMIT_CORE,&no_core)||prctl(PR_SET_DUMPABLE,0,0,0,0)){
  fputs("PRIVATE_MEMORY_GUARD_FAILED\n",stderr);return 2;
 }
 if(statfs("/dev",&fs)||(fs.f_type!=TMPFS_MAGIC&&fs.f_type!=RAMFS_MAGIC)||
    statfs("/run",&fs)||(fs.f_type!=TMPFS_MAGIC&&fs.f_type!=RAMFS_MAGIC)){
  fputs("RAM_DIRECTORIES_REQUIRED\n",stderr);return 2;
 }
 if(!lstat(path,&st)||errno!=ENOENT||!lstat(refs,&st)||errno!=ENOENT){
  fputs("EXISTING_OR_UNSAFE_NODE_REFUSED\n",stderr);return 2;
 }
 blocks=(unsigned)blocks64;count=n71_scan_request_count(blocks);bytes=4096U+4096U*(size_t)blocks;
 data=calloc(1,bytes);if(!data){fputs("PRIVATE_MEMORY_ALLOCATION_FAILED\n",stderr);goto done;}
 for(i=0;i<300;i++){major=probe_major();if(major)break;nanosleep(&delay,NULL);}
 if(!major){fputs("NO_ARMED_PROBE_WITHIN_WINDOW\n",stderr);goto done;}
 if(mknod(path,S_IFCHR|0600,makedev(major,0))){fputs("PRIVATE_NODE_CREATE_FAILED\n",stderr);goto done;}
 created=1;fd=open(path,O_RDWR|O_NOFOLLOW|O_CLOEXEC);
 if(fd>=0){fputs("WRITE_OPEN_UNEXPECTEDLY_ACCEPTED\n",stderr);goto done;}
 if(errno!=EACCES&&errno!=EPERM){fputs("WRITE_GATE_UNEXPECTED_ERROR\n",stderr);goto done;}
 fd=open(path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
 if(fd<0){fputs("PRIVATE_CHAR_OPEN_FAILED\n",stderr);goto done;}
 if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=major||minor(st.st_rdev)||
    st.st_uid||(st.st_mode&0777)!=0600){fputs("PRIVATE_CHAR_IDENTITY_FAILED\n",stderr);goto done;}
 if(pread(fd,data,1,(off_t)(first*4096ULL))!=-1||errno!=EINVAL){
  fputs("SIZE_REJECTION_FAILED\n",stderr);goto done;
 }
 if(pread(fd,data,4096U*n71_scan_extent_lbas(blocks,1),
     (off_t)((first+relative)*4096ULL))!=-1||errno!=EINVAL){
  fputs("SEQUENCE_REJECTION_FAILED\n",stderr);goto done;
 }
 for(i=0;i<count;i++){
  unsigned long long lba=n71_scan_request_lba(first,relative,blocks,i);
  size_t n=4096U*n71_scan_extent_lbas(blocks,i);
  unsigned char *target=i?data+4096U+4096U*(size_t)(lba-first-relative):data;
  if(pread(fd,target,n,(off_t)(lba*4096ULL))!=(ssize_t)n){
   fputs("PREAD_FAILED_NO_RETRY\n",stderr);goto done;
  }
 }
 if(n71_apfs_superblock_parse(data,4096U,last-first+1ULL,&anchor)||
    anchor.desc_base!=relative||anchor.desc_blocks!=blocks){
  fputs("SAME_EPOCH_ANCHOR_GEOMETRY_FAILED\n",stderr);goto done;
 }
 if(n71_apfs_checkpoint_scan(data,data+4096U,4096ULL*blocks,last-first+1ULL,&result,&selected)){
  fputs("DESCRIPTOR_GROUP_SELECTION_FAILED\n",stderr);goto done;
 }
 if(save_private_references(data,first,last,&selected)){
  fputs("PRIVATE_REFERENCES_SAVE_FAILED\n",stderr);goto done;
 }
 printf("APFS_DESCRIPTOR_SCAN_PASS reads=%u full_area_coverage=1 same_epoch_anchor=1 same_container_uuid=1 newest_descriptor_complete=1 complete_groups=%u selected_mapping_count=%u selected_volume_slots=%u wrapped_group=%u multi_map_group=%u ephemeral_data_objects_validated=0 payload_and_hashes_exported=0 private_refs_RAM_only=1 writes_NAND=0 filesystem_mounted=0\n",
  count,result.complete_groups,result.mapping_count,result.volume_slots,result.wrapped_group,result.multi_map_group);
 rc=0;
done:
 if(data){explicit_bzero(data,bytes);free(data);}
 explicit_bzero(&anchor,sizeof(anchor));explicit_bzero(&result,sizeof(result));explicit_bzero(&selected,sizeof(selected));
 if(fd>=0)close(fd);
 if(created)unlink(path);
 return rc;
}
