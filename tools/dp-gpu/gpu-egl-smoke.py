#!/usr/bin/env python3
"""Oneli DRM render-node / EGL GLES2 GPU smoke; Python standard library only.

Exit 0: hardware EGL renderer with verified pbuffer readback.
Exit 2: software fallback (distinct from broken GPU); 3: EGL/GL failure.
Exit 4: no render node; 5: framebuffer readback mismatch.
--selftest has no device, EGL or Mesa dependency.
"""
import argparse
import ctypes as C
import json
import os
import stat
import sys
import time

SOFTWARE = ("llvmpipe", "softpipe", "swrast", "lavapipe",
            "software rasterizer", "swiftshader", "kms_swrast")
EGL_NONE = 0x3038
EGL_RED_SIZE, EGL_GREEN_SIZE, EGL_BLUE_SIZE = 0x3024, 0x3023, 0x3022
EGL_SURFACE_TYPE, EGL_PBUFFER_BIT = 0x3033, 0x0001
EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT = 0x3040, 0x0004
EGL_WIDTH, EGL_HEIGHT, EGL_CONTEXT_CLIENT_VERSION = 0x3057, 0x3056, 0x3098
EGL_OPENGL_ES_API = 0x30A0
GL_RENDERER, GL_VENDOR, GL_VERSION = 0x1F01, 0x1F00, 0x1F02
GL_COLOR_BUFFER_BIT, GL_RGBA, GL_UNSIGNED_BYTE = 0x4000, 0x1908, 0x1401


def classify(renderer):
    return "software" if any(tag in renderer.lower() for tag in SOFTWARE) else "hardware_candidate"


def render_nodes(root="/dev/dri"):
    try:
        return [os.path.join(root, name) for name in sorted(os.listdir(root))
                if name.startswith("renderD") and
                stat.S_ISCHR(os.stat(os.path.join(root, name)).st_mode)]
    except (OSError, PermissionError):
        return []


def bind(dll, name, argtypes, restype):
    fn = getattr(dll, name)
    fn.argtypes, fn.restype = argtypes, restype
    return fn


def run(frames):
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    nodes = render_nodes()
    report = {"render_nodes": nodes, "frames_requested": frames,
              "egl_platform": os.environ["EGL_PLATFORM"],
              "classification": "unavailable"}
    if not nodes:
        return 4, report
    egl = C.CDLL("libEGL.so.1")
    gl = C.CDLL("libGLESv2.so.2")
    P, I, U, F = C.c_void_p, C.c_int, C.c_uint, C.c_float
    get_display = bind(egl, "eglGetDisplay", [P], P)
    initialize = bind(egl, "eglInitialize", [P, C.POINTER(I), C.POINTER(I)], U)
    bind_api = bind(egl, "eglBindAPI", [U], U)
    choose = bind(egl, "eglChooseConfig", [P, C.POINTER(I), C.POINTER(P),
                                          I, C.POINTER(I)], U)
    create_surface = bind(egl, "eglCreatePbufferSurface", [P, P, C.POINTER(I)], P)
    create_ctx = bind(egl, "eglCreateContext", [P, P, P, C.POINTER(I)], P)
    make_current = bind(egl, "eglMakeCurrent", [P, P, P, P], U)
    destroy_surface = bind(egl, "eglDestroySurface", [P, P], U)
    destroy_ctx = bind(egl, "eglDestroyContext", [P, P], U)
    terminate = bind(egl, "eglTerminate", [P], U)
    gl_string = bind(gl, "glGetString", [U], C.c_char_p)
    gl_clear_color = bind(gl, "glClearColor", [F, F, F, F], None)
    gl_clear = bind(gl, "glClear", [U], None)
    gl_read = bind(gl, "glReadPixels", [I, I, I, I, U, U, P], None)
    gl_finish = bind(gl, "glFinish", [], None)
    get_error = bind(gl, "glGetError", [], U)
    display = get_display(None)
    if not display:
        return 3, dict(report, error="eglGetDisplay")
    major, minor = I(), I()
    if not initialize(display, C.byref(major), C.byref(minor)):
        return 3, dict(report, error="eglInitialize")
    surface, ctx = None, None
    try:
        if not bind_api(EGL_OPENGL_ES_API):
            return 3, dict(report, error="eglBindAPI")
        attrs = (I * 11)(EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
                          EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
                          EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8,
                          EGL_BLUE_SIZE, 8, EGL_NONE)
        config, count = P(), I()
        if not choose(display, attrs, C.byref(config), 1, C.byref(count)) or count.value != 1:
            return 3, dict(report, error="eglChooseConfig")
        size = (I * 5)(EGL_WIDTH, 8, EGL_HEIGHT, 8, EGL_NONE)
        surface = create_surface(display, config, size)
        version = (I * 3)(EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE)
        ctx = create_ctx(display, config, None, version)
        if not surface or not ctx or not make_current(display, surface, surface, ctx):
            return 3, dict(report, error="eglCreateOrMakeCurrent")
        def getstr(x):
            return (gl_string(x) or b"").decode("utf-8", "replace")
        report.update(renderer=getstr(GL_RENDERER), vendor=getstr(GL_VENDOR),
                      gl_version=getstr(GL_VERSION),
                      egl_version="%d.%d" % (major.value, minor.value))
        report["classification"] = classify(report["renderer"])
        pix = (C.c_ubyte * 4)()
        started = time.monotonic()
        for n in range(frames):
            red = n & 1
            gl_clear_color(float(red), float(1 - red), 0.0, 1.0)
            gl_clear(GL_COLOR_BUFFER_BIT)
            gl_read(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, C.cast(pix, P))
            if get_error() != 0 or abs(pix[0] - 255 * red) > 1 or abs(pix[1] - 255 * (1 - red)) > 1:
                return 5, dict(report, error="pixel_readback", frame=n, pixel=list(pix))
        gl_finish()
        report["frames_verified"] = frames
        report["duration_seconds"] = round(time.monotonic() - started, 3)
        return (2 if report["classification"] == "software" else 0), report
    finally:
        if surface or ctx:
            make_current(display, None, None, None)
        if ctx:
            destroy_ctx(display, ctx)
        if surface:
            destroy_surface(display, surface)
        terminate(display)


def selftest():
    for text, expected in [("llvmpipe (LLVM 19)", "software"),
                           ("softpipe", "software"), ("zink (llvmpipe)", "software"),
                           ("Adreno (TM) 730", "hardware_candidate"),
                           ("FD730", "hardware_candidate")]:
        assert classify(text) == expected
    assert not render_nodes("/nonexistent/no-render-nodes")
    print("GPU_EGL_CLASSIFICATION_SELFTEST_PASS")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frames", type=int, default=600)
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()
    if args.selftest:
        selftest()
        return 0
    if args.frames < 1 or args.frames > 100000:
        p.error("frames must be 1..100000")
    try:
        rc, report = run(args.frames)
    except (OSError, AttributeError) as exc:
        rc, report = 3, {"error": type(exc).__name__, "detail": str(exc)}
    print(json.dumps(report, sort_keys=True))
    return rc


if __name__ == "__main__":
    sys.exit(main())
