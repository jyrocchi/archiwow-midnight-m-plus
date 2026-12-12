from generate_catalog import generate_tables
from logic.catalog import DUNGEONS, PERMITS
from logic.timed_store import load_runs, review_file, save_runs
from logic.tracker import AVAILABLE, DONE, LOCKED, build_tracker, checked_timed_dungeons, goal_ready

SPECS = ["warlock_affliction", "warlock_demonology", "warlock_destruction"]


def test_dungeon_and_spec_lists_follow_permits_and_shared_short_checks():
    locations = {
        location["id"]: location for location in generate_tables()["locations"]
        if not location.get("victory") and (
            "specialization_id" not in location
            or location["specialization_id"] in SPECS and location["spec_check_mode"] == "short"
        )
    }
    short_id = next(address for address, location in locations.items() if location.get("specialization_id") == SPECS[0])
    permits = {PERMITS["murder_row"], PERMITS["voidscar_arena"]}
    left, right, ready = build_tracker({"selected_specializations": SPECS}, locations, {short_id}, permits, set())
    dungeons = {row.key: row for row in left}
    assert dungeons["murder_row"].status == dungeons["voidscar_arena"].status == AVAILABLE
    assert dungeons["altar_of_fangs"].status == LOCKED
    warlock = dungeons["murder_row"].children[1]
    assert warlock.label == "Warlock"
    assert [row.status for row in warlock.children] == [DONE, AVAILABLE, AVAILABLE]
    assert [row.status for row in dungeons["altar_of_fangs"].children[1].children] == [DONE, LOCKED, LOCKED]
    assert right[0].label == "Goal: Any Spec +10 (0/8)"
    assert next(row for row in right if row.key == "goal:murder_row").label == "Murder Row (any Warlock spec)"
    assert not ready


def test_goal_accounts_for_any_or_all_selected_specs():
    specs = [*SPECS, "mage_fire", "priest_shadow"]
    options = {"selected_specializations": specs, "goal_difficulty": 18}
    timed = {(dungeon, specs[0]) for dungeon in DUNGEONS}
    _, any_rows, any_ready = build_tracker(options, {}, set(), set(PERMITS.values()), timed)
    assert any_ready
    assert any_rows[1].label.endswith("(any Warlock, Mage, Priest spec)")
    _, all_rows, all_ready = build_tracker(dict(options, victory_requirement=1), {}, set(), set(PERMITS.values()), timed)
    assert not all_ready
    assert all_rows[0].label == "Goal: All Specs +18 (0/8)"
    timed.update((dungeon, spec) for dungeon in DUNGEONS for spec in specs)
    assert build_tracker(dict(options, victory_requirement=1), {}, set(), set(PERMITS.values()), timed)[2]


def test_goal_is_reportable_only_with_all_permits_and_qualifying_specs():
    options = {"selected_specializations": SPECS}
    permits = set(PERMITS.values())
    timed = {(dungeon, SPECS[0]) for dungeon in DUNGEONS}
    assert goal_ready(options, permits, timed, {SPECS[0]})
    assert not goal_ready(options, permits - {PERMITS["murder_row"]}, timed, {SPECS[0]})
    assert not goal_ready(options, permits, timed, set(SPECS[1:]))
    _, right, ready = build_tracker(options, {}, set(), permits, timed, victory_sent=True)
    assert not ready
    assert right[0].label.endswith("(8/8) — Complete")
    assert all(row.key != "victory" for row in right)


def test_goal_recovers_server_timed_checks_without_guessing_specializations():
    locations = {
        location["id"]: location for location in generate_tables()["locations"]
        if location["name"].endswith((" - Keystone Timed", " - Keystone Completed"))
    }
    location_ids = {entry["name"]: address for address, entry in locations.items()}
    checked = {location_ids["Murder Row - Keystone Timed"], location_ids["Ruby Life Pools - Keystone Completed"]}
    server_timed = checked_timed_dungeons(location_ids, checked)
    assert server_timed == {"murder_row"}
    permits = set(PERMITS.values())
    timed = {(dungeon, SPECS[0]) for dungeon in DUNGEONS if dungeon != "murder_row"}
    options = {"selected_specializations": [SPECS[0]], "goal_difficulty": 2}
    _, right, ready = build_tracker(options, locations, checked, permits, set())
    goals = {row.key: row for row in right}
    assert goals["goal-heading"].label == "Goal: Any Spec +2 (1/8)"
    assert goals["goal:murder_row"].children[0].status == DONE
    assert goals["goal:ruby_life_pools"].status == AVAILABLE
    assert not ready
    assert goal_ready(options, permits, timed, {SPECS[0]}, server_timed=server_timed)

    options["selected_specializations"] = SPECS
    _, right, ready = build_tracker(options, locations, checked, permits, timed)
    assert ready
    murder = next(row for row in right if row.key == "goal:murder_row")
    assert murder.children[0].label == "Keystone Timed (spec not recorded)"
    assert all(row.status == AVAILABLE for row in murder.children[1:])

    options["victory_requirement"] = 1
    _, _, ready = build_tracker(options, locations, checked, permits, timed)
    assert not ready
    assert not goal_ready(options, permits, timed, set(SPECS), server_timed=server_timed)


