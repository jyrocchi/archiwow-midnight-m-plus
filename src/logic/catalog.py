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
KEYSTONE_LEVELS = {"prueba": 2, "chill": 10, "express": 12, "normal": 15, "hard": 18, "insano": 20}
