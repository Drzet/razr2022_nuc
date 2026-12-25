// SPDX-License-Identifier: GPL-2.0-only
// A tap locks the picture as it is, the next one lets it turn again. Like KDE's own button
// for the screen keyboard. Asks oneli-orientation.service, which remembers the choice.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root
    property string locked: ""      // "true", "false", or empty: no answer
    readonly property string bus: "busctl --system --timeout=3 "
    readonly property string at: " net.hadess.SensorProxy /net/hadess/SensorProxy org.oneli.Rotation "
    readonly property string ask: bus + "get-property" + at + "Locked"

    Plasmoid.icon: locked == "true" ? "rotation-locked-portrait" : "rotation-allowed"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    toolTipMainText: "Screen rotation"
    toolTipSubText: locked == "true" ? "Locked. Tap to let it turn" : locked == "false" ? "Turns with the phone. Tap to lock" : "Not available"

    function tap() {
        if (!run.connectedSources.length)
            run.connectSource((locked == "" ? "" : bus + "call" + at + "Lock b " + (locked == "true" ? "false" : "true") + " && ") + ask)
    }
    Plasmoid.onActivated: tap()

    P5Support.DataSource {
        id: run
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source)
            const m = String(data.stdout).match(/b (true|false)/)
            root.locked = m ? m[1] : ""
        }
    }
    // At the start, and until the service answers
    Timer {
        interval: 5000; repeat: true; triggeredOnStart: true; running: root.locked == ""
        onTriggered: if (!run.connectedSources.length) run.connectSource(root.ask)
    }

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
    }
}
