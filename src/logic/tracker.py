"""Build the two WoW tracker trees from a slot's checks, permits and timed runs."""

from dataclasses import dataclass, field

from .catalog import CLASSES, DUNGEONS, PERMITS, SPECIALIZATIONS

AVAILABLE = "available"
LOCKED = "locked"
DONE = "done"
HEADING = "heading"


@dataclass
class Row:
    key: str
    label: str
    status: str
    children: list["Row"] = field(default_factory=list)


def enabled_specs(slot_data):
    return tuple(spec for spec in slot_data.get("selected_specializations", ()) if spec in SPECIALIZATIONS)


def spec_label(spec_id):
    spec = SPECIALIZATIONS[spec_id]
    return f"{spec['name']} {CLASSES[spec['class_id']]['name']}"


def checked_timed_dungeons(location_ids, checked):
    return {
        dungeon_id for dungeon_id, dungeon in DUNGEONS.items()
        if location_ids.get(f"{dungeon['name']} - Keystone Timed") in checked
    }


def dungeon_goal_complete(dungeon_id, specs, timed, all_specs, *, checked_timed=False):
    if checked_timed and (not all_specs or len(specs) == 1):
        return bool(specs)
    recorded = ((dungeon_id, spec) in timed for spec in specs)
    return bool(specs) and (all(recorded) if all_specs else any(recorded))


def goal_ready(slot_data, permits, timed, unlocked_specs, *, server_timed=()):
    selected = enabled_specs(slot_data)
    usable = tuple(spec for spec in selected if spec in unlocked_specs)
    all_specs = bool(slot_data.get("victory_requirement"))
    if all_specs and usable != selected:
        return False
    return set(PERMITS.values()) <= permits and all(
        dungeon_goal_complete(dungeon, usable, timed, all_specs, checked_timed=dungeon in server_timed)
        for dungeon in DUNGEONS
    )


def check_group_status(rows):
    if any(row.status == AVAILABLE for row in rows):
        return AVAILABLE
    if rows and all(row.status == DONE for row in rows):
        return DONE
    return LOCKED


