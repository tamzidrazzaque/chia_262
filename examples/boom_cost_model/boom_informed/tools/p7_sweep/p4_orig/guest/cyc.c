/* cyc: run a command, report target CSR deltas (cycle, instret, time) around it.
 * Usage: cyc OUTFILE cmd args...   Writes "rc cycles instret time_ticks" to OUTFILE.
 * Counters are global (whole system: includes kernel + other processes); "NA" if the
 * user-mode CSR read traps (scounteren bit clear). */
#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
static sigjmp_buf jb;
static void onill(int s) { (void)s; siglongjmp(jb, 1); }
#define RD(name) static int rd_##name(unsigned long *v) { \
  if (sigsetjmp(jb, 1)) return 0; \
  unsigned long x; __asm__ volatile("rd" #name " %0" : "=r"(x)); *v = x; return 1; }
RD(cycle) RD(instret) RD(time)
static void snap(unsigned long v[3], int ok[3]) {
  ok[0] = rd_cycle(&v[0]); ok[1] = rd_instret(&v[1]); ok[2] = rd_time(&v[2]);
}
int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "usage: cyc OUT cmd...\n"); return 2; }
  struct sigaction sa; memset(&sa, 0, sizeof sa); sa.sa_handler = onill;
  sigaction(SIGILL, &sa, 0);
  unsigned long a[3] = {0}, b[3] = {0}; int oa[3], ob[3];
  snap(a, oa);
  pid_t p = fork();
  if (p == 0) { signal(SIGILL, SIG_DFL); execvp(argv[2], argv + 2); _exit(127); }
  int st = 0; waitpid(p, &st, 0);
  snap(b, ob);
  int rc = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
  FILE *f = fopen(argv[1], "w"); if (!f) f = stderr;
  fprintf(f, "%d", rc);
  for (int i = 0; i < 3; i++) {
    if (oa[i] && ob[i]) fprintf(f, " %lu", b[i] - a[i]); else fprintf(f, " NA");
  }
  fprintf(f, "\n"); fclose(f);
  return rc;
}
