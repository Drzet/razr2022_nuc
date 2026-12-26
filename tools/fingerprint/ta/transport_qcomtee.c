// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * Route "qcomtee": mainline's driver with libqcomtee (github.com/quic/quic-teec,
 * BSD-3-Clause). Session, TA loading and the command are OpenDuo's, from
 * fingerprint/fpc_tee.c of github.com/Andy1210/OpenDuo @ 7be4deca4950, put
 * behind transport.h. A program that links this file is GPL-3.0-or-later.
 */
#include "transport.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#include <qcomtee_object.h>
#include <qcomtee_object_types.h>

#define say tp_say

/*
 * One session per process, kept until it ends: QTEE gives the credentials
 * object back only when the process's context ends (OpenDuo, 17 December 2026).
 */
static struct {
    pthread_mutex_t lock;
    struct qcomtee_object *root, *env, *loader;
} qtee = { .lock = PTHREAD_MUTEX_INITIALIZER };

static int tee_call(int fd, unsigned long op, ...) {
    va_list ap;
    void *arg;
    int ret;

    va_start(ap, op);
    arg = va_arg(ap, void *);
    va_end(ap);
    pthread_setcanceltype(PTHREAD_CANCEL_ASYNCHRONOUS, NULL);
    ret = ioctl(fd, op, arg);
    pthread_setcanceltype(PTHREAD_CANCEL_DEFERRED, NULL);
    return ret;
}

/* Callbacks from QTEE (credentials, the file service) run on this thread. */
struct supplicant {
    pthread_t thread;
    struct qcomtee_object *root;
};

static void *supplicant_worker(void *arg) {
    struct supplicant *sup = arg;

    for (;;) {
        pthread_testcancel();
        if (qcomtee_object_process_one(sup->root)) break;
    }
    return NULL;
}

static void supplicant_release(void *arg) {
    struct supplicant *sup = arg;

    if (sup->thread) {
        pthread_cancel(sup->thread);
        pthread_join(sup->thread, NULL);
    }
    free(sup);
}

/*
 * QTEE's generic result 2 is "unsupported/unrecognized request" (qcomtee_msg.h).
 * Only that, in a delivered answer, says that this route does not exist here. Result 1
 * is non-specific, 10 and up are the loader's own and not published, below 0 is transport.
 */
static int not_supported(int ret, int32_t result) { return !ret && result == 2; }

static int session_open(struct tp *t) {
    char node[32];
    struct supplicant *sup;
    struct qcomtee_object *root, *creds;
    struct qcomtee_param p[2];
    qcomtee_result_t result = 0;
    int ret;
    uint32_t uid = 122; /* IQSEEComCompatAppLoader */

    if (qtee.loader) return 0;
    if (!qtee.root) {
        if (tp_find_node("/dev/tee", 4, node, sizeof(node))) {
            say("qcomtee: no device node");
            return -1;
        }
        sup = calloc(1, sizeof(*sup));
        if (!sup) return -1;
        root = qcomtee_object_root_init(node, tee_call, supplicant_release, sup);
        if (root == QCOMTEE_OBJECT_NULL) {
            say("%s: %s", node, strerror(errno));
            free(sup);
            return -1;
        }
        sup->root = root;
        if (pthread_create(&sup->thread, NULL, supplicant_worker, sup)) {
            sup->thread = 0;
            qcomtee_object_refs_dec(root);
            return -1;
        }
        qtee.root = root;
    }
    /* A step that fails is tried again at the next open; the root stays. */
    if (!qtee.env) {
        if (qcomtee_object_credentials_init(qtee.root, &creds)) return -1;
        p[0].attr = QCOMTEE_OBJREF_INPUT;
        p[0].object = creds;
        p[1].attr = QCOMTEE_OBJREF_OUTPUT;
        /* 2 is IClientEnv_OP_registerAsClient. */
        ret = qcomtee_object_invoke(qtee.root, 2, p, 2, &result);
        if (ret || result) {
            t->unsupported = not_supported(ret, result);
            say("client env: %d/%d", ret, result);
            return -1;
        }
        qtee.env = p[1].object;
    }
    p[0].attr = QCOMTEE_UBUF_INPUT;
    p[0].ubuf.addr = &uid;
    p[0].ubuf.size = sizeof(uid);
    p[1].attr = QCOMTEE_OBJREF_OUTPUT;
    result = 0;
    /* 0 is IClientEnv_OP_open. */
    ret = qcomtee_object_invoke(qtee.env, 0, p, 2, &result);
    if (ret || result) {
        t->unsupported = not_supported(ret, result);
        say("app loader: %d/%d", ret, result);
        return -1;
    }
    qtee.loader = p[1].object;
    say("QTEE session opened (kept for this process)");
    return 0;
}

