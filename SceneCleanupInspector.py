from PySide6 import QtWidgets, QtCore, QtGui
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.OpenMaya as om
import maya.cmds as mc


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    if ptr is None:
        return None
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class CleanupScanner:

    @staticmethod
    def find_unknown_nodes():
        results = []
        for node in mc.ls(type="unknown", long=True) or []:
            results.append({
                "name": node,
                "category": "Unknown Node"
            })
        return results

    @staticmethod
    def find_unknown_plugins():
        results = []
        plugins = mc.unknownPlugin(q=True, list=True) or []
        for plugin in plugins:
            results.append({
                "name": plugin,
                "category": "Unknown Plugin"
            })
        return results

    @staticmethod
    def find_empty_groups():
        results = []
        transforms = mc.ls(type="transform", long=True) or []
        for node in transforms:
            try:
                if mc.referenceQuery(node, isNodeReferenced=True):
                    continue
            except RuntimeError:
                continue

            children = mc.listRelatives(node, children=True, type="transform", fullPath=True) or []
            shapes = mc.listRelatives(node, shapes=True, fullPath=True) or []

            if children or shapes:
                continue

            results.append({
                "name": node,
                "category": "Empty Group"
            })
        return results

    @staticmethod
    def find_empty_display_layers():
        results = []
        layers = mc.ls(type="displayLayer", long=True) or []
        for layer in layers:
            if layer == "defaultLayer":
                continue

            members = mc.editDisplayLayerMembers(layer, q=True) or []
            if members:
                continue

            results.append({
                "name": layer,
                "category": "Empty Display Layer"
            })
        return results

    @staticmethod
    def find_empty_sets():
        results = []
        ignored_sets = {
            "defaultLightSet",
            "defaultObjectSet",
            "initialParticleSE",
            "initialShadingGroup"
        }
        sets = mc.ls(type="objectSet", long=True) or []
        for node in sets:
            short_name = node.split("|")[-1]
            if short_name in ignored_sets or node in ignored_sets:
                continue

            members = mc.sets(node, q=True) or []
            if members:
                continue

            results.append({
                "name": node,
                "category": "Empty Set"
            })
        return results

    @classmethod
    def scan(cls):
        results = []
        results.extend(cls.find_unknown_nodes())
        results.extend(cls.find_unknown_plugins())
        results.extend(cls.find_empty_groups())
        results.extend(cls.find_empty_display_layers())
        results.extend(cls.find_empty_sets())

        return sorted(
            results,
            key=lambda item: (item["category"], item["name"])
        )


