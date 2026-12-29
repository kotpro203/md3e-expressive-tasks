"""Headless Qt smoke test of the actual checklist QML, using minimal KDE stubs.

Run with PySide6 6.6 and 6.7+ and QT_QPA_PLATFORM=offscreen.
The KDE runtime itself is not emulated beyond the imported interfaces.
"""
import json
import os
from pathlib import Path
import shutil
import tempfile

repo = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="tasks-qml-") as directory:
    tmp = Path(directory)
    home = tmp / "home"
    home.mkdir()
    os.environ["HOME"] = str(home)
    os.environ["XDG_DATA_HOME"] = str(home / ".local/share")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QT_QUICK_BACKEND"] = "software"
    from PySide6.QtCore import QUrl, QTimer, qVersion, QEventLoop, QMetaObject
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlEngine, QQmlComponent
    from PySide6.QtQuick import QQuickWindow

    ui = tmp / "ui"
    shutil.copytree(repo / "contents/ui", ui)
    main = ui / "main.qml"
    # Plasmoid's KDE attached properties are provided by a lightweight root stub.
    main.write_text(main.read_text().replace("Plasmoid.backgroundHints:", "backgroundHints:")
                    .replace("Plasmoid.formFactor", "formFactor"))

    def module(name, components):
        path = tmp / name.replace(".", "/")
        path.mkdir(parents=True)
        qmldir = ["module " + name]
        for ident, text in components.items():
            singleton = "singleton " if text.startswith("pragma Singleton") else ""
            qmldir.append(f"{singleton}{ident} 1.0 {ident}.qml")
            (path / f"{ident}.qml").write_text(text)
        (path / "qmldir").write_text("\n".join(qmldir) + "\n")

    module("org.kde.kirigami", {
        "Theme": 'pragma Singleton\nimport QtQuick\nQtObject { property color backgroundColor: "#222222" }'
    })
    module("org.kde.plasma.core", {
        "Types": "pragma Singleton\nimport QtQuick\nQtObject { enum K { NoBackground = 0, Horizontal = 1, Vertical = 2 } }"
    })
    module("org.kde.plasma.plasmoid", {
        "PlasmoidItem": """import QtQuick
Item {
    property int backgroundHints
    property int formFactor: 0
    property bool expanded: false
    property Component fullRepresentation
    property Component preferredRepresentation
    Loader { anchors.fill: parent; sourceComponent: parent.fullRepresentation }
}"""
    })
    # Never execute storage shell commands against the test or real home.
    module("org.kde.plasma.plasma5support", {
        "DataSource": """import QtQuick
QtObject {
    property string engine
    property var connectedSources: []
    signal newData(string sourceName, var data)
    function connectSource(cmd) { newData(cmd, {"exit code": 3}) }
    function disconnectSource(cmd) {}
}"""
    })

    app = QGuiApplication([])
    engine = QQmlEngine()
    engine.addImportPath(str(tmp))
    warnings = []
    engine.warnings.connect(lambda errs: warnings.extend(e.toString() for e in errs))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(main)))
    root = component.create()
    assert root is not None, component.errorString()
    window = QQuickWindow()
    window.resize(320, 400)
    root.setParentItem(window.contentItem())
    root.setWidth(320)
    root.setHeight(400)
    window.show()

    def wait(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    def cards(item):
        result = []
        if item.metaObject().indexOfProperty("targetTopRadius") >= 0:
            result.append(item)
        for child in item.childItems():
            result.extend(cards(child))
        return result

    def snapshot(mid_done):
        return json.dumps({"tasks": [
            {"taskId": "a", "text": "first", "done": False},
            {"taskId": "b", "text": "middle", "done": mid_done},
            {"taskId": "c", "text": "last", "done": False},
        ]})

    def force_list_layout(item):
        if item.metaObject().className() == "QQuickListView":
            QMetaObject.invokeMethod(item, "forceLayout")
        for child in item.childItems():
            force_list_layout(child)

    def assert_corners(expected):
        force_list_layout(root)
        rows = sorted(cards(root), key=lambda card: card.property("index"))
        assert len(rows) == 3, len(rows)
        native = tuple(map(int, qVersion().split(".")[:2])) >= (6, 7)
        for row, (top, bottom) in zip(rows, expected):
            assert row.property("targetTopRadius") == top
            assert row.property("targetBottomRadius") == bottom
            if native:
                assert row.property("topLeftRadius") == top
                assert row.property("topRightRadius") == top
                assert row.property("bottomLeftRadius") == bottom
                assert row.property("bottomRightRadius") == bottom
            else:
                assert row.metaObject().indexOfProperty("topLeftRadius") == -1
                assert row.property("radius") == (top + bottom) / 2

    # Load through the real synchronization callback and exercise changing neighbors.
    wait(300)
    root.applyJson(snapshot(False))
    wait(500)
    assert_corners([(20, 4), (4, 4), (4, 20)])
    root.applyJson(snapshot(True))
    wait(500)
    assert_corners([(20, 20), (16, 16), (20, 20)])
    assert not warnings, warnings
    print(f"Checklist loaded and dynamically updated (Qt {qVersion()})")
    window.close()
