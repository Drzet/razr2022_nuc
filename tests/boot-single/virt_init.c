// SPDX-License-Identifier: GPL-2.0-or-later
/* PID 1 after free_initmem. Emit only nonsecret witnesses, never the seed. */
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <unistd.h>
#include <libfdt.h>

static unsigned char blob[2*1024*1024];
static void require(int ok, const char *why)
{
    if (!ok) {
        printf("R38 FAIL %s\n", why);
        fflush(stdout);
        for (;;) pause();
    }
}
static size_t read_file(const char *path, void *buf, size_t capacity)
{
    int fd = open(path, O_RDONLY);
    require(fd >= 0, path);
    size_t n = 0;
    while (n < capacity) {
        ssize_t got = read(fd, (char *)buf+n, capacity-n);
        require(got >= 0, path);
        if (!got) break;
        n += got;
    }
    close(fd);
    require(n < capacity, "oversize file");
    return n;
}
static uint64_t hash(uint64_t h, const void *buf, size_t n)
{
    const unsigned char *p = buf;
    while (n--) h = (h ^ *p++) * UINT64_C(1099511628211);
    return h;
}
static uint64_t record(const char *path, const char *key, const void *v, size_t n)
{
    uint64_t h = hash(UINT64_C(14695981039346656037), path, strlen(path)+1);
    h = hash(h, key, strlen(key)+1);
    return hash(h, v, n);
}
static int skip(const char *p)
{
    return !strcmp(p, "/chosen") || !strncmp(p, "/memory@", 8) ||
           !strcmp(p, "/reserved-memory") || !strncmp(p, "/reserved-memory/", 17) ||
           !strcmp(p, "/test-consumer");
}
static uint64_t property64(int node, const char *name)
{
    int len;
    const void *p = fdt_getprop(blob, node, name, &len);
    fdt64_t v;
    require(p && len == 8, name);
    memcpy(&v, p, 8);
    return fdt64_to_cpu(v);
}
int main(void)
{
    char cmd[256] = {0}, chosen[256] = {0}, path[512];
    require(getpid() == 1, "PID 1");
    require(!mount("proc", "/proc", "proc", 0, NULL), "proc mount");
    require(!mount("sysfs", "/sys", "sysfs", 0, NULL), "sysfs mount");
    read_file("/proc/cmdline", cmd, sizeof(cmd)-1);
    read_file("/sys/firmware/devicetree/base/chosen/bootargs", chosen, sizeof(chosen)-1);
    cmd[strcspn(cmd, "\n")] = 0;
    require(!strcmp(cmd, chosen), "normal OF vs cmdline");
    size_t n = read_file("/sys/firmware/fdt", blob, sizeof(blob));
    require(!fdt_check_header(blob) && fdt_totalsize(blob) == n, "late FDT");
    int node = fdt_path_offset(blob, "/chosen"), len;
    const char *args = fdt_getprop(blob, node, "bootargs", &len);
    require(args && len == strlen(chosen)+1 && !memcmp(args, chosen, len), "flat vs normal OF");
    require(property64(node, "kaslr-seed") == 0, "selected seed was not consumed");
    printf("R38 LATE initrd=%" PRIx64 ":%" PRIx64 " seed_zero=1\n",
           property64(node, "linux,initrd-start"), property64(node, "linux,initrd-end"));
    printf("R38 CMD %s\n", cmd);
    uint64_t topo = 0;
    unsigned nodes = 0, props = 0;
    for (node = fdt_next_node(blob, -1, NULL); node >= 0;
         node = fdt_next_node(blob, node, NULL)) {
        require(!fdt_get_path(blob, node, path, sizeof(path)), "node path");
        if (skip(path)) continue;
        nodes++;
        topo ^= record(path, "", "", 0);
        int off;
        fdt_for_each_property_offset(off, blob, node) {
            const char *key;
            const void *v = fdt_getprop_by_offset(blob, off, &key, &len);
            require(v && len >= 0, "property");
            if (!strcmp(key, "kaslr-seed") || !strcmp(key, "rng-seed")) continue;
            props++;
            topo ^= record(path, key, v, len);
        }
    }
    require(node == -FDT_ERR_NOTFOUND, "tree walk");
    printf("R38 TOPO nodes=%u props=%u hash=%016" PRIx64 "\n", nodes, props, topo);
    puts("R38 PID1 PASS");
    fflush(stdout);
    sync();
    reboot(RB_POWER_OFF);
    require(0, "poweroff");
    return 1;
}
