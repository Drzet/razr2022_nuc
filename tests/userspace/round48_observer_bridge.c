/* SPDX-License-Identifier: GPL-2.0-only */
/* Appended to the existing Round 31 fixture TU with its main renamed.
 * Only snapshot/fixture operations are invoked, never diag_main or reboot. */
int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    const char *kind = argv[1];
    if (strcmp(kind, "bound") && strcmp(kind, "stock") &&
        strcmp(kind, "unbound") && strcmp(kind, "wrong-driver") &&
        strcmp(kind, "unstable")) return 2;
    setup(true);
    if (!strcmp(kind, "stock")) {
        stock();
        device("wrapper-alias", W, "dwc3-qcom-legacy");
        device("child-alias", C, "dwc3");
    } else {
        integrated();
        const char *driver = !strcmp(kind, "wrong-driver") ? "wrong" :
            !strcmp(kind, "bound") ? "dwc3-qcom" : NULL;
        device("alias", I, driver);
    }
    char p[1024]; path(p, "/sys");
    int fd = __real_open(p, DIR_FLAGS); assert(fd >= 0);
    struct snapshot a = {0}, b = {0};
    enum result x = snapshot(fd, 2, &a);
    if (!strcmp(kind, "unstable")) late_binding();
    enum result y = snapshot(fd, 2, &b);
    const struct node *i = &b.nodes[INTEGRATED];
    printf("%d %d %d %ju:%ju\n",
           b.layout == INTEGRATED_LAYOUT && i->enabled,
           y == DRIVER_BOUND && i->binding == BOUND,
           x == y && same_snapshot(&a, &b),
           (uintmax_t)i->device.dev, (uintmax_t)i->device.ino);
    close(fd);
    clear_tree();
    return 0;
}
