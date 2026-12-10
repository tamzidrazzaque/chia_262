unsigned f(unsigned a, unsigned d){ if (a < 100 && d > 1000) return a % d; return a / (d|1); }
int g(int *p, int n, int m){ int s=0; for(int i=0;i<n;i++){ s = (s + p[i]) % m; } return s; }
unsigned h(unsigned char c, unsigned d){ return c / 7 + (c % d); }
