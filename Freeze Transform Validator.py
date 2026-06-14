import maya.cmds as mc


WINDOW_NAME = "freezeTransformValidator"

DEFAULT_TRANSFORMS = {
    "translateX": 0.0,
    "translateY": 0.0,
    "translateZ": 0.0,
    "rotateX": 0.0,
    "rotateY": 0.0,
    "rotateZ": 0.0,
    "scaleX": 1.0,
    "scaleY": 1.0,
    "scaleZ": 1.0,
}


class FreezeTransformValidator:
    """Validate transform nodes for unfrozen transforms."""

    ERROR_COLOR = (1.0, 0.25, 0.25)

    def __init__(self):
        self.results = {}

        self.result_list = None
        self.status_text = None
        self.scan_hierarchy_cb = None

    def get_invalid_attributes(self, node, tolerance=0.001):
        """Return transform attributes that differ from default values."""

        invalid_attrs = []

        for attr, expected_value in DEFAULT_TRANSFORMS.items():

            current_value = mc.getAttr(f"{node}.{attr}")

            if abs(current_value - expected_value) > tolerance:
                invalid_attrs.append(
                    (
                        attr,
                        current_value,
                        expected_value
                    )
                )

        return invalid_attrs

    def get_nodes_to_validate(self):
        """Return selected transforms or full hierarchy."""

        selection = mc.ls(sl=True, type="transform")

        if not selection:
            mc.warning("No transform nodes selected.")
            return []

        include_hierarchy = mc.checkBox(
            self.scan_hierarchy_cb,
            q=True,
            value=True
        )

        if not include_hierarchy:
            return sorted(selection)

        nodes = set()

        for node in selection:

            nodes.add(node)

            descendants = mc.listRelatives(
                node,
                ad=True,
                type="transform",
                fullPath=True
            ) or []

            nodes.update(descendants)

        return sorted(nodes)

    def set_error_color(self, node):
        """Highlight node in the Outliner."""

        try:
            mc.setAttr(f"{node}.useOutlinerColor", 1)
            mc.setAttr(
                f"{node}.outlinerColor",
                *self.ERROR_COLOR
            )
        except RuntimeError:
            pass

    def clear_error_color(self, node):
        """Remove Outliner highlight."""

        try:
            mc.setAttr(f"{node}.useOutlinerColor", 0)
        except RuntimeError:
            pass

    def select_result(self):
        """Select node from UI list."""

        selection = mc.textScrollList(
            self.result_list,
            q=True,
            selectItem=True
        )

        if not selection:
            return

        node = selection[0]

        if node in self.results:
            mc.select(node)

    def scan(self, *_):
        """Run validation."""

        self.results.clear()

        mc.textScrollList(
            self.result_list,
            e=True,
            removeAll=True
        )

        nodes = self.get_nodes_to_validate()

        if not nodes:
            return

        issue_count = 0

        for node in nodes:

            invalid_attrs = self.get_invalid_attributes(node)

            if not invalid_attrs:
                self.clear_error_color(node)
                continue

            self.results[node] = invalid_attrs

            self.set_error_color(node)

            issue_count += len(invalid_attrs)

            mc.textScrollList(
                self.result_list,
                e=True,
                append=node
            )

            for attr, current, expected in invalid_attrs:

                mc.textScrollList(
                    self.result_list,
                    e=True,
                    append=(
                        f"    └─ {attr}: "
                        f"{current:.4f} "
                        f"(expected {expected})"
                    )
                )

        mc.text(
            self.status_text,
            e=True,
            label=(
                f"Scanned: {len(nodes)} | "
                f"Failed: {len(self.results)} | "
                f"Issues: {issue_count}"
            )
        )

    def freeze_selected(self, *_):
        """Freeze transforms on selected nodes."""

        selection = mc.ls(sl=True, type="transform")

        if not selection:
            mc.warning("No transform nodes selected.")
            return

        mc.makeIdentity(
            selection,
            apply=True,
            t=True,
            r=True,
            s=True,
            n=False
        )

        self.scan()

    def build_ui(self):
        """Create and display UI."""

        if mc.window(WINDOW_NAME, exists=True):
            mc.deleteUI(WINDOW_NAME)

        mc.window(
            WINDOW_NAME,
            title="Freeze Transform Validator",
            widthHeight=(650, 700),
            sizeable=True
        )

        mc.columnLayout(adj=True)

        mc.separator(h=10)

        mc.text(
            label="Freeze Transform Validator",
            font="boldLabelFont",
            h=35
        )

        mc.separator(h=10)

        self.scan_hierarchy_cb = mc.checkBox(
            label="Include Hierarchy",
            value=True
        )

        mc.separator(h=10)

        mc.rowLayout(
            nc=2,
            adjustableColumn=1
        )

        mc.button(
            label="Scan Selection",
            h=40,
            c=self.scan
        )

        mc.button(
            label="Freeze Selected",
            h=40,
            c=self.freeze_selected
        )

        mc.setParent("..")

        mc.separator(h=10)

        self.status_text = mc.text(
            label="Ready"
        )

        mc.separator(h=5)

        self.result_list = mc.textScrollList(
            allowMultiSelection=False,
            h=550,
            doubleClickCommand=lambda *_: self.select_result()
        )

        mc.showWindow(WINDOW_NAME)


if __name__ == "__main__":
    FreezeTransformValidator().build_ui()