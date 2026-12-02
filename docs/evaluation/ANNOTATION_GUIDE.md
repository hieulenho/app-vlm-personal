# Annotation Guide

Use `benchmark_annotation.v1` JSON records. Detection/tracking boxes contain frame ID, box, ground-truth track ID, parent class, visibility/occlusion and ignore information. Semantic records separately annotate parent class, subtype and primary/secondary color, with annotator, review status, confidence and evidence references. Identity review records must state `same_instance`/`different_instance`, link status, reviewer and reason.

Allowed semantic values have distinct meanings:

- `unknown`: the reviewed object is present but the label cannot be established;
- `not_visible`: the attribute cannot be seen in this frame;
- `not_annotated`: the dataset did not score the attribute.

Only reviewed annotations are eligible for production claims. A model's `candidate`, `pending`, `rejected`, `unknown` or `stale` result is never promoted to verified ground truth without explicit human review. The versioned vehicle taxonomy defines parent/subtype/color compatibility.
