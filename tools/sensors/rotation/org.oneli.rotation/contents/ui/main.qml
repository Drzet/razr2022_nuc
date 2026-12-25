// SPDX-License-Identifier: GPL-2.0-only
// A tap locks the picture as it is, the next one lets it turn again. Like KDE's own button
// for the screen keyboard. The state is always the one of oneli-orientation.service: asked
// after every tap, when the service comes or goes, and every few seconds, because Plasma 6.3
// has no signals from D-Bus for widgets.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root
    property string locked: ""      // "true", "false", or empty: no answer
    property string problem: ""     // why the last tap did nothing
    property int asked: 0           // number of the newest question, older answers do not count
    property bool busy: false

    Plasmoid.icon: locked == "true" ? "rotation-locked-portrait" : "rotation-allowed"
    Plasmoid.title: "Screen rotation"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    toolTipMainText: "Screen rotation"
    toolTipSubText: problem != "" ? problem : locked == "true" ? "Locked. Tap to let it turn"
        : locked == "false" ? "Turns with the phone. Tap to lock" : "Not available"

    function send(iface, member, args, signature, done) {
        const reply = DBus.SystemBus.asyncCall({
            service: "net.hadess.SensorProxy", path: "/net/hadess/SensorProxy",
            iface: iface, member: member, arguments: args, signature: signature
        })
        const end = () => { done(reply); reply.destroy() }
        if (reply.isFinished)
            end()
        else
            reply.finished.connect(end)
    }
    function ask() {
        const mine = ++asked
        if (!service.registered) {
            locked = ""
            return
        }
        send("org.freedesktop.DBus.Properties", "Get", [new DBus.string("org.oneli.Rotation"), new DBus.string("Locked")], "(ss)", reply => {
            if (mine != root.asked)
                return
            root.locked = reply.isError ? "" : String(reply.value) == "true" ? "true" : "false"
        })
    }
    function tap() {
        if (busy)
            return
        if (locked == "") {
            ask()
            return
        }
        busy = true
        problem = ""
        send("org.oneli.Rotation", "Lock", [new DBus.bool(locked == "false")], "(b)", reply => {
            root.busy = false
            if (reply.isError) {
                root.problem = reply.error.message
                forget.restart()
            }
            root.ask()
        })
    }
    Plasmoid.onActivated: tap()

    DBus.DBusServiceWatcher {
        id: service
        busType: DBus.BusType.System
        watchedService: "net.hadess.SensorProxy"
        onRegisteredChanged: { root.busy = false; root.ask() }
    }
    Timer { interval: 3000; repeat: true; running: true; triggeredOnStart: true; onTriggered: if (!root.busy) root.ask() }
    Timer { id: forget; interval: 6000; onTriggered: root.problem = "" }

    preferredRepresentation: fullRepresentation
    fullRepresentation: Kirigami.Icon {
        source: Plasmoid.icon
        active: mouse.containsMouse
        opacity: root.locked == "" ? 0.4 : 1
        activeFocusOnTab: true
        Keys.onPressed: event => {
            if ([Qt.Key_Space, Qt.Key_Enter, Qt.Key_Return, Qt.Key_Select].includes(event.key))
                Plasmoid.activated()
        }
        Accessible.name: root.toolTipMainText
        Accessible.description: root.toolTipSubText
        Accessible.role: Accessible.Button
        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: Plasmoid.activated()
        }
        Kirigami.Icon {
            anchors { right: parent.right; bottom: parent.bottom }
            width: Kirigami.Units.iconSizes.small
            height: width
            visible: root.problem != ""
            source: "emblem-warning"
        }
    }
}
