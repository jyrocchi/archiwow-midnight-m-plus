from collections import Counter
from collections.abc import Sequence

from .catalog import CLASSES, SPECIALIZATIONS


def validate_specializations(
    selected: Sequence[str], *, main_class: str, multi_spec: bool, multi_class: bool, role: str
) -> None:
    if not selected:
        raise ValueError("selected_specializations must contain at least one specialization.")
    unknown = [spec for spec in selected if not isinstance(spec, str) or spec not in SPECIALIZATIONS]
    if unknown:
        raise ValueError(f"Unknown selected_specializations: {unknown!r}. Use class_spec IDs.")
    if len(set(selected)) != len(selected):
        raise ValueError("selected_specializations contains duplicate IDs.")
    if main_class not in CLASSES:
        raise ValueError(f"Unknown main_class: {main_class!r}.")

    specs = [SPECIALIZATIONS[spec] for spec in selected]
    class_counts = Counter(spec["class_id"] for spec in specs)
    if multi_spec and len(specs) < 2:
        raise ValueError("multi_spec requires at least two selected specializations.")
    if not multi_spec and max(class_counts.values()) > 1:
        raise ValueError("Select exactly one specialization per class when multi_spec is disabled.")
    if not multi_class:
        if class_counts.keys() != {main_class}:
            raise ValueError("All selected specializations must belong to main_class when multi_class is disabled.")
        return
    if len(class_counts) < 2:
        raise ValueError("multi_class requires specializations from at least two distinct classes.")
    if role not in {"tank", "healer", "dps"} or {spec["role"] for spec in specs} != {role}:
        raise ValueError("With multi_class, select tank, healer, or dps; every selected specialization must match that role.")
