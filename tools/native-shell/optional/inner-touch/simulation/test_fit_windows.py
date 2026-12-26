#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""fit-windows.js in a real Qt script engine (pip install PySide6-Essentials) with stand-ins
for KWin's workspace and windows."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Property, QCoreApplication, QObject, QRectF, Signal, Slot
from PySide6.QtQml import QJSEngine


class Window(QObject):
    def __init__(self, g, **k):
        super().__init__()
        self.g, self.sets, self.k = QRectF(*g), 0, dict(dict(managed=True, normalWindow=True), **k)

    def read(self):
        return self.g

    def write(self, g):
        self.g, self.sets = QRectF(g), self.sets + 1
    frameGeometry = Property(QRectF, read, write)
for n in ("managed", "specialWindow", "fullScreen", "move", "resize", "normalWindow", "dialog"):
    setattr(Window, n, None)
Window = type("Window", (Window,), {n: Property(bool, lambda s, n=n: s.k.get(n, False)) for n in ("managed", "specialWindow", "fullScreen", "move", "resize", "normalWindow", "dialog")})


class Workspace(QObject):
    virtualScreenGeometryChanged, windowAdded = Signal(), Signal()
    area, all = QRectF(0, 38, 1200, 458), []

    @Slot(int, QObject, result=QRectF)
    def clientArea(self, _, w):
        return self.area

    @Slot(result="QVariantList")
    def windowList(self):
        return self.all


app, js, ws = QCoreApplication(sys.argv), QJSEngine(), Workspace()
js.globalObject().setProperty("workspace", js.newQObject(ws))
js.evaluate("var KWin = {MaximizeArea: 2}, T = null; function QTimer() { T = this; this.n = 0; this.start = () => this.n++; this.timeout = {connect: f => this.f = f}; }")
cases = {"wide": Window((300, 60, 900, 400)), "half out": Window((1000, 300, 300, 150)), "fits": Window((10, 50, 200, 200)),
         "full screen": Window((0, 0, 1200, 540), fullScreen=True), "taskbar": Window((0, 1160, 1200, 40), specialWindow=True), "dialog": Window((800, 100, 300, 200), normalWindow=False, dialog=True)}
ws.all = list(cases.values())
r = js.evaluate(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fit-windows.js")).read())
assert not r.isError(), r.toString()
ws.area = QRectF(0, 38, 540, 1118)      # turned upright
ws.virtualScreenGeometryChanged.emit()
assert js.evaluate("T.n").toInt() == 2
for _ in 1, 2:
    r = js.evaluate("T.f()")
    assert not r.isError(), r.toString()
want = {"wide": (0, 60, 540, 400, 1), "half out": (240, 300, 300, 150, 1), "fits": (10, 50, 200, 200, 0),
        "full screen": (0, 0, 1200, 540, 0), "taskbar": (0, 1160, 1200, 40, 0), "dialog": (240, 100, 300, 200, 1)}
for n, w in cases.items():
    got = (*w.g.getRect(), w.sets)
    assert got == want[n], (n, got, want[n])
print("ok: %d windows after turning, each moved once at most" % len(cases))