/*
 * Join the TA's split image (NAME.mdt: the ELF header and program headers;
 * NAME.bNN: segment NN) into the one ELF the loader takes: every segment at
 * its file offset, as linux-msm's pil-squasher does.
 */
static void *ta_join(const char *dir, const char *ta, size_t *size) {
    char path[512];
    uint8_t hdr[4096], *img = NULL;
    size_t n, end = 0;
    uint64_t phoff;
    uint16_t phentsize, phnum, i;
    FILE *f;

    snprintf(path, sizeof(path), "%s/%s.mdt", dir, ta);
    f = fopen(path, "rb");
    if (!f) goto fail;
    n = fread(hdr, 1, sizeof(hdr), f);
    fclose(f);
    if (n < 64 || memcmp(hdr, "\177ELF\2", 5)) goto fail;
    memcpy(&phoff, hdr + 0x20, 8);
    memcpy(&phentsize, hdr + 0x36, 2);
    memcpy(&phnum, hdr + 0x38, 2);
    if (phentsize < 56 || phoff + (uint64_t)phnum * phentsize > n) goto fail;
    for (i = 0; i < phnum; i++) {
        const uint8_t *ph = hdr + phoff + (size_t)i * phentsize;
        uint64_t off, filesz;
        uint8_t *grown;
        struct stat st;

        memcpy(&off, ph + 8, 8);
        memcpy(&filesz, ph + 32, 8);
        if (!filesz) continue;
        if (off + filesz > (64u << 20)) goto fail;
        snprintf(path, sizeof(path), "%s/%s.b%02u", dir, ta, i);
        f = fopen(path, "rb");
        if (!f || fstat(fileno(f), &st) || (uint64_t)st.st_size != filesz) {
            if (f) fclose(f);
            goto fail;
        }
        if (off + filesz > end) {
            grown = realloc(img, off + filesz);
            if (!grown) {
                fclose(f);
                goto fail;
            }
            memset(grown + end, 0, off + filesz - end);
            img = grown;
            end = off + filesz;
        }
        n = fread(img + off, 1, filesz, f);
        fclose(f);
        if (n != filesz) goto fail;
    }
    *size = end;
    return img;
fail:
    say("%s: cannot join the TA (%s)", path, errno ? strerror(errno) : "bad image");
    free(img);
    return NULL;
}

static struct qcomtee_object *ta_load(struct tp *t, const char *dir, const char *ta) {
    struct qcomtee_param p[4];
    qcomtee_result_t result = 0;
    char dist[64] = { 0 };
    size_t size;
    void *elf;
    int ret;

    p[0].attr = QCOMTEE_UBUF_INPUT;
    p[0].ubuf.addr = (void *)ta;
    p[0].ubuf.size = strlen(ta);
    p[1].attr = QCOMTEE_OBJREF_OUTPUT;
    /* 2 is lookupTA: someone else's copy is never touched. */
    ret = qcomtee_object_invoke(qtee.loader, 2, p, 2, &result);
    if (ret) {
        say("lookup of %s was not delivered", ta);
        return NULL;
    }
    if (!result) {
        qcomtee_object_refs_dec(p[1].object);
        say("%s is loaded by someone else", ta);
        return NULL;
    }
    elf = ta_join(dir, ta, &size);
    if (!elf) return NULL;
    result = 0;
    p[0].attr = QCOMTEE_UBUF_INPUT;
    p[0].ubuf.addr = elf;
    p[0].ubuf.size = size;
    p[1].attr = QCOMTEE_UBUF_INPUT;
    p[1].ubuf.addr = (void *)ta;
    p[1].ubuf.size = strlen(ta);
    p[2].attr = QCOMTEE_UBUF_OUTPUT;
    p[2].ubuf.addr = dist;
    p[2].ubuf.size = sizeof(dist) - 1;
    p[3].attr = QCOMTEE_OBJREF_OUTPUT;
    /* 1 is loadFromBuffer. */
    ret = qcomtee_object_invoke(qtee.loader, 1, p, 4, &result);
    free(elf);
    say("TA %s: %zu bytes, load: %d/%d, name \"%s\"", ta, size, ret, result, dist);
    if (ret || result) {
        t->unsupported = not_supported(ret, result);
        return NULL;
    }
    return p[3].object;
}

