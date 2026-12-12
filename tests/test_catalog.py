import json
from collections import Counter

from generate_catalog import generate_tables
from logic.catalog import DUNGEONS, PERMITS, SPECIALIZATION_PERMITS, SPELL_PERMITS, SPELL_PERMIT_SPECS, slot_spell_permits
from validate_project import SRC, validate_catalogs, validate_structure


def test_catalog_metadata_and_roles():
    dungeons, classes, specs = validate_catalogs()
    assert len(dungeons) == len(PERMITS) == 8
    assert len(classes) == 13
    assert Counter(spec["role"] for spec in specs) == {"tank": 6, "healer": 7, "dps": 27}
    assert len(DUNGEONS["ruby_life_pools"]["bosses"]) == 3
    assert len(DUNGEONS["temple_of_sethraliss"]["bosses"]) == 4
    items = generate_tables()["items"]
    assert len({item["id"] for item in items}) == len(items) == 48 + len(SPELL_PERMITS)
    assert {item["name"] for item in items if item["category"] == ["Specialization Permits"]} == set(SPECIALIZATION_PERMITS.values())


def test_spell_permit_catalog():
    categories = Counter(permit.get("category", "Spell Permits") for permit in SPELL_PERMITS.values())
    assert categories == {"Spell Permits": 20, "Movement Permits": 37, "CC": 48}
    movement = {key for key, permit in SPELL_PERMITS.items() if permit.get("category") == "Movement Permits"}
    assert {"blessing_of_freedom", "wind_rush_totem", "demonic_gateway"} <= movement
    assert SPELL_PERMITS["mind_freeze"]["item_id"] == 200
    assert SPELL_PERMITS["sigil_of_silence"]["spell_ids"] == [202137]
    assert SPELL_PERMIT_SPECS["sigil_of_silence"] == {"demon_hunter_vengeance"}
    ids = [spell_id for permit in SPELL_PERMITS.values() for spell_id in permit["spell_ids"]]
    assert len(set(ids)) == len(ids)
    assert 73325 not in ids  # Leap of Faith remains unrestricted.
    assert 6770 not in ids  # Sap remains unrestricted.
    assert {47481, 91800, 91797, 357210, 403631, 372245}.isdisjoint(ids)  # Ghoul stuns and Evoker breaths stay free.
    assert SPELL_PERMITS["supernova"]["spell_ids"] == [157980]
    assert SPELL_PERMITS["thunderstorm"]["spell_ids"] == [51490]
    assert SPELL_PERMIT_SPECS["thunderstorm"] == {"shaman_elemental"}
    for key, spell_id, allowed_specs in (
        ("death_grip", 49576, {"death_knight_blood", "death_knight_frost", "death_knight_unholy"}),
        ("gorefiends_grasp", 108199, {"death_knight_blood"}),
        ("abomination_limb", 1263569, {"death_knight_blood"}),
    ):
        assert SPELL_PERMITS[key]["category"] == "CC"
        assert SPELL_PERMITS[key]["spell_ids"] == [spell_id]
        assert SPELL_PERMIT_SPECS[key] == allowed_specs
    for key, spell_id, class_id in (
        ("ring_of_peace", 116844, "monk"),
        ("ursols_vortex", 102793, "druid"),
        ("typhoon", 132469, "druid"),
    ):
        assert SPELL_PERMITS[key]["category"] == "CC"
        assert SPELL_PERMITS[key]["spell_ids"] == [spell_id]
        assert SPELL_PERMITS[key]["class"] == class_id
    assert SPELL_PERMITS["demonic_gateway"]["spell_ids"] == [111771]
    specs = {entry["id"] for entry in validate_catalogs()[2]}
    assert all(permit_specs and permit_specs <= specs for permit_specs in SPELL_PERMIT_SPECS.values())
    assert slot_spell_permits({}) == ()
    assert slot_spell_permits({"mind_freeze_lock": True}) == ("mind_freeze",)
    assert slot_spell_permits({"spell_permits": ["sap", "gouge"]}) == ("gouge",)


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
