#ifndef SYSMONITOR_H
#define SYSMONITOR_H
#include <stdint.h>
#include <stddef.h>

#define SM_TEXT_CAP 65536
#define SM_MAX_PROCESSES 128
#define SM_MAX_DISKS 16
#define SM_MAX_IFACES 16

typedef struct {
    uint64_t total_kb, available_kb, used_kb, free_kb;
    uint64_t buffers_kb, cached_kb, swap_total_kb, swap_free_kb;
    double used_percent, swap_used_percent;
} SmMemory;

typedef struct {
    uint64_t total, idle;
    double usage_percent;
    unsigned logical_cpus;
    unsigned core_count;
    double core_percent[64];
    uint64_t core_total[64], core_idle[64];
    char model[128];
} SmCpu;

typedef struct {
    uint64_t seconds;
    unsigned days, hours, minutes, secs;
} SmUptime;

typedef struct {
    char name[64];
    uint64_t rx_bytes, tx_bytes;
    double rx_kbps, tx_kbps;
} SmNetwork;

typedef struct {
    int pid;
    char name[128];
    char state;
    uint64_t vm_rss_kb;
} SmProcess;

typedef struct {
    char mountpoint[256];
    uint64_t total_bytes, used_bytes, available_bytes;
    double used_percent;
} SmStorage;

typedef struct {
    SmMemory memory;
    SmCpu cpu;
    SmUptime uptime;
    SmNetwork network[SM_MAX_IFACES];
    size_t network_count;
    SmProcess processes[SM_MAX_PROCESSES];
    size_t process_count;
    SmStorage storage[SM_MAX_DISKS];
    size_t storage_count;
    int temperature_available;
    double temperature_c;
    char hostname[128];
    char kernel[128];
} SmSnapshot;

/* NASM ABI: read a file using Linux openat/read/close syscalls.
   Returns bytes read, or a negative Linux errno. */
long sm_read_file(const char *path, char *buffer, size_t capacity);
/* NASM ABI helpers. */
uint64_t sm_parse_u64(const char *text, const char **endptr);
uint64_t sm_percent_u64(uint64_t part, uint64_t total);
double sm_cpu_percent(uint64_t total_delta, uint64_t idle_delta);
double sm_rate_kbps(uint64_t byte_delta, uint64_t elapsed_ms);

/* C collector: GTK presentation is separate from system collection. */
int sm_collect_snapshot(SmSnapshot *out, const SmSnapshot *previous, uint64_t elapsed_ms);
#endif
