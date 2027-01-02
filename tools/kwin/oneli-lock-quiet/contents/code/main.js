// SPDX-License-Identifier: GPL-2.0-only
// A visible window can ask KWin to keep the screen on, and KWin grants it behind the lock
// screen too. A minimised one cannot [source: KWin idle_inhibition.cpp]. So the windows go down
// when the screen locks and come back in the same order when it unlocks.
// Nothing polls: it looks when a window appears or goes, as the lock screen's own does.

let resting = [], front = null, locked = false;
const LOOKS = [300, 1500];  // ms, KWin calls the screen locked a little after the window is there

function rest() {
    for (const w of workspace.stackingOrder) {
        if (w.normalWindow && w.minimizable && !w.minimized) {
            resting.push(w.internalId.toString());
            w.minimized = true;
        }
    }
}

function wake() {
    for (const w of workspace.stackingOrder) {
        if (w.internalId && resting.indexOf(w.internalId.toString()) >= 0)
            w.minimized = false;
    }
    for (const w of workspace.stackingOrder) {
        if (front && w.internalId && w.internalId.toString() === front && !w.minimized)
            workspace.activeWindow = w;
    }
    resting = [];
}

function told(now) {
    if (now === true) {
        if (!locked)
            print("oneli-lock-quiet: locked");
        locked = true;
        rest();
    } else if (now === false && locked) {
        locked = false;
        wake();
        print("oneli-lock-quiet: unlocked");
    }
}

function look() {
    callDBus("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver", "GetActive", told);
}

const timers = LOOKS.map(ms => {
    const t = new QTimer();
    t.interval = ms;
    t.singleShot = true;
    t.timeout.connect(look);
    return t;
});

function changed() {
    look();
    timers.forEach(t => t.start());
}

workspace.windowActivated.connect(w => {
    if (!locked && w && w.normalWindow)
        front = w.internalId.toString();
});
workspace.windowAdded.connect(changed);
workspace.windowRemoved.connect(changed);
