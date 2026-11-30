/* SPDX-License-Identifier: MIT */
/* Six bounded local preads: four reference sectors and two 16KiB copies.
 * Buffers stay private RAM; no APFS parsing, file payloads, hashes or writes. */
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
static int select_span(int argc,char **argv,unsigned *base)
{
    unsigned long long first,last,rel;
    if(argc!=5 || strcmp(argv[1],"--multiblock") ||
       parse_decimal(argv[2],&first) || parse_decimal(argv[3],&last) || parse_decimal(argv[4],&rel) ||
       first<6ULL || first>=15625000ULL || last>=15625000ULL || last<first || last-first<4ULL ||
       !rel || rel>last-first-3ULL)return -1;
    *base=(unsigned)(first+rel);return 0;
}
int main(int argc,char **argv)
{
    const char *path="/dev/n71nand-probe";
    unsigned base,major=0,i,j;unsigned char data[6][16384];
    struct stat st;struct statfs fs;const struct rlimit no_core={0,0};struct timespec delay={0,100000000};
    int fd=-1,created=0,rc=1;
    if(select_span(argc,argv,&base)){fputs("MULTIBLOCK_ARGUMENTS_REFUSED\n",stderr);return 2;}
    if(geteuid()!=0){fputs("ROOT_REQUIRED\n",stderr);return 2;}
    if(setrlimit(RLIMIT_CORE,&no_core)||prctl(PR_SET_DUMPABLE,0,0,0,0)){fputs("PRIVATE_MEMORY_GUARD_FAILED\n",stderr);return 2;}
    if(statfs("/dev",&fs) || (fs.f_type!=TMPFS_MAGIC && fs.f_type!=RAMFS_MAGIC)){fputs("RAM_DEVICE_DIRECTORY_REQUIRED\n",stderr);return 2;}
    if(!lstat(path,&st)||errno!=ENOENT){fputs("EXISTING_OR_UNSAFE_NODE_REFUSED\n",stderr);return 2;}
    for(i=0;i<300;i++){major=probe_major();if(major)break;nanosleep(&delay,NULL);}
    if(!major){fputs("NO_ARMED_PROBE_WITHIN_WINDOW\n",stderr);return 1;}
    if(mknod(path,S_IFCHR|0600,makedev(major,0))){fputs("PRIVATE_NODE_CREATE_FAILED\n",stderr);return 1;}
    created=1;
    fd=open(path,O_RDWR|O_NOFOLLOW|O_CLOEXEC);
    if(fd>=0){fputs("WRITE_OPEN_UNEXPECTEDLY_ACCEPTED\n",stderr);goto done;}
    if(errno!=EACCES&&errno!=EPERM){fputs("WRITE_GATE_UNEXPECTED_ERROR\n",stderr);goto done;}
    fd=open(path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0){fputs("PRIVATE_CHAR_OPEN_FAILED\n",stderr);goto done;}
    if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=major||minor(st.st_rdev)!=0||st.st_uid!=0||(st.st_mode&0777)!=0600){fputs("PRIVATE_CHAR_IDENTITY_FAILED\n",stderr);goto done;}
    if(pread(fd,data[0],1,(off_t)base*4096)!=-1||errno!=EINVAL){fputs("SIZE_REJECTION_FAILED\n",stderr);goto done;}
    if(pread(fd,data[0],4096,(off_t)(base+1U)*4096)!=-1||errno!=EINVAL){fputs("SEQUENCE_REJECTION_FAILED\n",stderr);goto done;}
    for(i=0;i<6;i++){
        size_t bytes=i<4?4096U:16384U;off_t offset=(off_t)(base+(i<4?i:0U))*4096;
        if(pread(fd,data[i],bytes,offset)!=(ssize_t)bytes){fputs("PREAD_FAILED_NO_RETRY\n",stderr);goto done;}
    }
    for(i=4;i<6;i++)for(j=0;j<4;j++)if(memcmp(data[i]+4096U*j,data[j],4096U)){fputs("REFERENCE_SLICE_COMPARISON_FAILED\n",stderr);goto done;}
    if(memcmp(data[4],data[5],16384)){fputs("BULK_REPEAT_COMPARISON_FAILED\n",stderr);goto done;}
    puts("MULTIBLOCK_PREAD_PASS completed=6 single_reads=4 bulk_reads=2 bulk_bytes=16384 reference_slices_equal=1 bulk_repeats_equal=1 writes=0 payload_and_hashes_exported=0 descriptor_validation_performed=0 filesystem_mounted=0");
    rc=0;
done:
    explicit_bzero(data,sizeof(data));
    if(fd>=0)close(fd);
    if(created)unlink(path);
    return rc;
}