static int qt_open(struct tp *t, const char *dir, const char *ta) {
    int r;

    pthread_mutex_lock(&qtee.lock);
    r = session_open(t);
    pthread_mutex_unlock(&qtee.lock);
    if (r) return -1;
    t->priv = ta_load(t, dir, ta);
    return t->priv ? 0 : -1;
}

static void qt_close(struct tp *t) {
    if (t->priv) qcomtee_object_refs_dec(t->priv); /* the TA unloads with its last reference */
    t->priv = NULL;
}

static int qt_alloc(struct tp *t, size_t size, struct tp_buf *b) {
    struct qcomtee_object *o = NULL;

    (void)t;
    if (qcomtee_memory_object_alloc(size, qtee.root, &o)) return -1;
    b->obj = o;
    b->addr = qcomtee_memory_object_addr(o);
    b->size = qcomtee_memory_object_size(o);
    memset(b->addr, 0, b->size);
    return 0;
}

static void qt_release(struct tp *t, struct tp_buf *b) {
    (void)t;
    if (b->obj) qcomtee_memory_object_release(b->obj);
    memset(b, 0, sizeof(*b));
}

static int qt_send(struct tp *t, const struct tp_buf *b, int32_t *status) {
    uint8_t req[64] = { 0 }, rsp[64] = { 0 };
    uint32_t emb = 4, is64 = 1;
    struct qcomtee_param p[10];
    qcomtee_result_t result = 0;
    size_t i;
    int ret;

    *(uint32_t *)req = b->size;
    p[0].attr = QCOMTEE_UBUF_INPUT;
    p[0].ubuf.addr = req;
    p[0].ubuf.size = sizeof(req);
    p[1].attr = QCOMTEE_UBUF_INPUT;
    p[1].ubuf.addr = rsp;
    p[1].ubuf.size = sizeof(rsp);
    p[2].attr = QCOMTEE_UBUF_INPUT;
    p[2].ubuf.addr = &emb;
    p[2].ubuf.size = sizeof(emb);
    p[3].attr = QCOMTEE_UBUF_INPUT;
    p[3].ubuf.addr = &is64;
    p[3].ubuf.size = sizeof(is64);
    p[4].attr = QCOMTEE_UBUF_OUTPUT;
    p[4].ubuf.addr = req;
    p[4].ubuf.size = sizeof(req);
    p[5].attr = QCOMTEE_UBUF_OUTPUT;
    p[5].ubuf.addr = rsp;
    p[5].ubuf.size = sizeof(rsp);
    p[6].attr = QCOMTEE_OBJREF_INPUT;
    p[6].object = b->obj;
    for (i = 7; i < 10; i++) {
        p[i].attr = QCOMTEE_OBJREF_INPUT;
        p[i].object = QCOMTEE_OBJECT_NULL;
    }
    /* IQSEEComCompat.sendRequest (op 0). */
    ret = qcomtee_object_invoke(t->priv, 0, p, 10, &result);
    if (ret || result) {
        say("sendRequest: ioctl %d, result %d", ret, result);
        return -EIO;
    }
    memcpy(status, rsp, sizeof(*status));
    return 0;
}

const struct tp_ops tp_qcomtee = { "qcomtee", qt_open, qt_close, qt_alloc, qt_release, qt_send };