class SceneCleanupInspector(QtWidgets.QDialog):

    WINDOW_TITLE = "Scene Cleanup Inspector"

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)
        self.results = []

        self.setWindowTitle(self.WINDOW_TITLE)
        self.resize(900, 600)

        self.build_ui()
        self.create_connections()
        self.apply_styles()

    def build_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # ---------------------------------------------------------
        # HEADER BAR
        # ---------------------------------------------------------
        header_layout = QtWidgets.QHBoxLayout()
        
        title_container = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel("Scene Cleanup Inspector")
        title.setObjectName("windowTitle")
        subtitle = QtWidgets.QLabel("Identify and purge optimization defects from your production scene.")
        subtitle.setObjectName("windowSubtitle")
        title_container.addWidget(title)
        title_container.addWidget(subtitle)
        
        header_layout.addLayout(title_container)
        header_layout.addStretch()
        
        # Outliner Sync Toggle Switch
        self.sync_outliner_cb = QtWidgets.QCheckBox("Force Outliner Reveal Non-DAG")
        self.sync_outliner_cb.setChecked(True)
        self.sync_outliner_cb.setToolTip(
            "Forces Maya's Outliner to display Sets, Layers, and Unknown nodes "
            "so they become physically selectable in the window view tree."
        )
        header_layout.addWidget(self.sync_outliner_cb, alignment=QtCore.Qt.AlignVCenter)
        
        main_layout.addLayout(header_layout)

        # ---------------------------------------------------------
        # MODERN ACTION TOOLBAR
        # ---------------------------------------------------------
        toolbar_layout = QtWidgets.QHBoxLayout()
        toolbar_layout.setSpacing(8)

        self.scan_btn = QtWidgets.QPushButton("Scan Scene")
        self.scan_btn.setObjectName("primaryBtn")
        
        self.highlight_btn = QtWidgets.QPushButton("Select / Highlight")
        self.clear_highlight_btn = QtWidgets.QPushButton("Clear Highlights")
        self.delete_selected_btn = QtWidgets.QPushButton("Delete Selected")
        self.delete_selected_btn.setObjectName("dangerBtn")

        toolbar_layout.addWidget(self.scan_btn)
        toolbar_layout.addWidget(self.highlight_btn)
        toolbar_layout.addWidget(self.clear_highlight_btn)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.delete_selected_btn)

        main_layout.addLayout(toolbar_layout)

        # ---------------------------------------------------------
        # DATA STORAGE TABLE
        # ---------------------------------------------------------
        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Scene Hierarchy Object Path", "Classification Category"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False)
        
        # Tweak header sizes cleanly
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.horizontalHeader().setMinimumHeight(32)

        main_layout.addWidget(self.table)

        # ---------------------------------------------------------
        # METRICS STATS FOOTER STATUS BAR
        # ---------------------------------------------------------
        self.status_frame = QtWidgets.QFrame()
        self.status_frame.setObjectName("statusFrame")
        status_inner_layout = QtWidgets.QHBoxLayout(self.status_frame)
        status_inner_layout.setContentsMargins(12, 8, 12, 8)
        
        self.status_label = QtWidgets.QLabel("System Ready. Click 'Scan Scene' to begin parsing target asset structures.")
        self.status_label.setObjectName("statusLabel")
        status_inner_layout.addWidget(self.status_label)
        
        main_layout.addWidget(self.status_frame)

    def create_connections(self):
        self.scan_btn.clicked.connect(self.scan_scene)
        self.highlight_btn.clicked.connect(self.select_in_outliner)
        self.clear_highlight_btn.clicked.connect(self.clear_highlights)
        self.delete_selected_btn.clicked.connect(self.delete_selected)
        self.table.doubleClicked.connect(self.select_in_outliner)

    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1E1E1E;
            }
            QLabel#windowTitle {
                font-size: 20px;
                font-weight: bold;
                color: #E5E5E5;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel#windowSubtitle {
                font-size: 11px;
                color: #8C8C8C;
            }
            QCheckBox {
                color: #CCCCCC;
                font-size: 11px;
            }
            QPushButton {
                background-color: #3A3A3A;
                border: 1px solid #4D4D4D;
                border-radius: 4px;
                color: #E0E0E0;
                font-size: 12px;
                font-weight: 500;
                min-height: 28px;
                padding-left: 16px;
                padding-right: 16px;
            }
            QPushButton:hover {
                background-color: #4A4A4A;
                border-color: #606060;
            }
            QPushButton:pressed {
                background-color: #2D2D2D;
            }
            QPushButton#primaryBtn {
                background-color: #1F4E79;
                border: 1px solid #2B6CB0;
                color: #FFFFFF;
            }
            QPushButton#primaryBtn:hover {
                background-color: #2B6CB0;
            }
            QPushButton#dangerBtn {
                background-color: #782A2A;
                border: 1px solid #9B2C2C;
                color: #FFFFFF;
            }
            QPushButton#dangerBtn:hover {
                background-color: #9B2C2C;
            }
            QTableWidget {
                background-color: #252526;
                alternate-background-color: #2D2D2D;
                color: #CCCCCC;
                border: 1px solid #333333;
                border-radius: 4px;
                font-size: 12px;
            }
            QTableWidget::item {
                padding-left: 8px;
            }
            QTableWidget::item:selected {
                background-color: #04396C;
                color: #FFFFFF;
            }
            QHeaderView::section {
                background-color: #333333;
                color: #AAAAAA;
                padding-left: 8px;
                border: none;
                font-size: 11px;
                font-weight: bold;
                text-transform: uppercase;
            }
            QFrame#statusFrame {
                background-color: #252526;
                border: 1px solid #333333;
                border-radius: 4px;
            }
            QLabel#statusLabel {
                color: #A5A5A5;
                font-size: 11px;
                font-family: monospace;
            }
        """)

    def scan_scene(self):
        self.table.blockSignals(True)
        self.results = CleanupScanner.scan()
        self.table.setRowCount(len(self.results))

        for row, item in enumerate(self.results):
            name_item = QtWidgets.QTableWidgetItem(item["name"])
            category_item = QtWidgets.QTableWidgetItem(item["category"])

            # Use subtle flat accents instead of aggressive neon backgrounds
            if item["category"] == "Unknown Node":
                category_item.setForeground(QtGui.QColor(239, 104, 104))
            elif item["category"] == "Unknown Plugin":
                category_item.setForeground(QtGui.QColor(246, 173, 85))
            else:
                category_item.setForeground(QtGui.QColor(99, 179, 237))

            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, category_item)

        self.table.blockSignals(False)

        unknown_nodes = len(CleanupScanner.find_unknown_nodes())
        empty_groups = len(CleanupScanner.find_empty_groups())
        self.status_label.setText(
            f"STATS >> Unknown Nodes: {unknown_nodes} | "
            f"Empty Groups: {empty_groups} | "
            f"Total Defects Found: {len(self.results)}"
        )

    def select_in_outliner(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return

        nodes_to_select = []
        plugins_count = 0

        for row_index in selected_rows:
            node_name = self.table.item(row_index.row(), 0).text()
            category = self.table.item(row_index.row(), 1).text()

            if category == "Unknown Plugin":
                plugins_count += 1
                continue

            if mc.objExists(node_name):
                nodes_to_select.append(node_name)

        if nodes_to_select:
            mc.select(nodes_to_select, replace=True)
            
            # Apply color tags to selected elements
            for node in nodes_to_select:
                try:
                    mc.setAttr(f"{node}.useOutlinerColor", 1)
                    mc.setAttr(f"{node}.outlinerColor", 0.93, 0.4, 0.4)
                except RuntimeError:
                    pass

            # Update the configuration of Outliner Editors based on our safety switch checkbox
            force_reveal = self.sync_outliner_cb.isChecked()
            outliner_panels = mc.getPanel(type='outlinerPanel') or []
            
            for panel in outliner_panels:
                try:
                    outliner_editor = mc.outlinerPanel(panel, query=True, outlinerEditor=True)
                    
                    if force_reveal:
                        # CRITICAL STAGE: Remove all default structural filters blinding the outliner view tree
                        mc.outlinerEditor(outliner_editor, edit=True, dagFiltered=False)
                        mc.outlinerEditor(outliner_editor, edit=True, showSets=True)
                        mc.outlinerEditor(outliner_editor, edit=True, showSetMembers=True)
                    
                    # Force expand parents and scroll straight to selection
                    mc.outlinerEditor(outliner_editor, edit=True, showSelected=True)
                except Exception:
                    pass

            # Finalize pipeline message queues to update graphics window views
            om.MGlobal.executeCommand("clearSelectionConnectionAndTellEveryone OutlinerWindowSelectionConnection;")
            om.M3dView.active3dView().refresh(True, True)
            
            self.status_label.setText(f"SUCCESS >> Selected {len(nodes_to_select)} node(s) inside the Outliner panel.")
            
        elif plugins_count > 0:
            mc.select(clear=True)
            self.status_label.setText("NOTICE >> Plugins cannot be explicitly selected in Outliner windows.")
        else:
            mc.select(clear=True)

    def clear_highlights(self):
        count = 0
        for item in self.results:
            node = item["name"]
            if not mc.objExists(node):
                continue

            try:
                mc.setAttr(f"{node}.useOutlinerColor", 0)
                count += 1
            except RuntimeError:
                pass

        om.M3dView.active3dView().refresh(True, True)
        self.status_label.setText(f"CLEARED >> Reset outliner color states for {count} node assets.")

    def delete_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return

        result = QtWidgets.QMessageBox.question(
            self,
            "Confirm Purge Action",
            f"Are you sure you want to permanently delete the {len(rows)} selected item(s) from this scene file?"
        )

        if result != QtWidgets.QMessageBox.Yes:
            return

        deleted = 0
        for row in sorted(rows, key=lambda r: r.row(), reverse=True):
            node = self.table.item(row.row(), 0).text()
            category = self.table.item(row.row(), 1).text()

            try:
                if category == "Unknown Plugin":
                    mc.unknownPlugin(node, remove=True)
                    deleted += 1
                elif mc.objExists(node):
                    mc.delete(node)
                    deleted += 1
            except Exception as e:
                print(f"Purge Failure on asset {node}: {e}")

        self.scan_scene()
        self.status_label.setText(f"ACTION >> Cleaned up {deleted} asset object(s) successfully.")


def show_ui():
    global scene_cleanup_inspector

    try:
        scene_cleanup_inspector.close()
        scene_cleanup_inspector.deleteLater()
    except Exception:
        pass

    scene_cleanup_inspector = SceneCleanupInspector()
    scene_cleanup_inspector.show()


if __name__ == "__main__":
    show_ui()