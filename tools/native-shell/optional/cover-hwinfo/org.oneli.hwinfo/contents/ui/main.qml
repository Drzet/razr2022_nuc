// SPDX-License-Identifier: GPL-2.0-only
// Hardware info for the oneli cover screen, 800x573. Everything scales with the
// widget, so the KDE screen scale does not matter.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // Size when it is added: the whole screen. Plasma ignores the size given to addWidget.
    width: Plasmoid.containment.screenGeometry.width
    height: Plasmoid.containment.screenGeometry.height

    property var d: null            // newest sample
    property var load: []           // percent: all, core 0 .. 7
    property var net: [null, null]  // bytes per second: down, up
    property var battery: ({ pct: null, v: null, a: null, usb: null, usb_v: null })
    property int ticks: 0
    property double got: 0
    property bool dead: true

    readonly property color fg: "#c8c8c8"
    readonly property color soft: "#7d8590"
    readonly property color track: "#22262b"
    readonly property color ok: "#4fa3a5"
    readonly property color warm: "#d19a3f"
    readonly property color hot: "#e0524d"

    readonly property string helper: decodeURIComponent(Qt.resolvedUrl("../code/hwinfo.py").toString().replace("file://", ""))

    function f(v, digits, unit) { return v === null || v === undefined || isNaN(v) ? "--" : v.toFixed(digits) + (unit || "") }
    // Chip: board limits. Batteries and surface: the 45 C stop line of the monitor.
    function chip(v) { return v === null || v === undefined ? soft : v >= 90 ? hot : v >= 75 ? warm : fg }
    function pack(v) { return v === null || v === undefined ? soft : v >= 45 ? hot : v >= 40 ? warm : fg }
    function rate(v) { return v === null ? "--" : v >= 1e6 ? (v / 1e6).toFixed(1) + " MB/s" : (v / 1e3).toFixed(0) + " kB/s" }
    // Battery side only. Without a charger that is the whole phone, with one it is not.
    function power(b) {
        if (b.v === null || b.a === null) return "--"
        var way = b.a > 0 ? "into battery" : b.usb === false ? "used" : "from battery"
        return f(Math.abs(b.v * b.a), 1, " W ") + way + "   " + f(b.v, 2, " V") + "   " + f(Math.abs(b.a), 2, " A") + (b.usb && b.usb_v ? "   USB " + f(b.usb_v, 1, " V") : "")
    }
    function span(s) { var h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return h >= 24 ? Math.floor(h / 24) + "d " + h % 24 + "h" : h + "h " + m + "m" }

    function take(s) {
        var n
        try { n = JSON.parse(s) } catch (e) { return }
        if (d && n.t > d.t) {
            if (d.cpu.length === n.cpu.length)
                load = n.cpu.map(function (c, i) { var t = c[1] - d.cpu[i][1]; return t > 0 ? 100 * (1 - (c[0] - d.cpu[i][0]) / t) : 0 })
            net = n.net && d.net && n.net[0] === d.net[0] ? [1, 2].map(function (i) { return Math.max(0, (n.net[i] - d.net[i]) / (n.t - d.t)) }) : [null, null]
        }
        if (n.battery) battery = n.battery
        d = n
        got = Date.now()
        dead = false
    }

    P5Support.DataSource {
        id: run
        engine: "executable"
        onNewData: function (source, data) { disconnectSource(source); root.take(data.stdout) }
    }
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            if (Date.now() - root.got > 10000) root.dead = true
            if (run.connectedSources.length > 0 && root.ticks % 10) { root.ticks++; return }
            run.connectedSources = []
            run.connectSource("python3 -I -S '" + root.helper + "'" + (root.ticks % 5 ? "" : " --slow"))
            root.ticks++
        }
    }

    component Txt: Text { color: root.fg; font.family: "Noto Sans"; font.features: { "tnum": 1 } }
    component Bar: Rectangle {
        property real value: 0
        property color tint: root.ok
        color: root.track; radius: height / 2
        Rectangle { height: parent.height; radius: parent.radius; color: parent.tint; width: parent.width * Math.max(0, Math.min(1, parent.value || 0)) }
    }

    fullRepresentation: Rectangle {
        id: page
        color: "black"
        Layout.minimumWidth: 200; Layout.minimumHeight: 143
        readonly property real u: Math.min(width / 800, height / 573)

        component Big: Column {
            property string name
            property string value
            property string note
            property color tint: root.fg
            Layout.fillWidth: true; Layout.preferredWidth: 1
            Txt { text: parent.name; color: root.soft; font.pixelSize: 22 * page.u }
            Txt { text: parent.value; color: parent.tint; font.pixelSize: 66 * page.u; font.weight: Font.Light; lineHeight: 0.9 }
            Txt { text: parent.note; color: root.soft; font.pixelSize: 22 * page.u }
        }
        component Line: RowLayout {
            property string name
            property string value
            property real part: 0
            property color tint: root.fg
            property color fill: root.ok
            Layout.fillWidth: true
            spacing: 14 * page.u
            Txt { text: parent.name; color: root.soft; font.pixelSize: 24 * page.u; Layout.preferredWidth: 80 * page.u }
            Bar { value: parent.part; tint: parent.fill; Layout.preferredWidth: 150 * page.u; Layout.preferredHeight: 10 * page.u }
            Txt { text: parent.value; color: parent.tint; font.pixelSize: 24 * page.u; Layout.fillWidth: true; elide: Text.ElideRight }
        }

        ColumnLayout {
            id: body
            // OLED: the whole picture wanders by up to 10 px, one step a minute.
            property int step: 0
            Timer { interval: 60000; running: true; repeat: true; onTriggered: body.step = (body.step + 1) % 80 }
            x: (34 + 10 * Math.cos(step * Math.PI / 8)) * page.u + (page.width - 800 * page.u) / 2
            y: (22 + 10 * Math.sin(step * Math.PI / 5)) * page.u + (page.height - 573 * page.u) / 2
            width: 732 * page.u; height: 529 * page.u
            spacing: 9 * page.u
            opacity: root.dead ? 0.35 : 1

            RowLayout {
                Layout.fillWidth: true
                Txt { id: clock; font.pixelSize: 28 * page.u; Timer { interval: 1000; running: true; repeat: true; triggeredOnStart: true; onTriggered: clock.text = Qt.formatDateTime(new Date(), "ddd d MMM  HH:mm") } }
                Item { Layout.fillWidth: true }
                Txt { color: root.soft; font.pixelSize: 24 * page.u; text: root.dead ? "no data" : root.d.logs[0] && root.d.logs[1] ? "up " + root.span(root.d.uptime) : "monitor log stopped" }
            }

            RowLayout {
                Layout.fillWidth: true
                Big {
                    readonly property var k: root.d ? root.d.clock : null
                    readonly property bool slowed: !!k && k.some(function (c) { return c.events > 0 || (c.cap !== null && c.cap < c.max) })
                    name: "CPU"; value: root.d ? root.f(root.d.temp.cpu, 0, "°") : "--"; tint: root.d ? root.chip(root.d.temp.cpu) : root.soft
                    note: root.f(root.load[0], 0, " %") + (slowed ? "  throttled" : "")
                }
                Big {
                    name: "GPU"; value: root.d ? root.f(root.d.temp.gpu, 0, "°") : "--"; tint: root.d ? root.chip(root.d.temp.gpu) : root.soft
                    note: !root.d || root.d.gpu.busy === null ? "--" : root.d.gpu.real === null ? "idle" : root.f(root.d.gpu.busy, 0, " %  ") + root.f(root.d.gpu.real, 0, " MHz")
                }
                Big {
                    name: "Surface"; value: root.d ? root.f(root.d.surface, 0, "°") : "--"; tint: root.d ? root.pack(root.d.surface) : root.soft
                    note: "estimate"
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 22 * page.u
                Repeater {
                    model: [[0, 4], [4, 3], [7, 1]]
                    ColumnLayout {
                        id: cluster
                        required property var modelData
                        required property int index
                        readonly property var k: root.d ? root.d.clock[index] : null
                        Layout.fillWidth: true; Layout.preferredWidth: modelData[1] + 1.2
                        spacing: 6 * page.u
                        RowLayout {
                            spacing: 6 * page.u
                            Repeater {
                                model: cluster.modelData[1]
                                Rectangle {
                                    required property int index
                                    readonly property real part: (root.load[1 + cluster.modelData[0] + index] || 0) / 100
                                    Layout.fillWidth: true; Layout.preferredHeight: 58 * page.u
                                    color: root.track; radius: 4 * page.u
                                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; radius: parent.radius; height: parent.height * Math.min(1, parent.part); color: root.ok }
                                }
                            }
                        }
                        Txt { color: root.soft; font.pixelSize: 20 * page.u; text: cluster.k && cluster.k.real !== null ? (cluster.k.real / 1000).toFixed(2) + " GHz" : "--" }
                    }
                }
            }

            RowLayout {
                spacing: 14 * page.u
                Txt { text: "Power"; color: root.soft; font.pixelSize: 24 * page.u; Layout.preferredWidth: 80 * page.u }
                Txt { font.pixelSize: 24 * page.u; text: root.power(root.battery) }
            }
            Line { name: "Main"; part: root.battery.pct / 100; tint: root.d ? root.pack(root.d.main.c) : root.soft
                value: root.f(root.battery.pct, 0, " %") + "   " + (root.d ? root.f(root.d.main.c, 1, "°") : "--") }
            Line { name: "Flip"; part: root.d && root.d.flip.pct !== null ? root.d.flip.pct / 100 : 0; tint: root.d ? root.pack(root.d.flip.c) : root.soft
                value: root.d ? root.f(root.d.flip.pct, 0, " %") + "   " + root.f(root.d.flip.c, 1, "°") + "   " + root.f(root.d.flip.ma, 0, " mA") : "--" }
            Line { name: "RAM"; part: root.d ? root.d.mem[0] / root.d.mem[1] : 0
                value: root.d ? root.f(root.d.mem[0], 1) + " of " + root.f(root.d.mem[1], 1, " GB") + "      Disk " + root.f(root.d.disk[0], 0) + " of " + root.f(root.d.disk[1], 0, " GB") : "--" }
            RowLayout {
                spacing: 14 * page.u
                Txt { text: "Net"; color: root.soft; font.pixelSize: 24 * page.u; Layout.preferredWidth: 80 * page.u }
                Txt { font.pixelSize: 24 * page.u; text: root.d && root.d.net ? "↓ " + root.rate(root.net[0]) + "   ↑ " + root.rate(root.net[1]) + "   " + root.d.net[0] : "no network" }
            }
            Item { Layout.fillHeight: true }
        }
    }
}
