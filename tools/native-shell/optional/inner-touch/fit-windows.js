// SPDX-License-Identifier: GPL-2.0-only
// KWin script for a small screen that is turned: KWin only keeps a part of every window
// on the screen. This one makes too large windows smaller and moves them completely onto
// it, after the screen has turned or changed its scale, and when a window opens.
function fit(w) {
    if (!w || !w.managed || w.specialWindow || w.fullScreen || w.move || w.resize || !(w.normalWindow || w.dialog))
        return;
    const a = workspace.clientArea(KWin.MaximizeArea, w), g = w.frameGeometry;
    const wide = Math.min(g.width, a.width), high = Math.min(g.height, a.height);
    const x = Math.max(a.x, Math.min(g.x, a.x + a.width - wide));
    const y = Math.max(a.y, Math.min(g.y, a.y + a.height - high));
    if (x == g.x && y == g.y && wide == g.width && high == g.height)
        return;
    // A copy, so that the window gets one new geometry and not four
    const to = workspace.clientArea(KWin.MaximizeArea, w);
    to.x = x; to.y = y; to.width = wide; to.height = high;
    w.frameGeometry = to;
}
// The taskbar takes its new place a moment after the screen
const later = new QTimer();
later.interval = 600;
later.singleShot = true;
later.timeout.connect(() => workspace.windowList().forEach(fit));
workspace.virtualScreenGeometryChanged.connect(() => later.start());
workspace.windowAdded.connect(() => later.start());
later.start();
