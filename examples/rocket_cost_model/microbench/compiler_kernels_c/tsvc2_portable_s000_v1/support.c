#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include "common.h"
#include "array_defs.h"
__attribute__((aligned(64))) real_t flat_2d_array[LEN_2D*LEN_2D];
__attribute__((aligned(64))) real_t x[LEN_1D];
__attribute__((aligned(64))) real_t a[LEN_1D],b[LEN_1D],c[LEN_1D],d[LEN_1D],e[LEN_1D],aa[LEN_2D][LEN_2D],bb[LEN_2D][LEN_2D],cc[LEN_2D][LEN_2D],tt[LEN_2D][LEN_2D];
__attribute__((aligned(64))) int indx[LEN_1D];
real_t *__restrict__ xx; real_t *yy;
static int progress_fd=-1, progress_enabled=1;
static const char *progress_role="unset";
void progress(const char *phase) { if(progress_enabled && progress_fd>=0) dprintf(progress_fd,"TSVC_PORTABLE_PROGRESS|role=%s|kernel=s000|phase=%s\n",progress_role,phase); }
int progress_init(void) { const char *p=getenv("SATURN_PROGRESS_DEVICE"); progress_role=getenv("SATURN_ROLE_NAME"); if(!p||!*p||!progress_role||!*progress_role) return -1; progress_fd=open(p,O_WRONLY|O_APPEND); return progress_fd<0?-1:0; }
void set_progress_enabled(int value) { progress_enabled=value; }
int initialise_arrays(const char *name) { if(strcmp(name,"s000")) return -1; for(int i=0;i<LEN_1D;i++){ a[i]=(real_t)(1+i); b[i]=(real_t)(2+i); c[i]=(real_t)(3+i); d[i]=(real_t)(4+i); e[i]=(real_t)(5+i); } progress("init-complete"); return 0; }
real_t calc_checksum(const char *name) { if(strcmp(name,"s000")) return -1; real_t sum=0; for(int i=0;i<LEN_1D;i++) sum+=a[i]; return sum; }