def build_tracker(slot_data, locations, checked, permits, timed, victory_sent=False, *, unlocked_specs=None):
    specs = enabled_specs(slot_data)
    selected = set(specs)
    class_ids = dict.fromkeys(SPECIALIZATIONS[spec]["class_id"] for spec in specs)
    if unlocked_specs is None:
        unlocked_specs = selected
    unlocked_classes = {SPECIALIZATIONS[spec]["class_id"] for spec in unlocked_specs}
    all_specs = bool(slot_data.get("victory_requirement"))
    level = slot_data.get("goal_difficulty", 10)
    server_timed = checked_timed_dungeons({location["name"]: address for address, location in locations.items()}, checked)
    if all_specs:
        goal_text = "all selected specs"
    elif len(specs) == 1:
        goal_text = spec_label(specs[0])
    else:
        goal_text = "any " + ", ".join(CLASSES[class_id]["name"] for class_id in class_ids) + " spec"

    base = {dungeon["name"]: [] for dungeon in DUNGEONS.values()}
    extras = {}
    training = {}
    for location_id, location in sorted(locations.items()):
        dungeon_name = next((category.removeprefix("Dungeons: ") for category in location.get("category", ())
                             if category.startswith("Dungeons: ")), None)
        if spec := location.get("specialization_id"):
            if location.get("spec_check_mode") == "training":
                training[spec] = location_id
            else:
                extras[dungeon_name, spec] = location_id
        elif dungeon_name in base:
            base[dungeon_name].append((location_id, location["name"]))

    def check_row(location_id, name, dungeon_id, unlocked):
        status = DONE if location_id in checked else AVAILABLE if unlocked else LOCKED
        return Row(f"{dungeon_id}:check:{location_id}", name, status)

    dungeon_rows = []
    goal_rows = []
    completed_goals = 0
    for dungeon_id, dungeon in DUNGEONS.items():
        name = dungeon["name"]
        unlocked = PERMITS[dungeon_id] in permits
        status = AVAILABLE if unlocked else LOCKED
        base_rows = [check_row(address, location.removeprefix(f"{name} - "), dungeon_id, unlocked)
                     for address, location in base[name]]
        base_status = check_group_status(base_rows)
        class_rows = []
        reward_rows = list(base_rows)
        for class_id in class_ids:
            spec_rows = []
            for spec in specs:
                if SPECIALIZATIONS[spec]["class_id"] != class_id:
                    continue
                key = f"{dungeon_id}:spec:{spec}"
                can_use = unlocked and spec in unlocked_specs
                full_check = extras.get((name, spec))
                address = full_check or extras.get((None, spec))
                if address:
                    completion = "Keystone Completed" if full_check else "Any Keystone Completed"
                    row = check_row(address, f"{SPECIALIZATIONS[spec]['name']} - {completion}", dungeon_id, can_use)
                    spec_rows.append(row)
                    reward_rows.append(row)
                else:
                    spec_rows.append(Row(key, SPECIALIZATIONS[spec]["name"], base_status if can_use else LOCKED))
                if spec in training:
                    label = f"{SPECIALIZATIONS[spec]['name']} - Time any Keystone (Training)"
                    row = check_row(training[spec], label, dungeon_id, can_use)
                    spec_rows.append(row)
                    reward_rows.append(row)
            class_status = check_group_status(spec_rows)
            class_rows.append(Row(f"{dungeon_id}:class:{class_id}", CLASSES[class_id]["name"], class_status, spec_rows))
        dungeon_rows.append(Row(dungeon_id, name, check_group_status(reward_rows), [
            Row(f"{dungeon_id}:base", "Dungeon checks (any enabled spec)", base_status, base_rows),
            *class_rows,
        ]))

        checked_timed = dungeon_id in server_timed
        complete = dungeon_goal_complete(dungeon_id, specs, timed, all_specs, checked_timed=checked_timed)
        completed_goals += complete
        spec_rows = []
        for spec in specs:
            recorded = (dungeon_id, spec) in timed or (checked_timed and len(specs) == 1)
            can_use = unlocked and spec in unlocked_specs
            spec_rows.append(Row(
                f"timed:{dungeon_id}:{spec}", spec_label(spec), DONE if recorded else AVAILABLE if can_use else LOCKED,
            ))
        if complete and checked_timed and not any(row.status == DONE for row in spec_rows):
            spec_rows.insert(0, Row(f"timed:{dungeon_id}:server", "Keystone Timed (spec not recorded)", DONE))
        goal_rows.append(Row(f"goal:{dungeon_id}", f"{name} ({goal_text})", DONE if complete else status, spec_rows))

    classes = []
    for class_id, entry in CLASSES.items():
        class_status = AVAILABLE if class_id in unlocked_classes else LOCKED
        children = [
            Row(f"class:{spec}", f"{data['name']} ({data['role'].upper() if data['role'] == 'dps' else data['role'].title()})",
                AVAILABLE if spec in unlocked_specs else LOCKED)
            for spec, data in SPECIALIZATIONS.items() if data["class_id"] == class_id
        ]
        classes.append(Row(f"class:{class_id}", entry["name"], class_status, children))

    victory_ready = not victory_sent and goal_ready(slot_data, permits, timed, unlocked_specs, server_timed=server_timed)
    goal_label = f"Goal: {'All Specs' if all_specs else 'Any Spec'} +{level} ({completed_goals}/{len(DUNGEONS)})"
    if victory_sent:
        goal_label += " — Complete"
    right = [
        Row("goal-heading", goal_label, HEADING),
        *goal_rows,
        Row("classes-heading", f"Classes ({len(unlocked_classes)}/{len(class_ids)} unlocked)", HEADING),
        *classes,
    ]
    left = [Row("dungeons-heading", f"Midnight Season 2 Dungeons ({len(permits)}/{len(DUNGEONS)} unlocked)", HEADING), *dungeon_rows]
    return left, right, victory_ready
