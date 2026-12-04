#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "common.h"
#include "array_defs.h"
extern real_t s000(struct args_t *);
extern int progress_init(void);
extern void progress(const char *);
extern void set_progress_enabled(int);
static uint64_t hash_array(const real_t *p) {
  uint64_t h=14695981039346656037ULL;
  for(int i=0;i<LEN_1D;i++) { uint32_t u; memcpy(&u,&p[i],4); for(int b=0;b<4;b++){ h^=(uint8_t)(u>>(8*b)); h*=1099511628211ULL; } }
  return h;
}
int main(void) {
  struct args_t args={0};
  if(progress_init()!=0) return 126; progress("main-entry");
#ifdef PREFAULT
  set_progress_enabled(0); (void)s000(&args); set_progress_enabled(1);
#endif
  real_t checksum=s000(&args);
  uint64_t actual=hash_array(a), expected_hash=14695981039346656037ULL;
  int mismatches=0;
  for(int i=0;i<LEN_1D;i++) {
    real_t want=(real_t)((real_t)(2+i)+(real_t)1.0f);
    uint32_t u; memcpy(&u,&want,4);
    for(int b=0;b<4;b++){ expected_hash^=(uint8_t)(u>>(8*b)); expected_hash*=1099511628211ULL; }
    if(memcmp(&a[i],&want,sizeof(want))) mismatches++;
  }
  progress(mismatches?"oracle-fail":"oracle-pass");
  printf("TSVC_PORTABLE_RESULT|kernel=s000|cycles=%llu|checksum=%a|actual_fnv=%016llx|expected_fnv=%016llx|mismatches=%d\n",
    (unsigned long long)(args.c2-args.c1),(double)checksum,(unsigned long long)actual,(unsigned long long)expected_hash,mismatches);
  progress("main-complete");
  return mismatches || actual!=expected_hash ? 1 : 0;
}
