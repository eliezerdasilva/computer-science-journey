#define _GNU_SOURCE
#include "sysmonitor.h"
#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/statvfs.h>
#include <sys/utsname.h>
#include <glob.h>
#include <unistd.h>

static char mem_buf[SM_TEXT_CAP], cpu_buf[SM_TEXT_CAP], uptime_buf[256];
static char net_buf[SM_TEXT_CAP], model_buf[SM_TEXT_CAP];
static char proc_buf[8192];

static const char *find_line_value(const char *text, const char *key) {
    size_t n = strlen(key);
    const char *p = text;
    while ((p = strstr(p, key)) != NULL) {
        if (p == text) return p + n;
        const char *line = p;
        while (line > text && line[-1] != '\n') line--;
        int only_indent = 1;
        for (const char *q = line; q < p; q++) if (*q != ' ' && *q != '\t' && *q != '\r') { only_indent = 0; break; }
        if (only_indent) return p + n;
        p += n;
    }
    return NULL;
}
static uint64_t number_after(const char *text, const char *key) {
    const char *p = find_line_value(text, key);
    return p ? sm_parse_u64(p, NULL) : 0;
}
static void copy_trim(char *dst, size_t cap, const char *src) {
    if (!cap) return;
    size_t n = strcspn(src, "\r\n");
    if (n >= cap) n = cap - 1;
    memcpy(dst, src, n); dst[n] = 0;
}
static void collect_memory(SmMemory *m) {
    memset(m, 0, sizeof(*m));
    long n = sm_read_file("/proc/meminfo", mem_buf, sizeof(mem_buf));
    if (n < 0) return;
    m->total_kb = number_after(mem_buf, "MemTotal:");
    m->available_kb = number_after(mem_buf, "MemAvailable:");
    m->free_kb = number_after(mem_buf, "MemFree:");
    m->buffers_kb = number_after(mem_buf, "Buffers:");
    m->cached_kb = number_after(mem_buf, "Cached:");
    m->swap_total_kb = number_after(mem_buf, "SwapTotal:");
    m->swap_free_kb = number_after(mem_buf, "SwapFree:");
    if (m->total_kb && m->available_kb <= m->total_kb) {
        m->used_kb = m->total_kb - m->available_kb;
        m->used_percent = (double)sm_percent_u64(m->used_kb, m->total_kb);
    }
    if (m->swap_total_kb && m->swap_free_kb <= m->swap_total_kb) {
        uint64_t used = m->swap_total_kb - m->swap_free_kb;
        m->swap_used_percent = (double)sm_percent_u64(used, m->swap_total_kb);
    }
}
static void collect_cpu(SmCpu *c, const SmSnapshot *prev, uint64_t elapsed_ms) {
    (void)elapsed_ms;
    memset(c, 0, sizeof(*c));
    if (sm_read_file("/proc/stat", cpu_buf, sizeof(cpu_buf)) < 0) return;
    const char *p = find_line_value(cpu_buf, "cpu ");
    if (!p) return;
    uint64_t v[10] = {0};
    for (int i=0; i<10 && *p; i++) {
        const char *end = NULL;
        v[i] = sm_parse_u64(p, &end);
        if (end == p) break;
        p = end;
    }
    c->total = 0;
    for (int i=0; i<8; i++) c->total += v[i];
    c->idle = v[3] + v[4];
    if (prev && prev->cpu.total && c->total >= prev->cpu.total && c->idle >= prev->cpu.idle) {
        c->usage_percent = sm_cpu_percent(c->total - prev->cpu.total, c->idle - prev->cpu.idle);
    }
    /* Parse per-core counters (cpu0, cpu1, ...). */
    char *save = NULL;
    char *line = strtok_r(cpu_buf, "\n", &save);
    while ((line = strtok_r(NULL, "\n", &save)) != NULL && c->core_count < 64) {
        if (strncmp(line, "cpu", 3) || line[3] < '0' || line[3] > '9') continue;
        unsigned long long values[10] = {0};
        int got = sscanf(line + 3, "%*u %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu",
            &values[0],&values[1],&values[2],&values[3],&values[4],&values[5],&values[6],&values[7],&values[8],&values[9]);
        if (got < 4) continue;
        uint64_t core_total=0; for(int k=0;k<8;k++) core_total += values[k];
        uint64_t core_idle=values[3]+values[4];
        unsigned idx=c->core_count;
        c->core_total[idx]=core_total;
        c->core_idle[idx]=core_idle;
        if (prev && idx < prev->cpu.core_count && core_total >= prev->cpu.core_total[idx] && core_idle >= prev->cpu.core_idle[idx]) {
            c->core_percent[idx]=sm_cpu_percent(core_total-prev->cpu.core_total[idx],core_idle-prev->cpu.core_idle[idx]);
        }
        c->core_count++;
    }
    c->logical_cpus = c->core_count ? c->core_count : 1;
    if (sm_read_file("/proc/cpuinfo", model_buf, sizeof(model_buf)) >= 0) {
        const char *m = find_line_value(model_buf, "model name");
        if (m) { while (*m == ' ' || *m == '\t' || *m == ':') m++; copy_trim(c->model, sizeof(c->model), m); }
    }
}
static void collect_uptime(SmUptime *u) {
    memset(u, 0, sizeof(*u));
    if (sm_read_file("/proc/uptime", uptime_buf, sizeof(uptime_buf)) < 0) return;
    u->seconds = sm_parse_u64(uptime_buf, NULL);
    u->days = (unsigned)(u->seconds / 86400);
    u->hours = (unsigned)((u->seconds % 86400) / 3600);
    u->minutes = (unsigned)((u->seconds % 3600) / 60);
    u->secs = (unsigned)(u->seconds % 60);
}
static void collect_network(SmSnapshot *s, const SmSnapshot *prev, uint64_t elapsed_ms) {
    s->network_count = 0;
    if (sm_read_file("/proc/net/dev", net_buf, sizeof(net_buf)) < 0) return;
    char *save = NULL;
    char *line = strtok_r(net_buf, "\n", &save);
    int index = 0;
    while ((line = strtok_r(NULL, "\n", &save)) && index < SM_MAX_IFACES) {
        char *colon = strchr(line, ':');
        if (!colon) continue;
        *colon = 0;
        char *name = line;
        while (*name == ' ' || *name == '\t') name++;
        if (!*name || !strcmp(name, "lo")) continue;
        unsigned long long rx=0, tx=0;
        unsigned long long vals[16] = {0};
        int count = sscanf(colon+1, "%llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu",
            &vals[0],&vals[1],&vals[2],&vals[3],&vals[4],&vals[5],&vals[6],&vals[7],&vals[8],&vals[9],&vals[10],&vals[11],&vals[12],&vals[13],&vals[14],&vals[15]);
        if (count < 9) continue;
        rx=vals[0]; tx=vals[8];
        SmNetwork *it = &s->network[index];
        snprintf(it->name, sizeof(it->name), "%s", name);
        it->rx_bytes=rx; it->tx_bytes=tx;
        if (prev) {
            for (size_t j=0; j<prev->network_count; j++) if (!strcmp(prev->network[j].name, name)) {
                if (rx >= prev->network[j].rx_bytes) it->rx_kbps=sm_rate_kbps(rx-prev->network[j].rx_bytes, elapsed_ms);
                if (tx >= prev->network[j].tx_bytes) it->tx_kbps=sm_rate_kbps(tx-prev->network[j].tx_bytes, elapsed_ms);
                break;
            }
        }
        index++;
    }
    s->network_count = (size_t)index;
}
static void collect_processes(SmSnapshot *s) {
    s->process_count = 0;
    DIR *d = opendir("/proc"); if (!d) return;
    struct dirent *de;
    while ((de = readdir(d)) && s->process_count < SM_MAX_PROCESSES) {
        char *end=NULL; long pid=strtol(de->d_name, &end, 10);
        if (!*de->d_name || !end || *end || pid <= 0) continue;
        char path[256]; snprintf(path,sizeof(path),"/proc/%ld/status",pid);
        long n=sm_read_file(path,proc_buf,sizeof(proc_buf)); if(n<0) continue;
        SmProcess *p=&s->processes[s->process_count]; memset(p,0,sizeof(*p)); p->pid=(int)pid;
        const char *name=find_line_value(proc_buf,"Name:"); if(name) copy_trim(p->name,sizeof(p->name),name);
        const char *state=find_line_value(proc_buf,"State:"); if(state) { while(*state==' '||*state=='\t') state++; p->state=*state; }
        p->vm_rss_kb=number_after(proc_buf,"VmRSS:");
        s->process_count++;
    }
    closedir(d);
}
static void collect_storage(SmSnapshot *s) {
    s->storage_count=0;
    FILE *f=fopen("/proc/mounts","r"); if(!f) return;
    char device[256], mount[256], type[64], opts[512]; int dump, pass;
    while(s->storage_count<SM_MAX_DISKS && fscanf(f,"%255s %255s %63s %511s %d %d\n",device,mount,type,opts,&dump,&pass)==6) {
        if (strncmp(device,"/dev/",5) || !strcmp(type,"squashfs")) continue;
        struct statvfs st; if(statvfs(mount,&st)!=0 || st.f_blocks==0) continue;
        SmStorage *x=&s->storage[s->storage_count++];
        snprintf(x->mountpoint,sizeof(x->mountpoint),"%s",mount);
        x->total_bytes=(uint64_t)st.f_blocks*st.f_frsize;
        x->available_bytes=(uint64_t)st.f_bavail*st.f_frsize;
        x->used_bytes=x->total_bytes-(uint64_t)st.f_bfree*st.f_frsize;
        x->used_percent=x->total_bytes ? (double)sm_percent_u64(x->used_bytes,x->total_bytes) : 0;
    }
    fclose(f);
}
static void collect_temperature(SmSnapshot *s) {
    glob_t paths; memset(&paths,0,sizeof(paths));
    if (glob("/sys/class/thermal/thermal_zone*/temp",0,NULL,&paths)!=0) return;
    char buf[128];
    for (size_t i=0;i<paths.gl_pathc;i++) {
        if (sm_read_file(paths.gl_pathv[i],buf,sizeof(buf))<0) continue;
        uint64_t milli=sm_parse_u64(buf,NULL);
        if (milli>0 && milli<200000) { s->temperature_c=(double)milli/1000.0; s->temperature_available=1; break; }
    }
    globfree(&paths);
}
int sm_collect_snapshot(SmSnapshot *out, const SmSnapshot *previous, uint64_t elapsed_ms) {
    if (!out) return -1;
    memset(out,0,sizeof(*out));
    collect_memory(&out->memory);
    collect_cpu(&out->cpu,previous,elapsed_ms);
    collect_uptime(&out->uptime);
    collect_network(out,previous,elapsed_ms);
    collect_processes(out);
    collect_storage(out);
    collect_temperature(out);
    struct utsname u; if(uname(&u)==0) { snprintf(out->hostname,sizeof(out->hostname),"%s",u.nodename); snprintf(out->kernel,sizeof(out->kernel),"%s %s",u.sysname,u.release); }
    return out->memory.total_kb ? 0 : -2;
}
