/* SPDX-License-Identifier: MIT */
/* One fixed checkpoint-object plan, private buffers only, no write/mount/retry. */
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
#include "n71-apfs-object-core.h"
#define PLAN_PATH "/usr/lib/cyberdeck/n71-apfs-object-plan-PRIVATE.bin"
#define NEXT_PATH "/run/n71-apfs-object-next-PRIVATE.bin"
static unsigned probe_major(void)
{
 unsigned n=0;char name[64],line[160];FILE *f=fopen("/proc/devices","r");
 if(!f)return 0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%u %63s",&n,name)==2&&!strcmp(name,"n71nand_probe")){fclose(f);return n;}
 fclose(f);return 0;
}
static int decimal(const char *s,unsigned long long *out)
{
 const char *p;char *end;
 if(!s||!*s||!out)return -1;
 for(p=s;*p;p++)if(*p<'0'||*p>'9')return -1;
 errno=0;*out=strtoull(s,&end,10);return errno||*end?-1:0;
}
static unsigned long long request_relative(const unsigned char *m,unsigned i)
{
 unsigned n=n71_obj_count(m);
 return !i?0:i==1?n71_layout_le64(m+40):i==2?n71_layout_le64(m+48):
        i==n+3U?n71_layout_le64(m+56):n71_layout_le64(n71_obj_entry(m,i-3U)+32);
}
static int save_next(unsigned long long first,unsigned long long last,const unsigned char *m,
 const unsigned char *nx,const unsigned char *omap,const struct n71_obj_omap_refs *refs)
{
 unsigned char b[928]={0};struct stat st;int fd,rc=-1;unsigned i,slots=n71_layout_le32(nx+180),used=0;
 if(slots>100U)return -1;
 memcpy(b,"N71TREE1",8);memcpy(b+8,m+8,16);
 n71_obj_put64(b+24,first);n71_obj_put64(b+32,last);
 n71_obj_put64(b+40,n71_layout_le64(m+32));n71_obj_put64(b+48,n71_layout_le64(m+80));
 n71_obj_put64(b+56,n71_layout_le64(m+56));n71_obj_put64(b+64,refs->tree);
 n71_obj_put64(b+72,n71_layout_le64(omap+16));n71_obj_put64(b+80,refs->snapshot_tree);
 n71_obj_put64(b+88,n71_layout_le64(m+64));n71_obj_put64(b+96,n71_layout_le64(m+72));
 for(i=0;i<slots;i++){unsigned long long oid=n71_layout_le64(nx+184U+8U*i);n71_obj_put64(b+128U+8U*i,oid);if(oid)used++;}
 n71_obj_put32(b+104,used);n71_obj_put32(b+108,slots);n71_obj_put32(b+112,refs->tree_type);n71_obj_put32(b+116,128U);
 fd=open(NEXT_PATH,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
 if(fd>=0) {
  if(!fstat(fd,&st)&&S_ISREG(st.st_mode)&&!st.st_uid&&(st.st_mode&0777)==0600&&
     write(fd,b,sizeof(b))==(ssize_t)sizeof(b))rc=0;
  if(close(fd))rc=-1;
  if(rc)unlink(NEXT_PATH);
 }
 explicit_bzero(b,sizeof(b));return rc;
}
int main(int argc,char **argv)
{
 const char *node="/dev/n71nand-probe";unsigned char meta[N71_OBJ_META_MAX_BYTES]={0};
 unsigned char check[N71_OBJ_META_MAX_BYTES]={0},*data=NULL;const unsigned char *objects[N71_OBJ_READ_MAX_MAPS];
 unsigned long long first,last,part;unsigned meta_bytes=0,n=0,count=0,i,major=0,spaceman=0,reaper=0,reap_lists=0,trees=0,ghosts=0;
 struct stat st;struct statfs fs;struct n71_obj_result object;struct n71_obj_omap_refs omap_refs={0};
 const struct rlimit no_core={0,0};struct timespec delay={0,100000000};
 int fd=-1,created=0,plan_fd=-1,rc=1;
 if(argc!=5||strcmp(argv[1],"--objects")||decimal(argv[2],&first)||decimal(argv[3],&last)||
    strcmp(argv[4],PLAN_PATH)||first<6ULL||last<first||last>=15625000ULL){
  fputs("OBJECT_ARGUMENTS_REFUSED\n",stderr);return 2;
 }
 if(geteuid()!=0){fputs("ROOT_REQUIRED\n",stderr);return 2;}
 if(setrlimit(RLIMIT_CORE,&no_core)||prctl(PR_SET_DUMPABLE,0,0,0,0)){
  fputs("PRIVATE_MEMORY_GUARD_FAILED\n",stderr);return 2;
 }
 if(statfs("/dev",&fs)||(fs.f_type!=TMPFS_MAGIC&&fs.f_type!=RAMFS_MAGIC)||
    statfs("/run",&fs)||(fs.f_type!=TMPFS_MAGIC&&fs.f_type!=RAMFS_MAGIC)){
  fputs("RAM_DIRECTORIES_REQUIRED\n",stderr);return 2;
 }
 if(!lstat(node,&st)||errno!=ENOENT||!lstat(NEXT_PATH,&st)||errno!=ENOENT){
  fputs("EXISTING_OR_UNSAFE_NODE_REFUSED\n",stderr);return 2;
 }
 plan_fd=open(PLAN_PATH,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
 if(plan_fd<0||fstat(plan_fd,&st)||!S_ISREG(st.st_mode)||st.st_uid||st.st_nlink!=1||
    (st.st_mode&0777)!=0600||st.st_size<128||st.st_size>(off_t)sizeof(meta)||
    read(plan_fd,meta,(size_t)st.st_size)!=st.st_size){
  fputs("PRIVATE_PLAN_IDENTITY_FAILED\n",stderr);goto done;
 }
 meta_bytes=(unsigned)st.st_size;
 if(close(plan_fd)){plan_fd=-1;fputs("PRIVATE_PLAN_CLOSE_FAILED\n",stderr);goto done;}plan_fd=-1;
 part=last-first+1ULL;
 if(!n71_obj_metadata_valid(meta,meta_bytes,part)){fputs("PRIVATE_PLAN_BOUNDS_FAILED\n",stderr);goto done;}
 n=n71_obj_count(meta);count=n+4U;data=calloc(count,4096U);
 if(!data){fputs("PRIVATE_MEMORY_ALLOCATION_FAILED\n",stderr);goto done;}
 for(i=0;i<300;i++){major=probe_major();if(major)break;nanosleep(&delay,NULL);}
 if(!major){fputs("NO_ARMED_PROBE_WITHIN_WINDOW\n",stderr);goto done;}
 if(mknod(node,S_IFCHR|0600,makedev(major,0))){fputs("PRIVATE_NODE_CREATE_FAILED\n",stderr);goto done;}
 created=1;fd=open(node,O_RDWR|O_NOFOLLOW|O_CLOEXEC);
 if(fd>=0){fputs("WRITE_OPEN_UNEXPECTEDLY_ACCEPTED\n",stderr);goto done;}
 if(errno!=EACCES&&errno!=EPERM){fputs("WRITE_GATE_UNEXPECTED_ERROR\n",stderr);goto done;}
 fd=open(node,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
 if(fd<0||fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=major||
    minor(st.st_rdev)||st.st_uid||(st.st_mode&0777)!=0600){fputs("PRIVATE_CHAR_IDENTITY_FAILED\n",stderr);goto done;}
 if(pread(fd,data,1,(off_t)(first*4096ULL))!=-1||errno!=EINVAL||
    pread(fd,data,4096U,(off_t)((first+request_relative(meta,1))*4096ULL))!=-1||errno!=EINVAL){
  fputs("SIZE_OR_SEQUENCE_REJECTION_FAILED\n",stderr);goto done;
 }
 for(i=0;i<count;i++) {
  unsigned char *b=data+4096U*i;
  if(pread(fd,b,4096U,(off_t)((first+request_relative(meta,i))*4096ULL))!=4096){
   fputs("PREAD_FAILED_NO_RETRY\n",stderr);goto done;
  }
  if(i==2U) {
   unsigned bytes=0;
   if(n71_obj_plan_from_pair(data,data+4096U,b,part,n71_layout_le64(meta+40),check,sizeof(check),&bytes)||
      bytes!=meta_bytes||memcmp(meta,check,meta_bytes)){
    fputs("SAME_CHECKPOINT_ANCHOR_PAIR_BINDING_FAILED\n",stderr);goto done;
   }
   explicit_bzero(check,sizeof(check));
  } else if(i>=3U&&i<n+3U)objects[i-3U]=b;
 }
 /* After binding the checkpoint, all remaining coordinates are fixed and
  * already bounded. Complete the once-only transport budget before CPU
  * interpretation, so a supported-format gap cannot strand its next bio.
  * Failed/short I/O and an invalid first-three-read binding still stop. */
 for(i=0;i<n;i++) {
  unsigned type=n71_layout_le32(n71_obj_entry(meta,i))&65535U;
  if(n71_obj_validate(meta,i,objects[i],4096U,&object)){
   fprintf(stderr,"APFS_OBJECT_INVALID index=%u no_retry=1\n",i);goto done;
  }
  if(type==5U)spaceman++;else if(type==17U)reaper++;else if(type==18U)reap_lists++;else {
   unsigned j;trees++;
   for(j=0;j<n71_layout_le32(objects[i]+36);j++){
    struct n71_obj_record record;
    if(!n71_obj_btree_record(objects[i],4096U,j,&record))goto done;
    ghosts+=record.ghost;
   }
  }
 }
 if(n71_obj_omap_validate(meta,data+4096U*(count-1U),4096U,&omap_refs)){
  fputs("OMAP_OBJECT_INVALID_NO_RETRY\n",stderr);goto done;
 }
 if(spaceman!=1U||reaper!=1U||!n71_obj_graph_valid(meta,objects)){
  fputs("OBJECT_REFERENCE_GRAPH_INVALID\n",stderr);goto done;
 }
 if(save_next(first,last,meta,data+8192U,data+4096U*(count-1U),&omap_refs)){
  fputs("PRIVATE_NEXT_REFERENCES_SAVE_FAILED\n",stderr);goto done;
 }
 printf("APFS_OBJECTS_PASS reads=%u mapped_objects=%u checksums_headers_identity=1 local_shape_bounds=1 free_queue_child_links=1 reaper_chain_links=1 spaceman=%u reaper=%u reap_lists=%u free_queue_nodes=%u free_queue_ghost_records=%u omap_object_valid=1 physical_omap_root_bounded=1 previously_selected_checkpoint_binding=1 full_descriptor_rescan=0 filesystem_tree_walked=0 volume_superblocks_read=0 raw_payload_and_hashes_exported=0 private_next_refs_RAM_only=1 writes_NAND=0 filesystem_mounted=0\n",
        count,n,spaceman,reaper,reap_lists,trees,ghosts);
 rc=0;
 done:
 if(data){explicit_bzero(data,4096U*count);free(data);}
 explicit_bzero(meta,sizeof(meta));explicit_bzero(check,sizeof(check));
 explicit_bzero(objects,sizeof(objects));explicit_bzero(&omap_refs,sizeof(omap_refs));explicit_bzero(&object,sizeof(object));
 if(plan_fd>=0)close(plan_fd);
 if(fd>=0)close(fd);
 if(created)unlink(node);
 return rc;
}
