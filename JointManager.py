from PySide6 import QtWidgets, QtGui
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class JointLabeler:

    @staticmethod
    def get_side(joint_name):

        short_name = joint_name.split("|")[-1]

        if short_name.startswith("L_"):
            return 1

        if short_name.startswith("R_"):
            return 2

        return 0

    @staticmethod
    def apply_label(joint):

        side = JointLabeler.get_side(joint)

        short_name = joint.split("|")[-1]

        clean_name = short_name

        for prefix in ("L_", "R_", "C_"):

            if clean_name.startswith(prefix):
                clean_name = clean_name[len(prefix):]

        if clean_name.endswith("_JNT"):
            clean_name = clean_name[:-4]

        mc.setAttr(f"{joint}.side", side)

        mc.setAttr(
            f"{joint}.type",
            18
        )

        mc.setAttr(
            f"{joint}.otherType",
            clean_name,
            type="string"
        )

        return clean_name

    @staticmethod
    def get_joints(include_hierarchy=True):

        selection = mc.ls(
            sl=True,
            type="joint",
            long=True
        )

        if not selection:
            return []

        joints = set()

        for joint in selection:

            joints.add(joint)

            if include_hierarchy:

                descendants = mc.listRelatives(
                    joint,
                    ad=True,
                    type="joint",
                    fullPath=True
                ) or []

                joints.update(descendants)

        return sorted(joints)


