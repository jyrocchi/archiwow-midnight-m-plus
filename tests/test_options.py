import pytest
import yaml

from logic.validation import validate_specializations
from validate_project import GAME_ID, ROOT


@pytest.mark.parametrize("example", sorted((ROOT / "examples").glob("*.yaml")), ids=lambda path: path.stem)
def test_example_options(example):
    data = yaml.safe_load(example.read_text(encoding="utf-8"))
    assert data["game"] == GAME_ID
    options = data[GAME_ID]
    validate_specializations(
        options["selected_specializations"],
        **{key: options[key] for key in ("main_class", "multi_class", "multi_spec", "role")},
    )


@pytest.mark.parametrize("selected,mode,role,error", [
    ([], "single", "any", "at least one"),
    (["warlock_demo"], "single", "any", "Unknown"),
    (["warlock_affliction"] * 2, "spec", "any", "duplicate"),
    (["druid_guardian"], "single", "any", "main_class"),
    (["warlock_demonology", "warlock_affliction"], "single", "any", "exactly one"),
    (["warlock_affliction"], "spec", "any", "at least two selected"),
    (["warlock_affliction"], "class", "dps", "distinct classes"),
    (["warlock_affliction", "mage_fire"], "class", "any", "match that role"),
    (["warlock_affliction", "druid_guardian"], "both", "tank", "match that role"),
    (["warlock_affliction", "mage_fire", "mage_frost"], "class", "dps", "exactly one"),
])
def test_reject_invalid_selection(selected, mode, role, error):
    with pytest.raises(ValueError, match=error):
        validate_specializations(
            selected, main_class="warlock", multi_spec=mode in {"spec", "both"},
            multi_class=mode in {"class", "both"}, role=role,
        )
