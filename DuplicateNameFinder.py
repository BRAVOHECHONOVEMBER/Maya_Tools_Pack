from PySide6 import QtWidgets, QtCore
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc


def maya_main_window():
    """Return Maya's main window."""
    
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class DuplicateNameFinder(QtWidgets.QDialog):

    WINDOW_NAME = "DuplicateNameFinder"

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)

        self.setWindowTitle("Duplicate Name Inspector")
        self.setMinimumSize(700, 500)

        self.build_ui()
        self.create_connections()

    def build_ui(self):

        main_layout = QtWidgets.QVBoxLayout(self)

        title_label = QtWidgets.QLabel(
            "🔍 Duplicate Name Inspector"
        )

        title_label.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            padding: 10px;
        """)

        self.scan_btn = QtWidgets.QPushButton("Scan Scene")

        self.result_label = QtWidgets.QLabel(
            "Duplicates Found: 0"
        )

        self.table = QtWidgets.QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels(
            [
                "Node Name",
                "Conflict Count",
                "Full Path"
            ]
        )

        self.table.horizontalHeader().setStretchLastSection(True)

        self.table.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectRows
        )

        self.table.setEditTriggers(
            QtWidgets.QAbstractItemView.NoEditTriggers
        )

        button_layout = QtWidgets.QHBoxLayout()

        self.select_btn = QtWidgets.QPushButton(
            "Select"
        )

        self.refresh_btn = QtWidgets.QPushButton(
            "Refresh"
        )

        button_layout.addWidget(self.select_btn)
        button_layout.addWidget(self.refresh_btn)

        main_layout.addWidget(title_label)
        main_layout.addWidget(self.scan_btn)
        main_layout.addWidget(self.result_label)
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
            self.select_rows
        )

        self.table.doubleClicked.connect(
            self.select_rows
        )

    def scan_scene(self):

        self.table.setRowCount(0)

        all_nodes = mc.ls(long=True)

        name_map = {}

        for node in all_nodes:

            short_name = node.split("|")[-1]

            name_map.setdefault(
                short_name,
                []
            ).append(node)

        duplicates = {
            name: paths
            for name, paths in name_map.items()
            if len(paths) > 1
        }

        duplicate_count = sum(
            len(paths)
            for paths in duplicates.values()
        )

        self.result_label.setText(
            f"Duplicates Found: {duplicate_count}"
        )

        row = 0

        for name, paths in sorted(duplicates.items()):

            for path in paths:

                self.table.insertRow(row)

                self.table.setItem(
                    row,
                    0,
                    QtWidgets.QTableWidgetItem(name)
                )

                self.table.setItem(
                    row,
                    1,
                    QtWidgets.QTableWidgetItem(
                        str(len(paths))
                    )
                )

                self.table.setItem(
                    row,
                    2,
                    QtWidgets.QTableWidgetItem(path)
                )

                row += 1

    def select_rows(self):

        selected_rows = (
            self.table.selectionModel()
            .selectedRows()
        )

        nodes = []

        for row in selected_rows:

            path = self.table.item(
                row.row(),
                2
            ).text()

            nodes.append(path)

        if nodes:
            mc.select(nodes, r=True)


def show_ui():

    global duplicate_name_finder

    try:
        duplicate_name_finder.close()
        duplicate_name_finder.deleteLater()
    except Exception:
        pass

    duplicate_name_finder = DuplicateNameFinder()
    duplicate_name_finder.show()


show_ui()