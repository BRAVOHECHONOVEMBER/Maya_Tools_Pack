# Freeze Transform Validator

A lightweight Maya validation tool for identifying transform nodes with non-default translation, rotation, or scale values.

This tool helps artists, riggers, and technical directors quickly locate objects that have not been properly frozen before rigging, publishing, or exporting assets.

---

## Features

* Validate selected transform nodes
* Optional hierarchy scanning
* Detect non-frozen:

  * Translation channels
  * Rotation channels
  * Scale channels
* Highlight invalid nodes in the Maya Outliner
* Display detailed validation results
* Double-click results to select offending nodes
* Freeze selected transforms directly from the UI
* Real-time validation statistics

---

## Why This Tool?

Unfrozen transforms are one of the most common causes of rigging and pipeline issues.

Problems caused by non-frozen transforms include:

* Incorrect control behavior
* Constraint offsets
* Export inconsistencies
* Animation errors
* Unpredictable rig deformation

This validator provides a quick way to identify and correct these issues before they become production problems.

---

## Validation Rules

The following transform values are considered valid:

| Attribute  | Expected Value |
| ---------- | -------------- |
| translateX | 0              |
| translateY | 0              |
| translateZ | 0              |
| rotateX    | 0              |
| rotateY    | 0              |
| rotateZ    | 0              |
| scaleX     | 1              |
| scaleY     | 1              |
| scaleZ     | 1              |

Any attribute that differs from its expected value is reported as an invalid attribute.

---

## Metrics Explained

The status bar displays three validation metrics:

### Validated Nodes

The total number of transform nodes scanned.

Example:

Validated: 25

---

### Invalid Nodes

The number of objects containing at least one invalid transform attribute.

Example:

Invalid Nodes: 3

---

### Invalid Attributes

The total number of individual transform attributes that failed validation.

Example:

Cube01

* translateX
* translateY

Sphere01

* rotateZ

Result:

Invalid Attributes: 3

---

## Usage

### Launch the Tool

Run the Python script inside Maya.

```python
from freeze_transform_validator import FreezeTransformValidator

FreezeTransformValidator().build_ui()
```

### Scan Selection

1. Select one or more transform nodes.
2. Click **Scan Selection**.
3. Review the validation results.

### Include Hierarchy

Enable **Include Hierarchy** to validate all descendant transform nodes under the selected objects.

### Freeze Transforms

1. Select one or more objects.
2. Click **Freeze Selected**.
3. The validator automatically rescans the scene.

---

## Example Output

```text
Validated: 15 nodes | Invalid Nodes: 2 | Invalid Attributes: 5
```

Results:

```text
pCube1
    └─ translateX: 5.0000 (expected 0.0)
    └─ rotateY: 25.0000 (expected 0.0)

pSphere1
    └─ scaleZ: 2.0000 (expected 1.0)
```

---

## Requirements

* Autodesk Maya 2022+
* Python 3

---

## Future Improvements

Planned features include:

* Select All Invalid Nodes
* Fix All Invalid Nodes
* Export Validation Report
* Validation Presets
* Asset Publish Integration
* Progress Bar for Large Scenes
* Additional Validators:

  * Duplicate Names
  * Construction History
  * Namespace Validation
  * Pivot Validation
  * Joint Orientation Validation

---

## License

MIT License
