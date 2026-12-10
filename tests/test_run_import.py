import pytest

from logic.catalog import DUNGEONS, SPECIALIZATIONS, WOW_IDS
from logic.run_import import parse_run, suggested_checks


def test_wow_ids_cover_the_ap_catalog():
    assert WOW_IDS["dungeons"].keys() == DUNGEONS.keys()
    assert WOW_IDS["specializations"].keys() == SPECIALIZATIONS.keys()
    assert len(set(WOW_IDS["specializations"].values())) == len(SPECIALIZATIONS)
    assert len({entry["map"] for entry in WOW_IDS["dungeons"].values()}) == len(DUNGEONS)
    for dungeon, entry in WOW_IDS["dungeons"].items():
        assert len(set(entry["bosses"])) == len(DUNGEONS[dungeon]["bosses"])


def test_partial_run_only_suggests_bosses_in_new_seeds():
    run = parse_run("WOWMPLUS1|18|587|265|10|1796830000|7499|3101,3102|partial")
    assert suggested_checks(run) == [
        "Murder Row - Defeat Kystia Manaheart", "Murder Row - Defeat Zaen Bladesorrow",
    ]
    assert suggested_checks(run, legacy_forces=True) == [
        "Murder Row - Defeat Kystia Manaheart", "Murder Row - Defeat Zaen Bladesorrow",
        "Murder Row - Enemy Forces 25%", "Murder Row - Enemy Forces 50%",
    ]


def test_overtime_still_suggests_completion_and_spec_checks():
    run = parse_run("WOWMPLUS1|18|587|265|10|1796830000|10000|3101,3102,3103,3105|overtime")
    checks = suggested_checks(run)
    assert not any("Overtime" in name or "Timed" in name for name in checks)
    assert checks[-3:] == [
        "Murder Row - Keystone Completed", "Murder Row - Complete as Affliction Warlock",
        "Complete any Keystone as Affliction Warlock",
    ]
    assert "Murder Row - Keystone Overtime" in suggested_checks(run, legacy_overtime=True)


def test_completed_export_without_a_timer_or_encounter_log_recovers_boss_checks():
    run = parse_run("WOWMPLUS1:18:587:265:15:1796830000:10000:-:completed")
    assert run.bosses == set(WOW_IDS["dungeons"]["murder_row"]["bosses"])
    checks = suggested_checks(run)
    assert sum(" - Defeat " in check for check in checks) == 4
    assert "Murder Row - Keystone Completed" in checks
    assert "Murder Row - Complete as Affliction Warlock" in checks
    assert "Murder Row - Keystone Timed" not in checks
    assert "Murder Row - Keystone Overtime" not in suggested_checks(run, legacy_overtime=True)


@pytest.mark.parametrize("export", [
    "WOWMPLUS1|19|587|265|10|1796830000|7600|3101|partial",
    "WOWMPLUS1|18|587|265|10|1796830000|7600|3456|partial",
    "WOWMPLUS1|18|587|265|1|1796830000|7600|3101|partial",
    "WOWMPLUS1|18|587|265|10|0|7600|3101|partial",
    "WOWMPLUS1|18|587|265|10|1796830000|10001|3101|partial",
    "WOWMPLUS1|18|587|265|10|1796830000|7600|3101|victory",
])
def test_reject_unknown_or_invalid_exports(export):
    with pytest.raises(ValueError):
        parse_run(export)
