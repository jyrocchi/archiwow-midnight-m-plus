import json

from validate_project import SRC, ensure, unique, validate_catalogs


def generate_tables():
    dungeons, classes, specs = validate_catalogs()
    class_names = {entry["id"]: entry["name"] for entry in classes}
    categories = {f"Dungeons: {dungeon['name']}": {} for dungeon in dungeons}
    categories.update({"Dungeon Permits": {}, "Specializations": {}, "Specialization Permits": {},
                       "Specialization Training": {}, "Spell Permits": {}, "Movement Permits": {}, "CC": {}, "Victory": {}})
    spell_permits = json.loads((SRC / "catalog" / "spell_permits.json").read_text(encoding="utf-8"))
    items = [
        {"id": permit["item_id"], "name": f"Spell Permit: {permit['name']}",
         "category": [permit.get("category", "Spell Permits")], "count": 1}
        for permit in spell_permits.values()
    ]
    locations = []

    def add_location(address, name, category, requirement, **metadata):
        locations.append({
            "id": address, "name": name, "category": [category], "requires": requirement, **metadata,
        })

    for dungeon in dungeons:
        name = dungeon["name"]
        index = dungeon["index"]
        category = f"Dungeons: {name}"
        requirement = "{HasDungeonPermit(" + dungeon["id"] + ")}"
        offset = 1000 + 100 * index
        items.append({
            "id": 1000 + index, "name": f"Dungeon Permit: {name}",
            "category": ["Dungeon Permits"], "progression": True, "count": 1,
        })
        for boss in dungeon["bosses"]:
            add_location(offset + boss["index"], f"{name} - Defeat {boss['name']}", category, requirement)
        for number, threshold in enumerate((25, 50, 75, 100), start=20):
            add_location(offset + number, f"{name} - Enemy Forces {threshold}%", category, requirement,
                         keystone_check_set="legacy")
        add_location(offset + 24, f"{name} - Keystone Completed", category, requirement)
        add_location(offset + 25, f"{name} - Keystone Timed", category, requirement, keystone_check_set="result")
        # Retain the address for seeds generated during the first live-logging test.
        add_location(offset + 26, f"{name} - Keystone Overtime", category, requirement, keystone_check_set="overtime")

        for spec in specs:
            spec_name = f"{spec['name']} {class_names[spec['class_id']]}"
            add_location(
                10000 + 100 * index + spec["index"], f"{name} - Complete as {spec_name}", category,
                requirement, specialization_id=spec["id"], spec_check_mode="full",
            )

    for spec in specs:
        spec_name = f"{spec['name']} {class_names[spec['class_id']]}"
        items.append({
            "id": 100 + spec["index"], "name": f"Specialization Permit: {spec_name}",
            "category": ["Specialization Permits"], "progression": True, "count": 1,
        })
        add_location(
            20000 + spec["index"], f"Complete any Keystone as {spec_name}", "Specializations",
            "{HasAnyDungeonPermit()}", specialization_id=spec["id"], spec_check_mode="short",
        )
        # Reserved for previously generated seeds. The location hook skips these for new ones.
        add_location(
            22000 + spec["index"], f"Specialization Training - Time any Keystone as {spec_name}",
            "Specialization Training", "{HasAnyDungeonPermit()}",
            specialization_id=spec["id"], spec_check_mode="training",
        )
    add_location(21000, "Time the Midnight Season 2 Dungeons", "Victory", "{HasAllDungeonPermits()}", victory=True)

    for entries, label in ((items, "items"), (locations, "locations")):
        unique(entries, "id", label)
        unique(entries, "name", label)
        entries.sort(key=lambda entry: entry["id"])
    ensure(len(locations) == 485, "Expected 44 base, 40 legacy, 360 specialization, 40 training, and 1 goal.")
    return {"items": items, "locations": locations, "categories": categories}


def write_data():
    for name, table in generate_tables().items():
        (SRC / "data" / f"{name}.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write_data()
