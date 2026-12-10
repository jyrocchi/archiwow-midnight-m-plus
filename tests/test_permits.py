import pytest

from generate_catalog import generate_tables
from logic.catalog import PERMITS
from logic.permits import ALL_PERMITS_RULE, ANY_PERMIT_RULE, PERMIT_RULES, permit_error


@pytest.mark.parametrize("location_name", [
    "Altar of Fangs - Defeat Rav'i",
    "Altar of Fangs - Enemy Forces 50%",
    "Altar of Fangs - Keystone Completed",
    "Altar of Fangs - Complete as Demonology Warlock",
])
def test_altar_checks_require_altar_permit(location_name):
    location = next(location for location in generate_tables()["locations"] if location["name"] == location_name)
    initial_permits = {PERMITS["murder_row"], PERMITS["voidscar_arena"]}
    assert permit_error(location["requires"], initial_permits) == "Required item: Dungeon Permit: Altar of Fangs."
    assert permit_error(location["requires"], initial_permits | {PERMITS["altar_of_fangs"]}) is None


def test_short_checks_and_victory_unlock_independently():
    assert permit_error(ANY_PERMIT_RULE, set())
    assert permit_error(ANY_PERMIT_RULE, {PERMITS["voidscar_arena"]}) is None
    assert "1 still missing" in permit_error(ALL_PERMITS_RULE, set(PERMITS.values()) - {PERMITS["voidscar_arena"]})
    assert permit_error(ALL_PERMITS_RULE, set(PERMITS.values())) is None


def test_every_generated_check_has_a_permit_rule_the_client_recognizes():
    supported_rules = PERMIT_RULES.keys() | {ANY_PERMIT_RULE, ALL_PERMITS_RULE}
    assert all(location["requires"] in supported_rules for location in generate_tables()["locations"])
