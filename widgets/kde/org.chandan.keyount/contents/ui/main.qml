import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.components 3.0 as PC3
import org.kde.kirigami as Kirigami

// Keyount — KDE Plasma 6 panel widget.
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

    // History chart: 0 = today (hourly), 1 = 3 days, 2 = 7 days, 3 = 30 days
    property var history: []
    property int chartView: 0
    readonly property var chartData: chartView === 0 ? hourlyWords
        : history.slice(chartView === 1 ? -3 : chartView === 2 ? -7 : -30).map(function(d) { return d.words })
    readonly property int chartMax: chartData.length ? Math.max.apply(null, chartData.concat([1])) : 1
    readonly property int yesterdayWords: history.length >= 2 ? history[history.length - 2].words : 0

    function barLabel(i) {
        if (chartView === 0) return String(i).padStart(2, "0") + ":00 — " + chartData[i] + " words"
        var slice = history.slice(chartView === 1 ? -3 : chartView === 2 ? -7 : -30)
        var d = slice[i]
        return d ? d.date + " — " + d.words + " words" : ""
    }
    function peakLabel() {
        if (!chartData.length || chartMax <= 1) return ""
        var i = chartData.indexOf(chartMax)
        if (chartView === 0) return "peak " + chartMax + " at " + String(i).padStart(2, "0") + ":00"
        var slice = history.slice(chartView === 1 ? -3 : chartView === 2 ? -7 : -30)
        return slice[i] ? "peak " + chartMax + " on " + slice[i].date.slice(5) : ""
    }
    function axisLabel(pos) {
        // pos: 0 = first, 1 = middle, 2 = last (daily views)
        var slice = history.slice(chartView === 1 ? -3 : chartView === 2 ? -7 : -30)
        if (!slice.length) return ""
        var d = pos === 0 ? slice[0] : pos === 2 ? slice[slice.length - 1] : slice[Math.floor(slice.length / 2)]
        return d ? d.date.slice(5) : ""
    }

    component StatTile: Rectangle {
        property string value: ""
        property string label: ""
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.4
        radius: 6
        color: Kirigami.Theme.alternateBackgroundColor
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing
            spacing: 0
            PC3.Label {
                text: parent.parent.value
                font.bold: true
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.15
            }
            PC3.Label {
                text: parent.parent.label
                color: Kirigami.Theme.disabledTextColor
                font.pointSize: Kirigami.Theme.smallFont.pointSize
            }
        }
    }

    readonly property int wpm: activeSeconds > 0 ? Math.round(words / (activeSeconds / 60)) : 0
    readonly property int goalPct: goalWords > 0 ? Math.min(100, Math.round(words * 100 / goalWords)) : 0

    readonly property string jsonCmd: "$HOME/.local/bin/wordcount json"
    readonly property string historyCmd: "$HOME/.local/bin/wordcount history-json"
    readonly property string goalCmd: "cat $HOME/.config/keyount/config.json 2>/dev/null || echo '{}'"
    readonly property string pauseCmd: "$HOME/.local/bin/wordcount pause"
    readonly property string resumeCmd: "$HOME/.local/bin/wordcount resume"
    readonly property string pauseCheckCmd: "test -f $HOME/.local/share/keyount/PAUSED && echo paused || echo running"
    readonly property string reportCmd: "$HOME/.local/bin/wordcount report && xdg-open $HOME/.local/share/keyount/report.html"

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

    // One-shot history fetch (last 31 days) for the range charts.
    Plasma5Support.DataSource {
        id: hist
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            try {
                root.history = JSON.parse(String(data.stdout ?? "[]"))
            } catch (e) {
                root.history = []
            }
        }
        function exec(cmd) {
            connectSource(cmd + " # " + Date.now())
        }
    }

    onExpandedChanged: {
        if (expanded) {
            manual.exec(root.jsonCmd)
            hist.exec(root.historyCmd)
        }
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
        implicitWidth: row.implicitWidth + Kirigami.Units.smallSpacing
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
        implicitWidth: Kirigami.Units.gridUnit * 16
        implicitHeight: Kirigami.Units.gridUnit * 18

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.smallSpacing

            // Header: big count left, date right
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    spacing: 0
                    PC3.Label {
                        text: "WORDS TYPED TODAY"
                        color: Kirigami.Theme.disabledTextColor
                        font.pointSize: Kirigami.Theme.smallFont.pointSize
                        font.bold: true
                    }
                    PC3.Label {
                        text: root.words.toLocaleString(Qt.locale(), "f", 0)
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2
                        font.bold: true
                    }
                }
                Item { Layout.fillWidth: true }
                ColumnLayout {
                    spacing: 0
                    Layout.alignment: Qt.AlignTop
                    PC3.Label {
                        text: root.day
                        color: Kirigami.Theme.disabledTextColor
                        Layout.alignment: Qt.AlignRight
                    }
                    PC3.Label {
                        visible: root.history.length >= 2
                        text: "Yesterday: " + root.yesterdayWords.toLocaleString(Qt.locale(), "f", 0)
                        color: Kirigami.Theme.disabledTextColor
                        font.pointSize: Kirigami.Theme.smallFont.pointSize
                        Layout.alignment: Qt.AlignRight
                    }
                }
            }

            PC3.Label {
                visible: root.paused
                text: "⏸ Paused — not counting"
                color: Kirigami.Theme.highlightColor
                font.bold: true
            }

            // Stat tiles
            GridLayout {
                Layout.fillWidth: true
                columns: 3
                columnSpacing: Kirigami.Units.smallSpacing
                rowSpacing: Kirigami.Units.smallSpacing

                StatTile { value: root.keys.toLocaleString(Qt.locale(), "f", 0); label: "Keys" }
                StatTile { value: root.chars.toLocaleString(Qt.locale(), "f", 0); label: "Chars" }
                StatTile { value: root.backspaces.toLocaleString(Qt.locale(), "f", 0); label: "Backspaces" }
                StatTile { value: root.clicks.toLocaleString(Qt.locale(), "f", 0); label: "Mouse clicks" }
                StatTile { value: Math.round(root.activeSeconds / 60) + " min"; label: "Active • " + root.wpm + " WPM" }
                StatTile { value: root.bestBurstWpm + " WPM"; label: "Best burst" }
            }

            // Hourly chart card
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 7.2
                radius: 6
                color: Kirigami.Theme.alternateBackgroundColor
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing
                    spacing: Kirigami.Units.smallSpacing
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            spacing: 0
                            PC3.Label {
                                text: root.chartView === 0 ? "Words per hour" : "Words per day"
                                font.bold: true
                                font.pointSize: Kirigami.Theme.smallFont.pointSize
                            }
                            PC3.Label {
                                text: root.peakLabel()
                                color: Kirigami.Theme.disabledTextColor
                                font.pointSize: Kirigami.Theme.smallFont.pointSize
                            }
                        }
                        Item { Layout.fillWidth: true }
                        PC3.Button { text: "Today"; checkable: true; checked: root.chartView === 0; onClicked: root.chartView = 0 }
                        PC3.Button { text: "3d"; checkable: true; checked: root.chartView === 1; onClicked: root.chartView = 1 }
                        PC3.Button { text: "7d"; checkable: true; checked: root.chartView === 2; onClicked: root.chartView = 2 }
                        PC3.Button { text: "30d"; checkable: true; checked: root.chartView === 3; onClicked: root.chartView = 3 }
                    }
                    // Bars are positioned manually (not via RowLayout):
                    // layout-managed `height` bindings get overridden
                    // by the layout, which flattened every bar to the
                    // 3px minimum.
                    Item {
                        id: chartArea
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        readonly property real barSpacing: 2
                        readonly property real barWidth: root.chartData.length
                            ? Math.max(2, (width - barSpacing * (root.chartData.length - 1)) / root.chartData.length)
                            : 2
                        Repeater {
                            model: root.chartData
                            delegate: Rectangle {
                                x: index * (chartArea.barWidth + chartArea.barSpacing)
                                width: chartArea.barWidth
                                height: Math.max(3, chartArea.height * modelData / root.chartMax)
                                y: chartArea.height - height
                                radius: 2
                                color: Kirigami.Theme.highlightColor
                                opacity: (root.chartView === 0 ? index === new Date().getHours() : index === root.chartData.length - 1) ? 1.0 : 0.5
                                PC3.ToolTip.visible: barHover.hovered
                                PC3.ToolTip.text: root.barLabel(index)
                                HoverHandler { id: barHover }
                            }
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 1
                        color: Kirigami.Theme.separatorColor
                    }
                    RowLayout {
                        visible: root.chartView === 0
                        Layout.fillWidth: true
                        PC3.Label { text: "00"; Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: "06"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: "12"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: "18"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: "23"; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                    }
                    RowLayout {
                        visible: root.chartView !== 0
                        Layout.fillWidth: true
                        PC3.Label { text: root.axisLabel(0); Layout.fillWidth: true; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: root.axisLabel(1); Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                        PC3.Label { text: root.axisLabel(2); Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; color: Kirigami.Theme.disabledTextColor; font.pointSize: Kirigami.Theme.smallFont.pointSize }
                    }
                }
            }

            // Goal progress (only when a goal is set)
            ColumnLayout {
                visible: root.goalWords > 0
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing
                PC3.Label {
                    text: "Goal: " + root.goalPct + "% of " + root.goalWords.toLocaleString(Qt.locale(), "f", 0) + " words"
                    color: Kirigami.Theme.disabledTextColor
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                }
                PC3.ProgressBar {
                    Layout.fillWidth: true
                    from: 0
                    to: 100
                    value: root.goalPct
                }
            }

            Item { Layout.fillHeight: true }

            RowLayout {
                Layout.alignment: Qt.AlignRight
                PC3.Button {
                    text: root.paused ? "Resume" : "Pause"
                    icon.name: root.paused ? "media-playback-start" : "media-playback-pause"
                    onClicked: {
                        runner.exec(root.paused ? root.resumeCmd : root.pauseCmd)
                        root.paused = !root.paused
                    }
                }
                PC3.Button {
                    text: "Refresh"
                    icon.name: "view-refresh"
                    onClicked: {
                        manual.exec(root.jsonCmd)
                        hist.exec(root.historyCmd)
                    }
                }
                PC3.Button {
                    text: "Report"
                    icon.name: "document-open"
                    onClicked: runner.exec(root.reportCmd)
                }
            }
        }
    }
}
