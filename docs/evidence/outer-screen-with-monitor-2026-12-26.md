# Outer screen on although the phone is open, with a monitor · 26 December 2026

On `margay1`, docked with a monitor, phone in use on its inner screen (owner's logs, 14:53 and 14:54).

- **All three screens were on:** DP-1, DSI-1 and DSI-2. The outer one should be off.
- **Cause [source]:** `oneli-fold` acts only when the fold line changes. A newly connected monitor makes KDE load the layout for that set of screens, there with the outer screen on.
- **Effect:** monitor's USB hub at 1039 s. At 1104.7 s both phone screens lost a picture, "link restarted after a lost picture". At 1135.7 s errors on the outer screen's link, from 1136.0 s "ctl start interrupt wait failed" on intf2, 1620 times by 14:54, 84 ms each.
- **Switched off** with `kscreen-doctor output.DSI-2.disable` (owner, 15:00). Whether the errors ended was not reported.
- **Not known:** why the outer screen stops taking pictures with three screens on. Whether the screen's short blink belongs to it.
- **Not related:** the wireless mouse stopped for seconds. With its cable, and close to its receiver, it runs well: 2.4 GHz interference at the dock.
