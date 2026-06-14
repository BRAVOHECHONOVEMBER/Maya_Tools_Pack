from PySide6 import QtWidgets, QtCore, QtGui
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc

import os
import subprocess


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class TextureScanner:

    @staticmethod
    def scan():

        results = []

        file_nodes = mc.ls(type="file")

        for node in file_nodes:

            path = mc.getAttr(f"{node}.fileTextureName")

            if not path:

                status = "Empty"

            elif os.path.exists(path):

                status = "Found"

            else:

                status = "Missing"

            results.append({
                "node": node,
                "path": path,
                "status": status
            })

        return results


class TexturePathInspector(QtWidgets.QDialog):

    WINDOW_NAME = "TexturePathInspector"

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)

        self.setWindowTitle("Texture Path Inspector")
        self.setMinimumSize(900, 550)

        self.build_ui()
        self.create_connections()

        self.scan_scene()

    def build_ui(self):

        main_layout = QtWidgets.QVBoxLayout(self)

        title = QtWidgets.QLabel(
            "🖼 Texture Path Inspector"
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
            "File Node",
            "Status",
            "Texture Path"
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
            "Select File Node"
        )

        self.folder_btn = QtWidgets.QPushButton(
            "Open Folder"
        )

        self.refresh_btn = QtWidgets.QPushButton(
            "Refresh"
        )

        button_layout.addWidget(self.select_btn)
        button_layout.addWidget(self.folder_btn)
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
            self.select_file_node
        )

        self.folder_btn.clicked.connect(
            self.open_folder
        )

        self.table.doubleClicked.connect(
            self.select_file_node
        )

    def scan_scene(self):

        self.table.setRowCount(0)

        results = TextureScanner.scan()

        found_count = 0
        missing_count = 0
        empty_count = 0

        for row, data in enumerate(results):

            self.table.insertRow(row)

            node_item = QtWidgets.QTableWidgetItem(
                data["node"]
            )

            status_item = QtWidgets.QTableWidgetItem(
                data["status"]
            )

            path_item = QtWidgets.QTableWidgetItem(
                data["path"]
            )

            if data["status"] == "Found":

                found_count += 1

                color = QtGui.QColor(
                    120,
                    220,
                    120
                )

            elif data["status"] == "Missing":

                missing_count += 1

                color = QtGui.QColor(
                    220,
                    80,
                    80
                )

            else:

                empty_count += 1

                color = QtGui.QColor(
                    255,
                    200,
                    100
                )

            status_item.setBackground(color)

            self.table.setItem(
                row,
                0,
                node_item
            )

            self.table.setItem(
                row,
                1,
                status_item
            )

            self.table.setItem(
                row,
                2,
                path_item
            )

        total = len(results)

        self.stats_label.setText(
            f"File Nodes: {total} | "
            f"Found: {found_count} | "
            f"Missing: {missing_count} | "
            f"Empty: {empty_count}"
        )

    def selected_row_path(self):

        rows = self.table.selectionModel().selectedRows()

        if not rows:
            return None

        row = rows[0].row()

        return self.table.item(
            row,
            2
        ).text()

    def selected_row_node(self):

        rows = self.table.selectionModel().selectedRows()

        if not rows:
            return None

        row = rows[0].row()

        return self.table.item(
            row,
            0
        ).text()

    def select_file_node(self):

        node = self.selected_row_node()

        if node and mc.objExists(node):
            mc.select(node)

    def open_folder(self):

        path = self.selected_row_path()

        if not path:
            return

        folder = os.path.dirname(path)

        if not os.path.exists(folder):
            mc.warning(
                "Folder does not exist."
            )
            return

        try:

            if os.name == "nt":
                os.startfile(folder)

            else:
                subprocess.Popen(
                    ["xdg-open", folder]
                )

        except Exception as error:

            mc.warning(str(error))


def show_ui():

    global texture_path_inspector

    try:
        texture_path_inspector.close()
        texture_path_inspector.deleteLater()

    except Exception:
        pass

    texture_path_inspector = TexturePathInspector()
    texture_path_inspector.show()


show_ui()