class JointLabelGenerator(QtWidgets.QDialog):

    WINDOW_NAME = "JointLabelGenerator"

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)

        self.selected_color = (
            1.0,
            0.85,
            0.2
        )

        self.setWindowTitle(
            "Joint Label & Display Manager"
        )

        self.setMinimumSize(
            850,
            650
        )

        self.build_ui()
        self.create_connections()

    def build_ui(self):

        main_layout = QtWidgets.QVBoxLayout(self)

        title = QtWidgets.QLabel(
            "🦴 Joint Label & Display Manager"
        )

        title.setStyleSheet("""
            font-size:18px;
            font-weight:bold;
            padding:8px;
        """)

        # --------------------------------------------------
        # Options Group
        # --------------------------------------------------

        options_group = QtWidgets.QGroupBox(
            "Options"
        )

        options_layout = QtWidgets.QVBoxLayout()

        self.hierarchy_cb = QtWidgets.QCheckBox(
            "Include Hierarchy"
        )
        self.hierarchy_cb.setChecked(True)

        self.label_cb = QtWidgets.QCheckBox(
            "Apply Joint Labels"
        )
        self.label_cb.setChecked(True)

        self.draw_label_cb = QtWidgets.QCheckBox(
            "Enable Draw Labels"
        )
        self.draw_label_cb.setChecked(True)

        self.color_cb = QtWidgets.QCheckBox(
            "Override Joint Color"
        )

        self.radius_cb = QtWidgets.QCheckBox(
            "Set Joint Radius"
        )

        self.select_cb = QtWidgets.QCheckBox(
            "Select Processed Joints"
        )

        self.xray_cb = QtWidgets.QCheckBox(
            "Enable Joint X-Ray"
        )

        options_layout.addWidget(
            self.hierarchy_cb
        )

        options_layout.addWidget(
            self.label_cb
        )

        options_layout.addWidget(
            self.draw_label_cb
        )

        options_layout.addWidget(
            self.color_cb
        )

        options_layout.addWidget(
            self.radius_cb
        )

        options_layout.addWidget(
            self.select_cb
        )

        options_layout.addWidget(
            self.xray_cb
        )

        options_group.setLayout(
            options_layout
        )

        # --------------------------------------------------
        # Settings Group
        # --------------------------------------------------

        settings_group = QtWidgets.QGroupBox(
            "Display Settings"
        )

        settings_layout = QtWidgets.QFormLayout()

        self.radius_spin = QtWidgets.QDoubleSpinBox()
        self.radius_spin.setRange(
            0.01,
            100.0
        )
        self.radius_spin.setValue(
            1.0
        )

        self.color_btn = QtWidgets.QPushButton(
            "Choose Color"
        )

        settings_layout.addRow(
            "Joint Radius",
            self.radius_spin
        )

        settings_layout.addRow(
            "Joint Color",
            self.color_btn
        )

        settings_group.setLayout(
            settings_layout
        )

        # --------------------------------------------------
        # Main Button
        # --------------------------------------------------

        self.generate_btn = QtWidgets.QPushButton(
            "Process Joints"
        )

        self.generate_btn.setMinimumHeight(
            40
        )

        self.stats_label = QtWidgets.QLabel(
            "Ready"
        )

        # --------------------------------------------------
        # Results Table
        # --------------------------------------------------

        self.table = QtWidgets.QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "Joint",
            "Side",
            "Label"
        ])

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        self.table.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectRows
        )

        self.table.setEditTriggers(
            QtWidgets.QAbstractItemView.NoEditTriggers
        )

        # --------------------------------------------------

        main_layout.addWidget(title)
        main_layout.addWidget(options_group)
        main_layout.addWidget(settings_group)
        main_layout.addWidget(self.generate_btn)
        main_layout.addWidget(self.stats_label)
        main_layout.addWidget(self.table)

    def create_connections(self):

        self.generate_btn.clicked.connect(
            self.process_joints
        )

        self.color_btn.clicked.connect(
            self.pick_color
        )

    def pick_color(self):

        color = QtWidgets.QColorDialog.getColor()

        if not color.isValid():
            return

        self.selected_color = (
            color.redF(),
            color.greenF(),
            color.blueF()
        )

        self.color_btn.setStyleSheet(
            f"""
            background-color: rgb(
                {color.red()},
                {color.green()},
                {color.blue()}
            );
            """
        )

    def enable_joint_xray(self):

        panel = mc.getPanel(
            withFocus=True
        )

        if mc.getPanel(
            typeOf=panel
        ) != "modelPanel":
            return

        mc.modelEditor(
            panel,
            edit=True,
            jointXray=True
        )

    def process_joint(self, joint):

        label = "Skipped"

        if self.label_cb.isChecked():

            label = JointLabeler.apply_label(
                joint
            )

        if self.draw_label_cb.isChecked():

            if mc.attributeQuery(
                "drawLabel",
                node=joint,
                exists=True
            ):
                mc.setAttr(
                    f"{joint}.drawLabel",
                    1
                )

        if self.radius_cb.isChecked():

            mc.setAttr(
                f"{joint}.radius",
                self.radius_spin.value()
            )

        if self.color_cb.isChecked():

            mc.setAttr(
                f"{joint}.overrideEnabled",
                1
            )

            mc.setAttr(
                f"{joint}.overrideRGBColors",
                1
            )

            mc.setAttr(
                f"{joint}.overrideColorRGB",
                *self.selected_color
            )

        return label

    def process_joints(self):

        self.table.setRowCount(0)

        joints = JointLabeler.get_joints(
            self.hierarchy_cb.isChecked()
        )

        if not joints:

            mc.warning(
                "Select at least one joint."
            )

            return

        if self.xray_cb.isChecked():

            self.enable_joint_xray()

        for row, joint in enumerate(joints):

            label = self.process_joint(
                joint
            )

            side = mc.getAttr(
                f"{joint}.side"
            )

            side_name = {
                0: "Center",
                1: "Left",
                2: "Right"
            }.get(
                side,
                "Unknown"
            )

            self.table.insertRow(row)

            self.table.setItem(
                row,
                0,
                QtWidgets.QTableWidgetItem(
                    joint
                )
            )

            self.table.setItem(
                row,
                1,
                QtWidgets.QTableWidgetItem(
                    side_name
                )
            )

            self.table.setItem(
                row,
                2,
                QtWidgets.QTableWidgetItem(
                    label
                )
            )

        if self.select_cb.isChecked():

            mc.select(
                joints,
                r=True
            )

        self.stats_label.setText(
            f"Processed {len(joints)} joints"
        )


def show_ui():

    global joint_label_generator

    try:
        joint_label_generator.close()
        joint_label_generator.deleteLater()

    except Exception:
        pass

    joint_label_generator = JointLabelGenerator()
    joint_label_generator.show()


show_ui()