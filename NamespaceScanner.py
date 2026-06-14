from PySide6 import QtWidgets, QtGui
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc


SYSTEM_NAMESPACES = {"UI", "shared"}


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class NamespaceScanner:

    @staticmethod
    def scan():

        results = []

        namespaces = mc.namespaceInfo(
            listOnlyNamespaces=True,
            recurse=True
        ) or []

        for namespace in sorted(namespaces):

            if namespace in SYSTEM_NAMESPACES:
                continue

            try:
                objects = mc.namespaceInfo(
                    namespace,
                    listNamespace=True
                ) or []

                object_count = len(objects)

            except RuntimeError:
                object_count = 0

            results.append({
                "namespace": namespace,
                "object_count": object_count,
                "empty": object_count == 0
            })

        return results


class NamespaceCleaner(QtWidgets.QDialog):

    WINDOW_NAME = "NamespaceCleaner"

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)

        self.setWindowTitle("Namespace Cleaner")
        self.setMinimumSize(750, 500)

        self.build_ui()
        self.create_connections()

        self.scan_scene()

    def build_ui(self):

        main_layout = QtWidgets.QVBoxLayout(self)

        title = QtWidgets.QLabel(
            "🧹 Namespace Cleaner"
        )

        title.setStyleSheet("""
            font-size:18px;
            font-weight:bold;
            padding:8px;
        """)

        self.scan_btn = QtWidgets.QPushButton(
            "Scan Scene"
        )

        self.stats_label = QtWidgets.QLabel(
            "Ready"
        )

        self.table = QtWidgets.QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "Namespace",
            "Objects",
            "Status"
        ])

        self.table.horizontalHeader().setStretchLastSection(True)

        self.table.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectRows
        )

        self.table.setEditTriggers(
            QtWidgets.QAbstractItemView.NoEditTriggers
        )

        button_layout = QtWidgets.QHBoxLayout()

        self.select_btn = QtWidgets.QPushButton(
            "Select Objects"
        )

        self.remove_btn = QtWidgets.QPushButton(
            "Remove Selected"
        )

        self.clean_btn = QtWidgets.QPushButton(
            "Remove Empty Namespaces"
        )

        self.refresh_btn = QtWidgets.QPushButton(
            "Refresh"
        )

        button_layout.addWidget(self.select_btn)
        button_layout.addWidget(self.remove_btn)
        button_layout.addWidget(self.clean_btn)
        button_layout.addWidget(self.refresh_btn)

        main_layout.addWidget(title)
        main_layout.addWidget(self.scan_btn)
        main_layout.addWidget(self.stats_label)
        main_layout.addWidget(self.table)
        main_layout.addLayout(button_layout)

    def create_connections(self):

        self.scan_btn.clicked.connect(
            self.scan_scene
        )

        self.refresh_btn.clicked.connect(
            self.scan_scene
        )

        self.select_btn.clicked.connect(
            self.select_namespace_objects
        )

        self.remove_btn.clicked.connect(
            self.remove_selected_namespace
        )

        self.clean_btn.clicked.connect(
            self.remove_empty_namespaces
        )

    def scan_scene(self):

        self.table.setRowCount(0)

        results = NamespaceScanner.scan()

        empty_count = 0
        active_count = 0

        for row, data in enumerate(results):

            self.table.insertRow(row)

            namespace_item = QtWidgets.QTableWidgetItem(
                data["namespace"]
            )

            object_item = QtWidgets.QTableWidgetItem(
                str(data["object_count"])
            )

            status = "Empty" if data["empty"] else "Active"

            status_item = QtWidgets.QTableWidgetItem(
                status
            )

            if data["empty"]:

                empty_count += 1

                status_item.setBackground(
                    QtGui.QColor(220, 80, 80)
                )

            else:

                active_count += 1

                status_item.setBackground(
                    QtGui.QColor(120, 220, 120)
                )

            self.table.setItem(
                row,
                0,
                namespace_item
            )

            self.table.setItem(
                row,
                1,
                object_item
            )

            self.table.setItem(
                row,
                2,
                status_item
            )

        self.stats_label.setText(
            f"Namespaces: {len(results)} | "
            f"Active: {active_count} | "
            f"Empty: {empty_count}"
        )

    def get_selected_namespace(self):

        rows = self.table.selectionModel().selectedRows()

        if not rows:
            return None

        return self.table.item(
            rows[0].row(),
            0
        ).text()

    def select_namespace_objects(self):

        namespace = self.get_selected_namespace()

        if not namespace:
            return

        nodes = mc.ls(f"{namespace}:*")

        if nodes:
            mc.select(nodes)

    def remove_selected_namespace(self):

        namespace = self.get_selected_namespace()

        if not namespace:
            return

        result = QtWidgets.QMessageBox.question(
            self,
            "Remove Namespace",
            f"Remove namespace '{namespace}' and merge with root?"
        )

        if result != QtWidgets.QMessageBox.Yes:
            return

        try:

            mc.namespace(
                removeNamespace=namespace,
                mergeNamespaceWithRoot=True
            )

            self.scan_scene()

        except RuntimeError as error:

            mc.warning(str(error))

    def remove_empty_namespaces(self):

        removed = 0

        namespaces = NamespaceScanner.scan()

        for data in reversed(namespaces):

            if not data["empty"]:
                continue

            try:

                mc.namespace(
                    removeNamespace=data["namespace"]
                )

                removed += 1

            except RuntimeError:
                pass

        self.scan_scene()

        mc.inViewMessage(
            amg=f"Removed {removed} empty namespaces",
            pos="topCenter",
            fade=True
        )


def show_ui():

    global namespace_cleaner

    try:
        namespace_cleaner.close()
        namespace_cleaner.deleteLater()
    except Exception:
        pass

    namespace_cleaner = NamespaceCleaner()
    namespace_cleaner.show()


show_ui()