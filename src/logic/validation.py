from collections.abc import Sequence

from .catalog import SPECIALIZATIONS


def validate_specializations(selected: Sequence[str]) -> None:
    if not selected:
        raise ValueError("selected_specializations must contain at least one specialization.")
    unknown = [spec for spec in selected if not isinstance(spec, str) or spec not in SPECIALIZATIONS]
    if unknown:
        raise ValueError(f"Unknown selected_specializations: {unknown!r}. Use class_spec IDs.")
    if len(set(selected)) != len(selected):
        raise ValueError("selected_specializations contains duplicate IDs.")
