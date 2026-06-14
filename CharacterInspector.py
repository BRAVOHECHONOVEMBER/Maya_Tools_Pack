from dataclasses import dataclass
from PySide6 import QtWidgets
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc
import json


def maya_main_window():

    ptr = omui.MQtUtil.mainWindow()

    return wrapInstance(
        int(ptr),
        QtWidgets.QWidget
    )



@dataclass
class CharacterReport:

    controls: int = 0
    joints: int = 0
    meshes: int = 0

    blendshape_nodes: int = 0
    blendshape_targets: int = 0

    skin_clusters: int = 0

    parent_constraints: int = 0
    orient_constraints: int = 0
    point_constraints: int = 0
    scale_constraints: int = 0
    aim_constraints: int = 0



class CharacterAnalyzer:

    @staticmethod
    def get_controls():

        controls = set()

        curve_shapes = mc.ls(
            type="nurbsCurve",
            long=True
        )

        for shape in curve_shapes:

            parent = mc.listRelatives(
                shape,
                parent=True,
                fullPath=True
            )

            if parent:
                controls.add(parent[0])

        return controls

    @staticmethod
    def get_blendshape_info():

        nodes = mc.ls(
            type="blendShape"
        )

        target_count = 0

        for node in nodes:

            weights = mc.listAttr(
                f"{node}.weight",
                multi=True
            ) or []

            target_count += len(weights)

        return len(nodes), target_count

    @staticmethod
    def analyze():

        report = CharacterReport()

        controls = CharacterAnalyzer.get_controls()

        report.controls = len(controls)

        report.joints = len(
            mc.ls(type="joint")
        )

        report.meshes = len(
            mc.ls(type="mesh")
        )

        report.skin_clusters = len(
            mc.ls(type="skinCluster")
        )

        (
            report.blendshape_nodes,
            report.blendshape_targets
        ) = CharacterAnalyzer.get_blendshape_info()

        report.parent_constraints = len(
            mc.ls(type="parentConstraint")
        )

        report.orient_constraints = len(
            mc.ls(type="orientConstraint")
        )

        report.point_constraints = len(
            mc.ls(type="pointConstraint")
        )

        report.scale_constraints = len(
            mc.ls(type="scaleConstraint")
        )

        report.aim_constraints = len(
            mc.ls(type="aimConstraint")
        )

        return report



class CharacterInspector(QtWidgets.QDialog):

    WINDOW_TITLE = "Character Inspector"

    def __init__(
        self,
        parent=maya_main_window()
    ):

        super().__init__(parent)

        self.setWindowTitle(
            self.WINDOW_TITLE
        )

        self.setMinimumSize(
            800,
            600
        )

        self.build_ui()
        self.create_connections()

    # ----------------------------------------------

    def build_ui(self):

        main_layout = QtWidgets.QVBoxLayout(self)

        title = QtWidgets.QLabel(
            "🧬 Character Inspector"
        )

        title.setStyleSheet("""
            font-size:20px;
            font-weight:bold;
            padding:8px;
        """)

        self.analyze_btn = QtWidgets.QPushButton(
            "Analyze Character"
        )

        self.export_btn = QtWidgets.QPushButton(
            "Export JSON Report"
        )

        button_layout = QtWidgets.QHBoxLayout()

        button_layout.addWidget(
            self.analyze_btn
        )

        button_layout.addWidget(
            self.export_btn
        )

        self.tree = QtWidgets.QTreeWidget()

        self.tree.setHeaderLabels([
            "Category",
            "Value"
        ])

        main_layout.addWidget(title)
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.tree)

    # ----------------------------------------------

    def create_connections(self):

        self.analyze_btn.clicked.connect(
            self.analyze_character
        )

        self.export_btn.clicked.connect(
            self.export_report
        )

    # ----------------------------------------------

    def populate_tree(
        self,
        report
    ):

        self.tree.clear()

        controls_item = QtWidgets.QTreeWidgetItem(
            ["Controls", str(report.controls)]
        )

        joints_item = QtWidgets.QTreeWidgetItem(
            ["Joints", str(report.joints)]
        )

        meshes_item = QtWidgets.QTreeWidgetItem(
            ["Meshes", str(report.meshes)]
        )

        blendshape_item = QtWidgets.QTreeWidgetItem(
            ["BlendShapes", ""]
        )

        blendshape_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Nodes",
                    str(report.blendshape_nodes)
                ]
            )
        )

        blendshape_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Targets",
                    str(report.blendshape_targets)
                ]
            )
        )

        constraint_item = QtWidgets.QTreeWidgetItem(
            ["Constraints", ""]
        )

        constraint_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Parent",
                    str(report.parent_constraints)
                ]
            )
        )

        constraint_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Orient",
                    str(report.orient_constraints)
                ]
            )
        )

        constraint_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Point",
                    str(report.point_constraints)
                ]
            )
        )

        constraint_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Scale",
                    str(report.scale_constraints)
                ]
            )
        )

        constraint_item.addChild(
            QtWidgets.QTreeWidgetItem(
                [
                    "Aim",
                    str(report.aim_constraints)
                ]
            )
        )

        skin_item = QtWidgets.QTreeWidgetItem(
            [
                "SkinClusters",
                str(report.skin_clusters)
            ]
        )

        self.tree.addTopLevelItem(
            controls_item
        )

        self.tree.addTopLevelItem(
            joints_item
        )

        self.tree.addTopLevelItem(
            meshes_item
        )

        self.tree.addTopLevelItem(
            blendshape_item
        )

        self.tree.addTopLevelItem(
            constraint_item
        )

        self.tree.addTopLevelItem(
            skin_item
        )

        self.tree.expandAll()

    # ----------------------------------------------

    def analyze_character(self):

        self.report = CharacterAnalyzer.analyze()

        self.populate_tree(
            self.report
        )

    # ----------------------------------------------

    def export_report(self):

        if not hasattr(
            self,
            "report"
        ):
            return

        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save Report",
            "",
            "JSON (*.json)"
        )

        if not file_path:
            return

        with open(
            file_path,
            "w"
        ) as report_file:

            json.dump(
                self.report.__dict__,
                report_file,
                indent=4
            )



def show_ui():

    global character_inspector

    try:
        character_inspector.close()
        character_inspector.deleteLater()

    except Exception:
        pass

    character_inspector = CharacterInspector()

    character_inspector.show()


show_ui()