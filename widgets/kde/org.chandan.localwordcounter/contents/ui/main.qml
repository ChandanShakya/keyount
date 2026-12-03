import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.components 3.0 as PC3
import org.kde.kirigami as Kirigami

// Local Word Counter — KDE Plasma 6 panel widget.
// Resource use: one tiny `wordcount json` (bash+cat, no Python) every
// 30 seconds. No network. Click the panel text to open details,
// use Pause/Resume there for passwords / private typing.
PlasmoidItem {
    id: root

    property int words: 0
    property int keys: 0
    property int chars: 0
    property int backspaces: 0
    property int clicks: 0
    property int activeSeconds: 0
    property int bestBurstWpm: 0
    property int goalWords: 0
    property string day: ""
    property bool paused: false
    property var hourlyWords: []
    readonly property int hourlyMax: hourlyWords.length ? Math.max.apply(null, hourlyWords.concat([1])) : 1

    readonly property int wpm: activeSeconds > 0 ? Math.round(words / (activeSeconds / 60)) : 0
    readonly property int goalPct: goalWords > 0 ? Math.min(100, Math.round(words * 100 / goalWords)) : 0

    readonly property string jsonCmd: "$HOME/.local/bin/wordcount json"
    readonly property string goalCmd: "cat $HOME/.config/local-wordcounter/config.json 2>/dev/null || echo '{}'"
    readonly property string pauseCmd: "$HOME/.local/bin/wordcount pause"
    readonly property string resumeCmd: "$HOME/.local/bin/wordcount resume"
    readonly property string pauseCheckCmd: "test -f $HOME/.local/share/local-wordcounter/PAUSED && echo paused || echo running"

    function applyJson(data) {
        try {
            const d = JSON.parse(String(data.stdout ?? "{}"))
            root.day = d.date ?? ""
            root.words = d.words ?? 0
            root.keys = d.keys ?? 0
            root.chars = d.chars ?? 0
            root.backspaces = d.backspaces ?? 0
            root.clicks = d.mouse_clicks ?? 0
            root.activeSeconds = d.active_seconds ?? 0
            root.bestBurstWpm = d.best_burst_wpm ?? 0
            root.hourlyWords = d.hourly_words ?? []
        } catch (e) {
            // No data yet today: keep zeros.
        }
    }

    // Plasma 6: DataSource lives in org.kde.plasma.plasma5support.
    Plasma5Support.DataSource {
        id: runner
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
        }
        function exec(cmd) {
            disconnectSource(cmd)
            connectSource(cmd)
        }
    }

    Plasma5Support.DataSource {
        id: status
        engine: "executable"
        interval: 30000
        connectedSources: [root.jsonCmd]
        onNewData: (source, data) => root.applyJson(data)
    }

    // One-shot source for the Refresh button / popup open. The command
    // gets a unique "# <timestamp>" suffix per click: the executable
    // engine shares sources by name, so reusing the interval source's
    // exact command string can attach to its cached data instead of
    // running fresh. A unique name guarantees execution per click.
    Plasma5Support.DataSource {
        id: manual
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            root.applyJson(data)
        }
        function exec(cmd) {
            connectSource(cmd + " # " + Date.now())
        }
    }

    onExpandedChanged: {
        if (expanded) manual.exec(root.jsonCmd)
    }

    Plasma5Support.DataSource {
        id: goalStatus
        engine: "executable"
        interval: 30000
        connectedSources: [root.goalCmd]
        onNewData: (source, data) => {
            try {
                const d = JSON.parse(String(data.stdout ?? "{}"))
                root.goalWords = d.daily_goal_words ?? 0
            } catch (e) {
                root.goalWords = 0
            }
        }
    }

    Plasma5Support.DataSource {
        id: pauseStatus
        engine: "executable"
        interval: 30000
        connectedSources: [root.pauseCheckCmd]
        onNewData: (source, data) => {
            root.paused = String(data.stdout ?? "").trim() === "paused"
        }
    }

    compactRepresentation: Item {
        implicitWidth: row.implicitWidth + Kirigami.Units.smallSpacing * 2
        implicitHeight: row.implicitHeight

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Icon {
                source: "input-keyboard"
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: Kirigami.Units.iconSizes.small
                opacity: root.paused ? 0.4 : 1.0
            }
            PC3.Label {
                text: root.words.toLocaleString(Qt.locale(), "f", 0) + (root.paused ? " ⏸" : "")
            }
        }

        MouseArea {
            anchors.fill: parent
            onClicked: root.expanded = !root.expanded
        }
    }

    fullRepresentation: Item {
        implicitWidth: Kirigami.Units.gridUnit * 14
        implicitHeight: Kirigami.Units.gridUnit * 14

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.smallSpacing

            PC3.Label {
                text: "Words typed today"
                font.bold: true
            }
            PC3.Label {
                text: root.words.toLocaleString(Qt.locale(), "f", 0) + " words"
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.6
            }
            PC3.Label { text: root.day }
            PC3.Label { text: "Keys: " + root.keys.toLocaleString(Qt.locale(), "f", 0) }
            PC3.Label { text: "Chars: " + root.chars.toLocaleString(Qt.locale(), "f", 0) }
            PC3.Label { text: "Backspaces: " + root.backspaces.toLocaleString(Qt.locale(), "f", 0) }
            PC3.Label { text: "Mouse clicks: " + root.clicks.toLocaleString(Qt.locale(), "f", 0) }
            PC3.Label { text: "Active typing: " + Math.round(root.activeSeconds / 60) + " min  •  " + root.wpm + " WPM" }
            PC3.Label { text: "Best burst: " + root.bestBurstWpm + " WPM" }
            PC3.Label {
                text: "Words per hour"
                font.bold: true
            }
            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 3
                spacing: 1
                Repeater {
                    model: root.hourlyWords
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignBottom
                        height: Math.max(2, parent.height * modelData / root.hourlyMax)
                        color: Kirigami.Theme.highlightColor
                        opacity: index === new Date().getHours() ? 1.0 : 0.55
                        PC3.ToolTip.visible: barHover.hovered
                        PC3.ToolTip.text: String(index).padStart(2, "0") + ":00 — " + modelData + " words"
                        HoverHandler { id: barHover }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                PC3.Label { text: "00"; Layout.fillWidth: true; opacity: 0.7 }
                PC3.Label { text: "06"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; opacity: 0.7 }
                PC3.Label { text: "12"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; opacity: 0.7 }
                PC3.Label { text: "18"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; opacity: 0.7 }
                PC3.Label { text: "23"; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; opacity: 0.7 }
            }
            PC3.Label {
                visible: root.goalWords > 0
                text: "Goal: " + root.goalPct + "% of " + root.goalWords.toLocaleString(Qt.locale(), "f", 0) + " words"
            }
            PC3.ProgressBar {
                visible: root.goalWords > 0
                Layout.fillWidth: true
                from: 0
                to: 100
                value: root.goalPct
            }
            PC3.Label {
                text: root.paused ? "Paused — not counting" : "Counting locally only. No network."
                opacity: 0.7
            }

            RowLayout {
                PC3.Button {
                    text: root.paused ? "Resume" : "Pause"
                    onClicked: {
                        runner.exec(root.paused ? root.resumeCmd : root.pauseCmd)
                        root.paused = !root.paused
                    }
                }
                PC3.Button {
                    text: "Refresh"
                    onClicked: manual.exec(root.jsonCmd)
                }
            }
            Item { Layout.fillHeight: true }
        }
    }
}
