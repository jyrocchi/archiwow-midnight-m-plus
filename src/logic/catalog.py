import json
from importlib.resources import files


def _load_catalog(filename):
    parent = __package__.rpartition(".")[0]
    package = f"{parent}.catalog" if parent else "catalog"
    return json.loads(files(package).joinpath(filename).read_text(encoding="utf-8"))


SEASON = _load_catalog("midnight_s2.json")
DUNGEONS = {entry["id"]: entry for entry in SEASON["dungeons"]}
CLASSES = {entry["id"]: entry for entry in _load_catalog("classes.json")}
SPECIALIZATIONS = {entry["id"]: entry for entry in _load_catalog("specializations.json")}
WOW_IDS = _load_catalog("wow_ids.json")
PERMITS = {
    dungeon_id: f"Dungeon Permit: {dungeon['name']}"
    for dungeon_id, dungeon in DUNGEONS.items()
}
SPECIALIZATION_PERMITS = {
    spec_id: f"Specialization Permit: {spec['name']} {CLASSES[spec['class_id']]['name']}"
    for spec_id, spec in SPECIALIZATIONS.items()
}
SPELL_PERMITS = _load_catalog("spell_permits.json")
SPELL_PERMIT_SPECS = {
    key: frozenset(permit["specs"] if "specs" in permit else (
        spec for spec, data in SPECIALIZATIONS.items() if data["class_id"] == permit["class"]
    ))
    for key, permit in SPELL_PERMITS.items()
}


def slot_spell_permits(slot_data):
    keys = slot_data.get("spell_permits", ("mind_freeze",) if slot_data.get("mind_freeze_lock") else ())
    return tuple(key for key in keys if key in SPELL_PERMITS)


KEYSTONE_LEVELS = {"prueba": 2, "chill": 10, "express": 12, "normal": 15, "hard": 18, "insano": 20}
