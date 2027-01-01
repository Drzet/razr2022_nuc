/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Synthetic password fixture; never install into system PAM. */
#define _GNU_SOURCE
#include <security/pam_modules.h>
#include <security/pam_ext.h>
#include <string.h>
#include <stdio.h>
PAM_EXTERN int pam_sm_authenticate(pam_handle_t *pamh, int flags, int argc, const char **argv)
{
    const char *token = NULL;
    fprintf(stderr,"fixture invoked\n");
    (void)flags; (void)argc; (void)argv;
    int r = pam_get_authtok(pamh, PAM_AUTHTOK, &token, "Synthetic test password: "); fprintf(stderr,"get: %d\n",r); if (r != PAM_SUCCESS || !token)
        return PAM_AUTH_ERR;
    int match = !strcmp(token, "fixture-not-a-real-password"); fprintf(stderr,"matched: %d\n",match); return match ? PAM_SUCCESS : PAM_AUTH_ERR;
}
PAM_EXTERN int pam_sm_setcred(pam_handle_t *pamh, int flags, int argc, const char **argv)
{ (void)pamh; (void)flags; (void)argc; (void)argv; return PAM_SUCCESS; }
PAM_EXTERN int pam_sm_acct_mgmt(pam_handle_t *pamh, int flags, int argc, const char **argv)
{ (void)pamh; (void)flags; (void)argc; (void)argv; return PAM_SUCCESS; }
