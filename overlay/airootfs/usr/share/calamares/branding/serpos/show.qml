import QtQuick 2.15
Item {
    anchors.fill: parent
    Image { source: "welcome.png"; anchors.centerIn: parent; fillMode: Image.PreserveAspectFit }
    Text {
        anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
        anchors.margins: 24
        color: "#D0BCFF"; font.pixelSize: 20
        text: "Serpantinum сплетает твою систему…"
    }
}
