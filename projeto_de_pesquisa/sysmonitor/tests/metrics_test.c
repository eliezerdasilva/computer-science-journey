#include "sysmonitor.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static int failures;
#define CHECK(name, cond) do { if (cond) printf("[OK] %s\n", name); else { printf("[FAIL] %s\n", name); failures++; } } while(0)
int main(void) {
    const char *end = NULL;
    uint64_t n = sm_parse_u64("   16384 kB", &end);
    CHECK("parse decimal with spaces", n == 16384 && end && !strncmp(end," kB",3));
    n = sm_parse_u64("\t42", &end);
    CHECK("parse decimal with tab", n == 42);
    CHECK("parse zero", sm_parse_u64("0", NULL) == 0);
    CHECK("percent 25/100", sm_percent_u64(25,100) == 25);
    CHECK("percent denominator zero", sm_percent_u64(10,0) == 0);
    CHECK("CPU usage 75 percent", fabs(sm_cpu_percent(100,25)-75.0)<0.001);
    CHECK("network rate 1 KB/s", fabs(sm_rate_kbps(1024,1000)-1.0)<0.001);
    char buffer[4096];
    long bytes=sm_read_file("/proc/meminfo",buffer,sizeof(buffer));
    CHECK("read /proc/meminfo with Assembly syscalls", bytes>0 && strstr(buffer,"MemTotal:")!=NULL);
    return failures ? 1 : 0;
}
