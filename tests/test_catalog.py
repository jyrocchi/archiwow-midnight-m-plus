import json
from collections import Counter

from generate_catalog import generate_tables
from logic.catalog import DUNGEONS, PERMITS, SPECIALIZATION_PERMITS
from validate_project import SRC, validate_catalogs, validate_structure


def test_catalog_metadata_and_roles():
    dungeons, classes, specs = validate_catalogs()
    assert len(dungeons) == len(PERMITS) == 8
    assert len(classes) == 13
    assert Counter(spec["role"] for spec in specs) == {"tank": 6, "healer": 7, "dps": 27}
    assert len(DUNGEONS["ruby_life_pools"]["bosses"]) == 3
    assert len(DUNGEONS["temple_of_sethraliss"]["bosses"]) == 4
    items = generate_tables()["items"]
    assert len({item["id"] for item in items}) == len(items) == 48
    assert {item["name"] for item in items if item["category"] == ["Specialization Permits"]} == set(SPECIALIZATION_PERMITS.values())


def test_generated_tables_match_catalogs_and_template_structure():
    validate_structure()
    for name, table in generate_tables().items():
        assert json.loads((SRC / "data" / f"{name}.json").read_text(encoding="utf-8")) == table


def test_location_ids_and_requirements():
    locations = generate_tables()["locations"]
    reward_locations = [location for location in locations if not location.get("victory")]
    base = [location for location in reward_locations if "specialization_id" not in location]
    assert len({location["id"] for location in locations}) == len(locations)
    assert len({location["name"] for location in locations}) == len(locations)
    assert sum(" - Defeat " in location["name"] for location in base) == 28
    assert sum(location.get("keystone_check_set") == "legacy" for location in base) == 32
    assert sum(" - Keystone Completed" in location["name"] for location in base) == 8
    assert sum(" - Keystone Timed" in location["name"] for location in base) == 8
    assert sum(location.get("keystone_check_set") == "overtime" for location in base) == 8
    assert sum(location.get("spec_check_mode") == "training" for location in reward_locations) == 40
    for location in reward_locations:
        if location.get("spec_check_mode") in {"short", "training"}:
            assert location["requires"] == "{HasAnyDungeonPermit()}"
        else:
            dungeon_id = next(key for key, dungeon in DUNGEONS.items() if location["name"].startswith(dungeon["name"] + " - "))
            assert location["requires"] == "{HasDungeonPermit(" + dungeon_id + ")}"
    goal, = (location for location in locations if location.get("victory"))
    assert goal["requires"] == "{HasAllDungeonPermits()}"
