from PySide6 import QtWidgets, QtCore, QtGui
from shiboken6 import wrapInstance

import maya.OpenMayaUI as omui
import maya.cmds as mc


def maya_main_window():
    ptr = omui.MQtUtil.mainWindow()
    if ptr is None:
        return None
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class RigPerformanceAnalyzer:

    UTILITY_TYPES = [
        "multiplyDivide", "condition", "blendColors", "plusMinusAverage",
        "remapValue", "clamp", "setRange", "reverse", "vectorProduct",
        "distanceBetween", "blendTwoAttr", "multDoubleLinear", "addDoubleLinear",
        "choice", "wtAddMatrix", "composeMatrix", "decomposeMatrix",
        "proximityPin", "uvPin" # Modern high-performance rigging nodes
    ]

    CONSTRAINT_TYPES = [
        "parentConstraint", "orientConstraint", "pointConstraint",
        "scaleConstraint", "aimConstraint", "matrixConstraint"
    ]

    @classmethod
    def analyze(cls):
        report = {}

        # ---------------------------------------------------------
        # 1. EVALUATION CORE METRICS (The Modern Bottleneck checks)
        # ---------------------------------------------------------
        eval_mode = mc.evaluationManager(q=True, mode=True)[0] # e.g., 'parallel', 'serial', 'off' (DG)
        gpu_override = mc.optionVar(q="isAsmGPUAccelerationActive") if mc.optionVar(exists="isAsmGPUAccelerationActive") else 1
        
        # In modern versions, gpuOverride might be tracked via specialized commands:
        try:
            gpu_override = mc.evaluationManager(q=True, gpuOverride=True)
        except Exception:
            pass

        # ---------------------------------------------------------
        # 2. SCENE NODE TRACKING
        # ---------------------------------------------------------
        constraint_count = 0
        for node_type in cls.CONSTRAINT_TYPES:
            constraint_count += len(mc.ls(type=node_type) or [])

        utility_count = 0
        utility_breakdown = {}
        for node_type in cls.UTILITY_TYPES:
            count = len(mc.ls(type=node_type) or [])
            utility_count += count
            if count:
                utility_breakdown[node_type] = count

        expression_count = len(mc.ls(type="expression") or [])
        skin_cluster_count = len(mc.ls(type="skinCluster") or [])
        blendshape_count = len(mc.ls(type="blendShape") or [])
        ik_count = len(mc.ls(type="ikHandle") or [])

        # ---------------------------------------------------------
        # 3. ADVANCED PERFORMANCE SCORING ALGORITHM
        # ---------------------------------------------------------
        score = 100.0

        # Structural Node Penalties
        score -= constraint_count * 0.05
        score -= expression_count * 4.0      # Expressions are terrible for Parallel evaluation!
        score -= utility_count * 0.01
        score -= skin_cluster_count * 0.3
        score -= blendshape_count * 0.5
        score -= ik_count * 0.4

        # Critical Engine Mode Penalties
        if eval_mode == "off": # Legacy Dependency Graph Mode
            score -= 40.0
        elif eval_mode == "serial": # Single-threaded Serial mode
            score -= 20.0
            
        if not gpu_override: # GPU deformation acceleration disabled
            score -= 15.0

        score = max(0, min(100, round(score)))

        if score >= 90: rating = "Excellent"
        elif score >= 75: rating = "Good"
        elif score >= 60: rating = "Average"
        elif score >= 40: rating = "Heavy"
        else: rating = "Very Heavy"

        # ---------------------------------------------------------
        # 4. STUDIO PIPELINE WARNING EMISSIONS
        # ---------------------------------------------------------
        warnings = []

        if eval_mode == "off":
            warnings.append("CRITICAL: Evaluation mode is set to DG (Legacy). Parallel execution is completely disabled.")
        elif eval_mode == "serial":
            warnings.append("WARNING: Evaluation mode is set to Serial. Multi-threading is disabled.")

        if not gpu_override:
            warnings.append("PERFORMANCE KILLER: GPU Override is turned off. Deformers are computing slowly on the CPU.")

        if expression_count > 5:
            warnings.append(f"DANGER: {expression_count} Expressions found. These force Maya back into single-threaded fallback blocks.")

        if constraint_count > 300:
            warnings.append(f"HEAVY: Massive constraint network ({constraint_count}). Consider baking transformations or using Matrix constraints.")

        if utility_count > 1000:
            warnings.append("ALERT: High utility node complexity. Check if data can be packed into compound matrices.")

        report["score"] = score
        report["rating"] = rating
        report["evalMode"] = eval_mode.upper() if eval_mode != "off" else "DG (LEGACY)"
        report["gpuOverride"] = "ENABLED" if gpu_override else "DISABLED"

        report["constraints"] = constraint_count
        report["expressions"] = expression_count
        report["utilities"] = utility_count
        report["skinClusters"] = skin_cluster_count
        report["blendShapes"] = blendshape_count
        report["ikHandles"] = ik_count

        report["warnings"] = warnings
        report["utilityBreakdown"] = utility_breakdown

        return report


