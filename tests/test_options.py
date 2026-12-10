import pytest
import yaml

from logic.validation import validate_specializations
from validate_project import GAME_ID, ROOT


@pytest.mark.parametrize("example", sorted((ROOT / "examples").glob("*.yaml")), ids=lambda path: path.stem)
def test_example_options(example):
    data = yaml.safe_load(example.read_text(encoding="utf-8"))
    assert data["game"] == GAME_ID
    options = data[GAME_ID]
    assert set(options) == {"goal_difficulty", "selected_specializations", "victory_requirement"}
    validate_specializations(options["selected_specializations"])


@pytest.mark.parametrize("selected,error", [
    ([], "at least one"),
    (["warlock_demo"], "Unknown"),
    (["warlock_affliction"] * 2, "duplicate"),
])
def test_reject_invalid_selection(selected, error):
    with pytest.raises(ValueError, match=error):
        validate_specializations(selected)
