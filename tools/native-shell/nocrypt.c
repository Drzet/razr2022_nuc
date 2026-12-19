/* Dropbear is built for blank-password root only (RAM dev image on a
 * point-to-point USB link). Any non-empty password hash fails. */
#include <stddef.h>
char *crypt(const char *k, const char *s) { (void)k; (void)s; return NULL; }
