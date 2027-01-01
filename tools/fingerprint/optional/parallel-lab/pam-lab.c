/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Unprivileged test client for a private, disposable PAM configuration only. */
#define _GNU_SOURCE
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/prctl.h>
#include <signal.h>
#include <pwd.h>
#include <sys/stat.h>
#include <limits.h>
static int conversation(int n, const struct pam_message **m,
                        struct pam_response **out, void *arg)
{
    int finger = *(int *)arg;
    struct pam_response *r = calloc(n, sizeof *r);
    if (!r) return PAM_BUF_ERR;
    for (int i = 0; i < n; ++i) {
        if (m[i]->msg_style == PAM_TEXT_INFO || m[i]->msg_style == PAM_ERROR_MSG) {
            continue;
        } else if (m[i]->msg_style == PAM_PROMPT_ECHO_OFF && !finger) {
            size_t cap = 0;
            ssize_t len = getline(&r[i].resp, &cap, stdin);
            if (len <= 0 || r[i].resp[len-1] != '\n') goto fail;
            r[i].resp[len-1] = 0;
        } else goto fail;
    }
    *out = r;
    return PAM_SUCCESS;
fail:
    for (int j = 0; j < n; ++j) if (r[j].resp) {
        explicit_bzero(r[j].resp, strlen(r[j].resp)); free(r[j].resp);
    }
    free(r);
    return PAM_CONV_ERR;
}
int main(int argc, char **argv)
{
    /* Not an installed helper, must not run privileged. */
    if (getuid() == 0 || getuid() != geteuid() || argc != 3 ||
        (!strcmp(argv[1], "finger") && !getenv("DBUS_SYSTEM_BUS_ADDRESS"))) return 125;
    struct stat st;
    char path[PATH_MAX], marker[PATH_MAX];
    if (!realpath(argv[2], path) || stat(path, &st) ||
        !S_ISDIR(st.st_mode) || st.st_uid != getuid() || (st.st_mode & 077) ||
        snprintf(marker, sizeof marker, "%s/.oneli-private-lab", path) >= (int)sizeof marker ||
        lstat(marker, &st) || !S_ISREG(st.st_mode) || st.st_uid != getuid()) return 125;
    pid_t parent = getppid();
    if (parent <= 1 || prctl(PR_SET_PDEATHSIG, SIGKILL) || getppid() != parent) return 125;
    int finger = !strcmp(argv[1], "finger");
    if (!finger && strcmp(argv[1], "password")) return 125;
    if (finger) {
        const char *address = getenv("DBUS_SYSTEM_BUS_ADDRESS");
        const char *socket = getenv("ONELI_LAB_BUS_SOCKET");
        const char *prefix = "unix:path=";
        if (!address || !socket || strncmp(address, prefix, strlen(prefix)) ||
            strncmp(address + strlen(prefix), socket, strlen(socket)) ||
            (address[strlen(prefix) + strlen(socket)] && address[strlen(prefix) + strlen(socket)] != ',') ||
            !strstr(socket, "/oneli-lab-") || !strstr(socket, "/bus.sock") ||
            lstat(socket, &st) || !S_ISSOCK(st.st_mode) || st.st_uid != getuid()) return 125;
    }
    struct passwd *pw = getpwuid(getuid());
    if (!pw) return 125;
    struct pam_conv conv = { conversation, &finger };
    pam_handle_t *pamh = NULL;
    int rc = pam_start_confdir(argv[1], pw->pw_name, &conv, path, &pamh);
    if (rc != PAM_SUCCESS) { fprintf(stderr, "start: %d\n", rc); return 1; }
    rc = pam_authenticate(pamh, 0); fprintf(stderr, "auth: %d\n", rc);
    if (rc == PAM_SUCCESS) { rc = pam_acct_mgmt(pamh, 0); fprintf(stderr, "acct: %d\n", rc); }
    if (pam_end(pamh, rc) != PAM_SUCCESS) return 1;
    return rc == PAM_SUCCESS ? 0 : 1;
}