def test_timed_runs_are_persisted_separately_for_each_session(tmp_path):
    path = review_file(tmp_path, "localhost:38231", "100", 0, 1)
    other = review_file(tmp_path, "localhost:38230", "100", 0, 1)
    runs = {("murder_row", SPECS[0])}
    assert load_runs(path) == set()
    save_runs(path, runs)
    assert load_runs(path) == runs
    assert load_runs(other) == set()
    save_runs(path, set())
    assert load_runs(path) == set()


def test_completing_full_spec_check_does_not_require_other_specs_for_goal():
    murder_row_locations = {
        location["id"]: location for location in generate_tables()["locations"]
        if location["name"].startswith("Murder Row - ") and (
            "specialization_id" not in location or location["specialization_id"] in SPECS
        )
    }
    destruction_check = next(
        address for address, location in murder_row_locations.items()
        if location.get("specialization_id") == "warlock_destruction"
    )
    options = {"selected_specializations": SPECS, "spec_check_mode": 1, "victory_requirement": 0}
    permits = {PERMITS["murder_row"]}
    checked = {destruction_check}
    left, right, _ = build_tracker(options, murder_row_locations, checked, permits, set())
    warlock = next(row for row in left if row.key == "murder_row").children[1]
    assert [row.status for row in warlock.children] == [AVAILABLE, AVAILABLE, DONE]
    assert next(row for row in right if row.key == "goal:murder_row").status == AVAILABLE

    _, right, _ = build_tracker(options, murder_row_locations, checked, permits, {("murder_row", SPECS[2])})
    assert next(row for row in right if row.key == "goal:murder_row").status == DONE
    assert right[0].label == "Goal: Any Spec +10 (1/8)"


def test_spec_permits_unlock_existing_full_checks_and_the_class():
    enabled = ["warlock_affliction", "mage_fire"]
    locations = {
        location["id"]: location for location in generate_tables()["locations"]
        if location.get("specialization_id") in enabled and location["spec_check_mode"] == "full"
    }
    options = {"selected_specializations": enabled, "specialization_permits_enabled": True, "spec_check_mode": 1}
    permits = {PERMITS["murder_row"]}
    left, right, _ = build_tracker(options, locations, set(), permits, set(), unlocked_specs={"warlock_affliction"})
    murder = next(row for row in left if row.key == "murder_row")
    mage = next(row for row in murder.children if row.label == "Mage")
    assert mage.status == LOCKED and all(row.status == LOCKED for row in mage.children)
    assert next(row for row in right if row.key == "class:mage").status == LOCKED
    goal = next(row for row in right if row.key == "goal:murder_row")
    assert next(row for row in goal.children if row.label == "Fire Mage").status == LOCKED

    left, right, _ = build_tracker(options, locations, set(), permits, set(), unlocked_specs=set(enabled))
    murder = next(row for row in left if row.key == "murder_row")
    mage = next(row for row in murder.children if row.label == "Mage")
    assert mage.status == AVAILABLE and all(row.status == AVAILABLE for row in mage.children)
    assert next(row for row in right if row.key == "class:mage").status == AVAILABLE


def test_completed_base_and_affliction_only_leave_murder_row_locked():
    locations = {
        location["id"]: location for location in generate_tables()["locations"]
        if location["name"].startswith("Murder Row - ") and (
            "specialization_id" not in location or location["specialization_id"] in SPECS
        )
    }
    checked = {
        address for address, location in locations.items()
        if location.get("specialization_id") in {None, SPECS[0]}
    }
    options = {"selected_specializations": SPECS, "spec_check_mode": 1}
    permits = {PERMITS["murder_row"]}

    def murder_row(checked_locations, unlocked_specs):
        left, _, _ = build_tracker(options, locations, checked_locations, permits, set(), unlocked_specs=unlocked_specs)
        return next(row for row in left if row.key == "murder_row")

    locked = murder_row(checked, {SPECS[0]})
    assert locked.status == locked.children[1].status == LOCKED
    assert locked.children[0].status == DONE
    unlocked = murder_row(checked, set(SPECS[:2]))
    assert unlocked.status == unlocked.children[1].status == AVAILABLE
    complete = murder_row(locations.keys(), set(SPECS))
    assert complete.status == complete.children[1].status == DONE
