from dataclasses import replace
from datetime import datetime, timedelta, timezone
from os import utime

from logic.combat_checks import CombatLogChecks, key_result
from logic.combat_log import CombatLogProvider


HEADER = "COMBAT_LOG_VERSION,22,ADVANCED_LOG_ENABLED,1,BUILD_VERSION,12.1.7,PROJECT_ID,1"
START = 'CHALLENGE_MODE_START,"Murder Row",2813,587,10,[162,10,9]'
RESET = "CHALLENGE_MODE_END,2813,0,0,0,0.000000,0.000000"
END = "CHALLENGE_MODE_END,2813,1,10,1114598,278.000000,2000.000000"
ZONE = 'ZONE_CHANGE,2813,"Murder Row",23'


def line(payload, at, offset="-3"):
    return f"{at:%m/%d/%Y %H:%M:%S}.{at.microsecond // 1000:03}{offset}  {payload}\r\n".encode()


def append(path, data):
    with path.open("ab") as output:
        output.write(data)


def test_live_v22_metadata_and_local_spec(tmp_path):
    logs = tmp_path / "_retail_" / "Logs"
    logs.mkdir(parents=True)
    provider = CombatLogProvider(str(tmp_path))
    path = logs / "WoWCombatLog-121026_220000.txt"
    utc_minus_three = timezone(timedelta(hours=-3))
    stamp = provider.started_at.astimezone(utc_minus_three) + timedelta(milliseconds=1)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    teammate = f"COMBATANT_INFO,Player-1234-ABCDEF,{stats},105,[(1,2,3)],()"
    local = f"COMBATANT_INFO,Player-1234-ABBCCD,{stats},261,[(1,2,3)],()"
    flags = 'SPELL_HEAL,Player-1234-ABCDEF,"Other",0x512,0x0,Player-1234-ABBCCD,"Local",0x511,0x0,42,"Heal",0x2'
    death = 'UNIT_DIED,0000000000000000,nil,0x80000000,0x80000000,Creature-0-0-2813-9-123-ABC,"NPC",0xa48,0x0,0'
    append(path, b"".join(line(payload, stamp) for payload in (
        HEADER, ZONE, RESET, START, teammate, local, flags, teammate,
        'ENCOUNTER_START,3101,"Kystia, Test",8,5,2813', death,
        'ENCOUNTER_END,3101,"Kystia, Test",8,5,0,59087',
        'ENCOUNTER_START,3101,"Kystia, Test",8,5,2813',
        'ENCOUNTER_END,3101,"Kystia, Test",8,5,1,59087',
        END, RESET,
    )))
    events, errors = provider.poll()
    assert not errors
    assert len(events) == 15
    assert events[1].instance_id == 2813 and events[1].dungeon_id is None
    assert events[2].key_result == "Reset / empty end"
    assert (events[3].dungeon_id, events[3].key_level) == (587, 10)
    assert events[4].spec_id is events[5].spec_id is events[7].spec_id is None
    assert events[6].name == "LOCAL_PLAYER_IDENTIFIED" and events[6].spec_id == 261
    assert events[9].name == "UNIT_DIED" and events[9].encounter_id == 3101
    assert [event.encounter_result for event in events if event.encounter_result] == ["Wipe", "Kill"]
    assert events[-2].key_result == "Completed (timing unknown)"
    assert (events[-2].spec_id, events[-2].dungeon_id, events[-2].key_level) == (261, 587, 10)
    assert events[-1].key_result == "Reset / empty end"
    assert events[3].event_at == stamp
    assert events[3].delay_ms == (events[3].read_at - stamp).total_seconds() * 1000
    assert key_result(events[-2]) == "timed"
    assert key_result(replace(events[-2], duration_ms=2040000)) == "timed"
    assert key_result(replace(events[-2], duration_ms=2040001)) == "overtime"
    assert key_result(replace(events[-2], build="12.1.5")) == "completed"

    scope = tmp_path / "slot.json"
    sync = CombatLogChecks()
    sync.observe_access(scope, {"murder_row"}, {"rogue_subtlety"}, 10, provider.started_at)
    reports = [report for event in events if (report := sync.consume(event))]
    assert [(slot, run.result, run.bosses) for slot, run in reports] == [
        (scope, "partial", {3101}), (scope, "timed", {3101}),
    ]

    sync.observe_access(scope, set(), set(), 10, provider.started_at)
    sync.observe_access(scope, {"murder_row"}, {"rogue_subtlety"}, 10, stamp + timedelta(seconds=1))
    assert not any(sync.consume(event) for event in events)


def test_live_tail_skips_history_and_handles_splits_rotation_and_truncation(tmp_path):
    logs = tmp_path / "Logs"
    logs.mkdir()
    initial = logs / "WoWCombatLog.txt"
    archived = logs / "WoWCombatLog-archived.txt"
    future = datetime.now(timezone.utc) + timedelta(seconds=2)
    archived.write_bytes(line(ZONE, future, "0"))
    utime(archived, (1, 1))
    initial.write_bytes(line(START, future, "0") + b"unfinished historical")
    provider = CombatLogProvider(str(logs))
    assert provider.latest_log == initial
    append(archived, line(ZONE, future, "0"))
    utime(archived, (1, 1))
    assert provider.poll() == ([], [])

    old = provider.started_at - timedelta(seconds=1)
    split_line = line('ZONE_CHANGE,2813,"Vívido",23', future, "0")
    split_at = split_line.index("í".encode()) + 1
    append(initial, b" line\r\n" + line(ZONE, old, "0") + split_line[:split_at])
    assert provider.poll() == ([], [])
    append(initial, split_line[split_at:])
    events, _ = provider.poll()
    assert [event.detail for event in events] == ["Vívido (difficulty 23)"]
    assert provider.poll() == ([], [])

    rotated = logs / "WoWCombatLog-rotated.txt"
    initial.rename(rotated)
    initial.write_bytes(line(START, future, "0"))
    append(rotated, line(END, future, "0"))
    utime(rotated, (2, 2))
    events, _ = provider.poll()
    assert provider.latest_log == initial
    assert {event.name for event in events} == {"CHALLENGE_MODE_START", "CHALLENGE_MODE_END"}
    assert next(event for event in events if event.name == "CHALLENGE_MODE_END").dungeon_id is None

    initial.write_bytes(b"")
    assert provider.poll() == ([], [])
    append(initial, line(END, future, "0"))
    events, _ = provider.poll()
    assert len(events) == 1 and events[0].dungeon_id is None
    assert "no matching start" in events[0].detail


def test_unsupported_version_and_empty_end(tmp_path):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    now = provider.started_at.astimezone(timezone(timedelta(hours=2))) + timedelta(milliseconds=1)
    path = logs / "WoWCombatLog.txt"
    append(path, b"".join(line(payload, now, "2") for payload in (
        HEADER.replace(",22,", ",99,"), START, HEADER, START,
        'ENCOUNTER_END,3101,"Kystia",8,5,1,0',
        "CHALLENGE_MODE_END,2813,1,9,1114598,10.0,100.0",
    )))
    events, _ = provider.poll()
    assert [event.name for event in events] == [
        "COMBAT_LOG_VERSION", "COMBAT_LOG_VERSION", "CHALLENGE_MODE_START", "ENCOUNTER_END", "CHALLENGE_MODE_END",
    ]
    assert "unsupported" in events[0].detail
    assert events[2].event_at == now
    assert events[3].encounter_result == "Empty / unconfirmed end"
    assert events[4].key_result == "Incomplete / unconfirmed end"
