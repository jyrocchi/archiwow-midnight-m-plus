import io
import json
import os
import pickle
import subprocess
import zlib
from collections import Counter, namedtuple
from pathlib import Path
from zipfile import ZipFile

import pytest
import yaml

from build_apworld import pack_world
from generate_catalog import generate_tables
from logic.catalog import KEYSTONE_LEVELS, PERMITS, SPECIALIZATIONS, SPECIALIZATION_PERMITS, SPELL_PERMITS, SPELL_PERMIT_SPECS
from validate_project import AP_VERSION, GAME_ID, ROOT, WORLD_PACKAGE

GOAL = "Time the Midnight Season 2 Dungeons"
NETWORK_SLOT = namedtuple("NetworkSlot", "name game type group_members")


class SeedReader(pickle.Unpickler):
    """Read the data emitted by the pinned test generator without importing AP."""

    def find_class(self, module, name):
        if (module, name) == ("NetUtils", "NetworkSlot"):
            return NETWORK_SLOT
        if (module, name) == ("NetUtils", "SlotType"):
            return int
        raise pickle.UnpicklingError(f"Unexpected AP seed type: {module}.{name}")


@pytest.fixture(scope="module")
def installation(tmp_path_factory):
    ap_dir = os.environ.get("ARCHIPELAGO_DIR")
    if not ap_dir:
        pytest.skip("Set ARCHIPELAGO_DIR to run the real Windows Archipelago integration tests.")
    ap = Path(ap_dir).resolve()
    manifest = json.loads((ap / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(manifest["version"]) == AP_VERSION
    filename = f"{WORLD_PACKAGE}.apworld"
    candidate = tmp_path_factory.mktemp("package") / filename
    pack_world(candidate)
    installed = ap / "custom_worlds" / filename
    already_installed = installed.exists()
    if already_installed:
        assert installed.read_bytes() == candidate.read_bytes(), f"Different APWorld already present at {installed}."
    else:
        with installed.open("xb") as output:
            output.write(candidate.read_bytes())
    try:
        yield ap
    finally:
        if not already_installed and installed.read_bytes() == candidate.read_bytes():
            installed.unlink()


def example(filename):
    return yaml.safe_load((ROOT / "examples" / f"{filename}.yaml").read_text(encoding="utf-8"))


def generate(ap, folder, players, seed=30319):
    inputs = folder / "Players"
    inputs.mkdir(parents=True)
    output = folder / "output"
    output.mkdir()
    for player in players:
        (inputs / f"{player['name']}.yaml").write_text(yaml.safe_dump(player), encoding="utf-8")
    result = subprocess.run(
        [str(ap / "ArchipelagoGenerate.exe"), "--player_files_path", str(inputs),
         "--outputpath", str(output), "--seed", str(seed), "--spoiler", "3"],
        cwd=ap, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        input="", env={**os.environ, "PYTHONUTF8": "1"},
    )
    return result, list(output.glob("AP_*.zip"))


def read_seed(ap, folder, players, seed=30319):
    result, archives = generate(ap, folder, players, seed)
    assert result.returncode == 0 and len(archives) == 1, result.stdout + result.stderr
    with ZipFile(archives[0]) as archive:
        raw = archive.read(next(name for name in archive.namelist() if name.endswith(".archipelago")))
        assert raw[0] == 3
        data = SeedReader(io.BytesIO(zlib.decompress(raw[1:]))).load()
        spoiler = archive.read(next(name for name in archive.namelist() if name.endswith("_Spoiler.txt"))).decode("utf-8")
        manual_slots = {}
        for name in archive.namelist():
            if name.endswith(".apmanual"):
                with ZipFile(io.BytesIO(archive.read(name))) as manual:
                    manifest = json.loads(manual.read("archipelago.json"))
                    assert manifest["game"] == GAME_ID
                    manual_slots[manifest["player_name"]] = manifest["player"]
    return data, spoiler, manual_slots


def check_slot(data, slots, player, expected_checks):
    slot = slots[player["name"]]
    options = player[GAME_ID]
    started = 2
    selected = options["selected_specializations"]
    spell_permits = {
        key for key, specs in SPELL_PERMIT_SPECS.items()
        if options.get("spell_unlocks", False) and specs.intersection(selected)
    }
    spec_permits = len(selected) > 1
    package = data["datapackage"][GAME_ID]
    assert data["slot_info"][slot].game == GAME_ID
    locations = [
        location for location in generate_tables()["locations"] if not location.get("victory")
        and location.get("keystone_check_set") not in {"legacy", "overtime"}
        and (
            "specialization_id" not in location or (
                 spec_permits and location["spec_check_mode"] == "full"
                 and location["specialization_id"] in selected
            )
        )
    ]
    assert len(data["locations"][slot]) == len(locations) == expected_checks
    assert set(data["locations"][slot]) == {package["location_name_to_id"][location["name"]] for location in locations}
    assert package["location_name_to_id"][GOAL] not in data["locations"][slot]

    item_name_to_id = package["item_name_to_id"]
    starter_ids = data["precollected_items"][slot]
    assert len(starter_ids) == len(set(starter_ids)) == started + spec_permits
    expected_pool = Counter({item_name_to_id[name]: 1 for name in PERMITS.values()})
    if spec_permits:
        expected_pool.update(item_name_to_id[SPECIALIZATION_PERMITS[spec]] for spec in selected)
    assert set(starter_ids) <= expected_pool.keys()
    expected_pool.subtract(starter_ids)
    spell_ids = {item_name_to_id[f"Spell Permit: {SPELL_PERMITS[key]['name']}"] for key in spell_permits}
    expected_pool.update(spell_ids)
    assert all(
        flags == 0 for checks in data["locations"].values()
        for item, recipient, flags in checks.values()
        if recipient == slot and item in spell_ids
    )
    assert item_name_to_id["Headpat!"] == 1009
    expected_pool[item_name_to_id["Headpat!"]] = expected_checks - sum(expected_pool.values())
    actual_pool = Counter(
        item for checks in data["locations"].values() for item, recipient, _ in checks.values()
        if recipient == slot
    )
    assert actual_pool == +expected_pool

    slot_data = data["slot_data"][slot]
    assert slot_data["keystone_result_checks"] == 2
    assert slot_data["goal_difficulty"] == KEYSTONE_LEVELS[options["goal_difficulty"]]
    assert {"main_class", "multi_spec", "multi_class", "role"}.isdisjoint(slot_data)
    assert slot_data["spec_check_mode"] == 1
    assert slot_data["victory_requirement"] == (options["victory_requirement"] == "all_specs")
    assert slot_data["selected_specializations"] == tuple(options["selected_specializations"])
    assert slot_data["starting_dungeons"] == started
    assert slot_data["specialization_permits_enabled"] is spec_permits
    assert slot_data["specialization_training_enabled"] is False
    assert set(slot_data["spell_permits"]) == spell_permits
    starting_items = {item_name_to_id[PERMITS[dungeon]] for dungeon in slot_data["starting_dungeon_ids"]}
    starter = slot_data["starting_specialization_id"]
    assert starter in selected
    if spec_permits:
        starting_items.add(item_name_to_id[SPECIALIZATION_PERMITS[starter]])
    assert starting_items == set(starter_ids)


def test_all_modalities_and_mixed_multiworld(installation, tmp_path):
    single = example("single_spec")
    single[GAME_ID]["goal_difficulty"] = "prueba"
    any_spec = example("warlock_any_spec")
    all_specs = example("warlock_all_specs")
    healer = example("multiclass_healer")
    druid = example("warlock_any_spec")
    druid["name"] = "DruidMultiSpec"
    druid[GAME_ID]["selected_specializations"] = [
        key for key, spec in SPECIALIZATIONS.items() if spec["class_id"] == "druid"
    ]
    mixed_roles = example("warlock_any_spec")
    mixed_roles["name"] = "MixedRoles"
    mixed_roles[GAME_ID]["selected_specializations"] = ["warlock_affliction", "druid_guardian", "priest_holy"]
    death_knight = example("single_spec")
    death_knight["name"] = "BloodDeathKnight"
    death_knight[GAME_ID]["selected_specializations"] = ["death_knight_blood"]
    vengeance = example("single_spec")
    vengeance["name"] = "VengeanceDH"
    vengeance[GAME_ID]["selected_specializations"] = ["demon_hunter_vengeance"]
    no_interrupt = example("single_spec")
    no_interrupt["name"] = "PreservEvoker"
    no_interrupt[GAME_ID]["selected_specializations"] = ["evoker_preservation"]
    cases = [(single, 44), (any_spec, 68), (all_specs, 68), (healer, 84),
             (druid, 76), (example("multiclass_dps"), 84), (mixed_roles, 68), (death_knight, 44),
             (vengeance, 44), (no_interrupt, 44)]
    for role, count in (("tank", 92), ("healer", 100), ("dps", 260)):
        player = example("multiclass_dps")
        player["name"] = f"All{role}"
        player[GAME_ID]["selected_specializations"] = [
            key for key, spec in SPECIALIZATIONS.items() if spec["role"] == role
        ]
        cases.append((player, count))
    for player, _ in cases:
        player[GAME_ID]["spell_unlocks"] = True
    disabled = example("single_spec")
    disabled["name"] = "SpellsOff"
    disabled[GAME_ID]["spell_unlocks"] = False
    cases.append((disabled, 44))
    official = {"name": "OfficialTest", "game": "ChecksFinder", "ChecksFinder": {}}
    data, spoiler, slots = read_seed(installation, tmp_path, [player for player, _ in cases] + [official])
    assert len(slots) == len(cases)
    official_slot = data["connect_names"]["OfficialTest"][1]
    assert data["slot_info"][official_slot].game == "ChecksFinder"
    assert len(data["locations"][official_slot]) > 0
    assert any(recipient != owner for owner, checks in data["locations"].items() for _, recipient, _ in checks.values())
    playthrough = spoiler.split("Playthrough:", 1)[1]
    for player, count in cases:
        check_slot(data, slots, player, count)
        assert f"{GOAL} ({player['name']})" in playthrough


def test_warlock_seed_is_reproducible_and_permits_unlock_in_order(installation, tmp_path):
    player = example("warlock_any_spec")
    first, spoiler, slots = read_seed(installation, tmp_path / "first", [player])
    player[GAME_ID].update(starting_dungeons=8, spec_check_mode="short", accessibility="minimal",
                           starting_specialization="warlock_destruction",
                           main_class="mage", multi_spec=False, multi_class=True, role="healer")
    second, _, _ = read_seed(installation, tmp_path / "second", [player])
    check_slot(first, slots, player, 68)
    for key in ("locations", "precollected_items", "slot_data", "spheres"):
        assert first[key] == second[key]
    package = first["datapackage"][GAME_ID]
    permit_ids = {name: package["item_name_to_id"][name] for name in PERMITS.values()}
    spec_ids = {
        spec: package["item_name_to_id"][SPECIALIZATION_PERMITS[spec]]
        for spec in player[GAME_ID]["selected_specializations"]
    }
    dungeon_codes = set(permit_ids.values())
    permit_codes = dungeon_codes | set(spec_ids.values())
    found = set(first["precollected_items"][1])
    locations = {location["id"]: location for location in generate_tables()["locations"]}
    for sphere in first["spheres"]:
        for address in sphere.get(1, ()):
            location = locations[address]
            if spec := location.get("specialization_id"):
                assert found & dungeon_codes
                assert spec_ids[spec] in found
            else:
                assert permit_ids[f"Dungeon Permit: {location['name'].split(' - ', 1)[0]}"] in found
        found.update({first["locations"][1][address][0] for address in sphere.get(1, ())} & permit_codes)
    assert found == permit_codes
    assert f"{GOAL}: __Victory__" in spoiler.split("Playthrough:", 1)[1]


def test_invalid_yaml_fails_before_fill(installation, tmp_path):
    player = example("warlock_any_spec")
    player[GAME_ID]["selected_specializations"] = ["warlock_affliction"] * 2
    result, archives = generate(installation, tmp_path, [player])
    assert not archives
    assert "selected_specializations contains duplicate IDs" in result.stdout + result.stderr


def test_starting_specialization_varies_with_seed(installation, tmp_path):
    player = example("warlock_any_spec")
    starters = set()
    for seed in (30319, 30320):
        data, _, slots = read_seed(installation, tmp_path / str(seed), [player], seed)
        check_slot(data, slots, player, 68)
        starters.add(data["slot_data"][slots[player["name"]]]["starting_specialization_id"])
    assert len(starters) == 2