class MetricCard(QtWidgets.QFrame):

    def __init__(self, title, subtitle=""):
        super().__init__()
        self.setObjectName("MetricCard")
        
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(4)
        layout.setContentsMargins(15, 12, 15, 12)

        self.title_label = QtWidgets.QLabel(title.upper())
        self.title_label.setObjectName("cardTitle")
        
        self.value_label = QtWidgets.QLabel("0")
        self.value_label.setObjectName("cardValue")
        self.value_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        
        if subtitle:
            self.sub_label = QtWidgets.QLabel(subtitle)
            self.sub_label.setObjectName("cardSubtitle")
            layout.addWidget(self.sub_label)

    def set_value(self, value, color_hex=None):
        self.value_label.setText(str(value))
        if color_hex:
            self.value_label.setStyleSheet(f"color: {color_hex};")


class RigSpeedAnalyzerUI(QtWidgets.QDialog):

    def __init__(self, parent=maya_main_window()):
        super().__init__(parent)
        self.report = None

        self.setWindowTitle("Rig Performance Speed Analyzer")
        self.resize(1100, 750)

        self.build_ui()
        self.create_connections()
        self.apply_styles()

    def build_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Header Bar Description
        header_container = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel("Rig Speed & Performance Analyzer")
        title.setObjectName("windowTitle")
        subtitle = QtWidgets.QLabel("Evaluate hardware evaluation configurations, matrix execution loops, and deformation complexities.")
        subtitle.setObjectName("windowSubtitle")
        header_container.addWidget(title)
        header_container.addWidget(subtitle)
        main_layout.addLayout(header_container)

        # Top Button Trigger
        self.analyze_btn = QtWidgets.QPushButton("Run Core Rig Performance Diagnostics")
        self.analyze_btn.setObjectName("primaryBtn")
        main_layout.addWidget(self.analyze_btn)

        # ---------------------------------------------------------
        # DASHBOARD STATUS METRIC GRID
        # ---------------------------------------------------------
        cards_layout = QtWidgets.QHBoxLayout()
        cards_layout.setSpacing(12)

        self.score_card = MetricCard("Performance Index", "Aggregated rig execution stability")
        self.rating_card = MetricCard("System Classification", "Overall production viability profiling")
        self.engine_card = MetricCard("Evaluation Mode", "Active graph management state")
        self.gpu_card = MetricCard("GPU Acceleration", "Deformer compute offloading state")

        cards_layout.addWidget(self.score_card)
        cards_layout.addWidget(self.rating_card)
        cards_layout.addWidget(self.engine_card)
        cards_layout.addWidget(self.gpu_card)
        main_layout.addLayout(cards_layout)

        # ---------------------------------------------------------
        # SPLIT COMPARTMENTS DATA TABLES
        # ---------------------------------------------------------
        splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        splitter.setObjectName("mainSplitter")

        # Left Column Widget: Node Breakdown Summaries
        left_widget = QtWidgets.QWidget()
        left_layout = QtWidgets.QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        section_lbl1 = QtWidgets.QLabel("Dependency Object Metrics")
        section_lbl1.setObjectName("sectionHeader")
        left_layout.addWidget(section_lbl1)

        self.summary_table = QtWidgets.QTableWidget()
        self.summary_table.setColumnCount(2)
        self.summary_table.setHorizontalHeaderLabels(["Dependency Archetype", "Evaluated Array Weight"])
        self.summary_table.horizontalHeader().setStretchLastSection(True)
        self.summary_table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.summary_table.verticalHeader().hide()
        self.summary_table.setShowGrid(False)
        self.summary_table.setAlternatingRowColors(True)
        self.summary_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        left_layout.addWidget(self.summary_table)

        # Right Column Widget: Utilities and Warnings Lists
        right_widget = QtWidgets.QWidget()
        right_layout = QtWidgets.QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        section_lbl2 = QtWidgets.QLabel("Internal Math Node Profiling")
        section_lbl2.setObjectName("sectionHeader")
        right_layout.addWidget(section_lbl2)

        self.utility_table = QtWidgets.QTableWidget()
        self.utility_table.setColumnCount(2)
        self.utility_table.setHorizontalHeaderLabels(["Utility Engine Node Class", "Instance Allocation Count"])
        self.utility_table.horizontalHeader().setStretchLastSection(True)
        self.utility_table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.utility_table.verticalHeader().hide()
        self.utility_table.setShowGrid(False)
        self.utility_table.setAlternatingRowColors(True)
        self.utility_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        right_layout.addWidget(self.utility_table)

        section_lbl3 = QtWidgets.QLabel("Pipeline Evaluation Warnings")
        section_lbl3.setObjectName("sectionHeader")
        right_layout.addWidget(section_lbl3)

        self.warning_list = QtWidgets.QListWidget()
        self.warning_list.setAlternatingRowColors(True)
        right_layout.addWidget(self.warning_list)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        main_layout.addWidget(splitter)

        # Bottom System Status Strip bar
        self.status_label = QtWidgets.QLabel("Diagnostics System Idle. Trigger 'Run Core Rig Performance Diagnostics' verification pipeline.")
        self.status_label.setObjectName("statusLabel")
        main_layout.addWidget(self.status_label)

    def create_connections(self):
        self.analyze_btn.clicked.connect(self.analyze)

    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1E1E1E;
            }
            QLabel#windowTitle {
                font-size: 22px;
                font-weight: bold;
                color: #FFFFFF;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel#windowSubtitle {
                font-size: 11px;
                color: #8C8C8C;
            }
            QLabel#sectionHeader {
                font-size: 11px;
                font-weight: bold;
                color: #8C8C8C;
                text-transform: uppercase;
                margin-top: 5px;
                margin-bottom: 2px;
            }
            QPushButton#primaryBtn {
                background-color: #1F4E79;
                border: 1px solid #2B6CB0;
                border-radius: 4px;
                color: #FFFFFF;
                font-size: 13px;
                font-weight: bold;
                min-height: 36px;
            }
            QPushButton#primaryBtn:hover {
                background-color: #2B6CB0;
            }
            QFrame#MetricCard {
                background-color: #252526;
                border: 1px solid #333333;
                border-radius: 6px;
            }
            QLabel#cardTitle {
                font-size: 10px;
                font-weight: bold;
                color: #8C8C8C;
            }
            QLabel#cardValue {
                font-size: 24px;
                font-weight: bold;
                color: #E5E5E5;
            }
            QLabel#cardSubtitle {
                font-size: 10px;
                color: #666666;
            }
            QTableWidget, QListWidget {
                background-color: #252526;
                alternate-background-color: #2D2D2D;
                color: #CCCCCC;
                border: 1px solid #333333;
                border-radius: 4px;
                font-size: 12px;
            }
            QTableWidget::item, QListWidget::item {
                padding-left: 8px;
            }
            QListWidget::item {
                color: #EF6868;
                padding-top: 4px;
                padding-bottom: 4px;
            }
            QHeaderView::section {
                background-color: #333333;
                color: #AAAAAA;
                padding-left: 8px;
                border: none;
                font-size: 11px;
                font-weight: bold;
                height: 28px;
            }
            QLabel#statusLabel {
                color: #8C8C8C;
                font-family: monospace;
                font-size: 11px;
            }
        """)

    def populate_summary(self):
        rows = [
            ("Constraints Network Density", self.report["constraints"]),
            ("Dependency Script Expressions", self.report["expressions"]),
            ("Mathematical Utility Elements", self.report["utilities"]),
            ("Deformation SkinClusters", self.report["skinClusters"]),
            ("Target Matrix BlendShapes", self.report["blendShapes"]),
            ("Inverse Kinematic Handles", self.report["ikHandles"])
        ]

        self.summary_table.setRowCount(len(rows))
        for row, (label, value) in enumerate(rows):
            lbl_item = QtWidgets.QTableWidgetItem(label)
            val_item = QtWidgets.QTableWidgetItem(str(value))
            
            # Subtle coloration for risk assessment weight
            if value > 50 and "Density" in label or value > 0 and "Expressions" in label:
                val_item.setForeground(QtGui.QColor(239, 104, 104))
                
            self.summary_table.setItem(row, 0, lbl_item)
            self.summary_table.setItem(row, 1, val_item)

    def populate_utilities(self):
        utilities = sorted(
            self.report["utilityBreakdown"].items(),
            key=lambda x: x[1],
            reverse=True
        )

        self.utility_table.setRowCount(len(utilities))
        for row, (node_type, count) in enumerate(utilities):
            self.utility_table.setItem(row, 0, QtWidgets.QTableWidgetItem(node_type))
            self.utility_table.setItem(row, 1, QtWidgets.QTableWidgetItem(str(count)))

    def populate_warnings(self):
        self.warning_list.clear()
        if not self.report["warnings"]:
            good_item = QtWidgets.QListWidgetItem("SUCCESS >> The active rig layout complies with engine evaluation pipeline parameters.")
            good_item.setForeground(QtGui.QColor(72, 187, 120))
            self.warning_list.addItem(good_item)
            return

        for warning in self.report["warnings"]:
            self.warning_list.addItem(QtWidgets.QListWidgetItem(warning))

    def analyze(self):
        self.report = RigPerformanceAnalyzer.analyze()

        # Update Card Displays with Dynamic Hex Color Grading flags
        score = self.report["score"]
        score_color = "#48BB78" if score >= 80 else ("#ECC94B" if score >= 50 else "#F56565")
        
        self.score_card.set_value(f"{score} / 100", score_color)
        self.rating_card.set_value(self.report["rating"], score_color)
        
        mode_color = "#48BB78" if "PARALLEL" in self.report["evalMode"] else "#F56565"
        self.engine_card.set_value(self.report["evalMode"], mode_color)
        
        gpu_color = "#48BB78" if "ENABLED" in self.report["gpuOverride"] else "#F56565"
        self.gpu_card.set_value(self.report["gpuOverride"], gpu_color)

        self.populate_summary()
        self.populate_utilities()
        self.populate_warnings()

        self.status_label.setText(f"DIAGNOSTICS COMPLETE >> Score: {score} | Profiling Group: {self.report['rating']}")


def show_ui():
    global rig_speed_analyzer_ui
    try:
        rig_speed_analyzer_ui.close()
        rig_speed_analyzer_ui.deleteLater()
    except Exception:
        pass

    rig_speed_analyzer_ui = RigSpeedAnalyzerUI()
    rig_speed_analyzer_ui.show()


if __name__ == "__main__":
    show_ui()