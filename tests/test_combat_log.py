from dataclasses import replace
from datetime import datetime, timedelta, timezone
from os import utime

import pytest

from logic.combat_checks import CombatLogChecks, key_result
from logic.combat_log import CombatLogProvider
from logic.catalog import SPELL_PERMITS
from logic.run_import import suggested_checks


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


@pytest.mark.parametrize("changes_during_key", [False, True])
@pytest.mark.parametrize(("second_guid", "second_spec_id", "second_spec", "spell_id", "permit"), [
    ("Player-1-DEF", 250, "death_knight_blood", 49576, "death_grip"),
    ("Player-1-ABC", 65, "paladin_holy", 115750, "blinding_light"),
])
def test_local_character_and_spec_are_identified_at_each_key_start(
    tmp_path, second_guid, second_spec_id, second_spec, spell_id, permit, changes_during_key,
):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    start = provider.started_at + timedelta(seconds=2)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    paladin = 'Player-1-ABC,"Paladin",0x511,0x0'
    second_player = f'{second_guid},"Local",0x511,0x0'
    target = 'Creature-0-123-2813-42-123-000001,"NPC",0x10a48,0x0'
    changed_spec_id = 66 if second_spec_id == 65 else 251
    payloads = [
        (0, HEADER), (1, START), (1, f"COMBATANT_INFO,Player-1-ABC,{stats},66,[(1,2,3)],()"),
        (2, f'SPELL_CAST_SUCCESS,{paladin},{target},853,"Hammer of Justice",0x2'), (3, END),
        (4, 'ZONE_CHANGE,0,"Silvermoon City",0'), (5, HEADER),
        (6, START), (6, f"COMBATANT_INFO,Player-1-234,{stats},66,[(1,2,3)],()"),
        (6, f"COMBATANT_INFO,{second_guid},{stats},{second_spec_id},[(1,2,3)],()"),
        (7, f'SPELL_CAST_SUCCESS,{second_player},{target},{spell_id},"Spell",0x20'), (8, END),
    ]
    if changes_during_key:
        payloads.insert(-1, (7, f"COMBATANT_INFO,{second_guid},{stats},{changed_spec_id},[(1,2,3)],()"))
    append(logs / "WoWCombatLog.txt", b"".join(
        line(payload, start + timedelta(seconds=offset), "0") for offset, payload in payloads
    ))
    events, errors = provider.poll()
    assert not errors
    casts = [event for event in events if event.name == "SPELL_CAST_SUCCESS"]
    assert [(event.spec_id, event.spell_permits) for event in casts] == [
        (66, ("hammer_of_justice",)),
        (second_spec_id, (permit,)),
    ]
    assert casts[1].spec_at == start + timedelta(seconds=6)

    checks = CombatLogChecks()
    checks.observe_access(tmp_path / "slot.json", {"murder_row"}, {"paladin_protection", second_spec},
                          10, provider.started_at, spell_receipts={"hammer_of_justice": None, permit: start})
    reports, diagnostics = [], []
    for event in events:
        if report := checks.consume(event):
            reports.append(report[1])
        if checks.diagnostic:
            diagnostics.append(checks.diagnostic)
    if changes_during_key:
        assert not reports
        assert "The local specialization no longer matches the one recorded at key start." in diagnostics
    else:
        assert [(run.spec, run.result) for run in reports] == [(second_spec, "timed")]


def test_live_tail_skips_history_and_handles_splits_rotation_and_truncation(tmp_path):
    logs = tmp_path / "Logs"
    logs.mkdir()
    initial = logs / "WoWCombatLog.txt"
    archived = logs / "WoWCombatLog-archived.txt"
    future = datetime.now(timezone.utc) + timedelta(seconds=2)
    archived.write_bytes(line(ZONE, future, "0"))
    utime(archived, (1, 1))
    initial.write_bytes(line(ZONE, future, "0") + b"unfinished historical")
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


@pytest.mark.parametrize("initial_header", [True, False])
def test_nalorakk_blood_dk_survives_repeated_or_late_header(tmp_path, initial_header):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    stamp = provider.started_at + timedelta(seconds=2)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    payloads = (
        'CHALLENGE_MODE_START,"Den of Nalorakk",2825,586,9,[162,10,9]',
        f"COMBATANT_INFO,Player-1234-ABBCCD,{stats},250,[(1,2,3)],()",
        HEADER,
        'ZONE_CHANGE,2825,"Den of Nalorakk",8',
        'SPELL_HEAL,Player-1234-ABBCCD,"Local",0x511,0x0,Player-1234-ABBCCD,"Local",0x511,0x0,42,"Heal",0x2',
        'ENCOUNTER_START,3207,"The Hoardmonger",8,5,2825',
        'ENCOUNTER_END,3207,"The Hoardmonger",8,5,1,218163',
        "CHALLENGE_MODE_END,2825,1,9,1342231,331.284546,3677.304199",
    )
    data = line(HEADER, stamp - timedelta(seconds=1), "0") if initial_header else b""
    data += b"".join(line(payload, stamp, "0") for payload in payloads)
    append(logs / "WoWCombatLog.txt", data)
    events, errors = provider.poll()
    assert not errors

    scope = tmp_path / "slot.json"
    checks = CombatLogChecks()
    checks.observe_access(scope, {"den_of_nalorakk"}, {"death_knight_blood"}, 2, provider.started_at)
    reports = [report for event in events if (report := checks.consume(event))]
    [(reported_scope, run), (completed_scope, completed_run)] = reports
    assert reported_scope == completed_scope == scope
    assert run.level == 9 and run.result == "partial"
    assert suggested_checks(run) == ["Den of Nalorakk - Defeat The Hoardmonger"]
    assert completed_run.result == "timed"

    checks.observe_access(scope, {"den_of_nalorakk"}, {"death_knight_blood"}, 10, provider.started_at)
    start = next(event for event in events if event.name == "CHALLENGE_MODE_START")
    assert checks.consume(start) is None
    assert checks.diagnostic == "This slot requires a keystone of +10 or higher."


def test_starting_reader_mid_boss_recovers_ids_without_arming_auto(tmp_path):
    logs = tmp_path / "Logs"
    logs.mkdir()
    path = logs / "WoWCombatLog.txt"
    earlier = datetime.now(timezone.utc) - timedelta(minutes=2)
    path.write_bytes(b"".join(line(payload, earlier, "0") for payload in (
        'CHALLENGE_MODE_START,"Den of Nalorakk",2825,586,10,[162,10,9]',
        HEADER,
        'ENCOUNTER_START,3207,"The Hoardmonger",8,5,2825',
    )))
    provider = CombatLogProvider(str(logs))
    assert provider.recovered_key == (2825, 586, 10)
    assert provider.poll() == ([], [])

    append(path, line('ENCOUNTER_END,3207,"The Hoardmonger",8,5,1,139472', provider.started_at, "0"))
    [kill], errors = provider.poll()
    assert not errors
    assert (kill.dungeon_id, kill.key_level, kill.matched_encounter) == (586, 10, True)
    checks = CombatLogChecks()
    checks.observe_access(tmp_path / "slot.json", {"den_of_nalorakk"}, {"death_knight_blood"}, 2, provider.started_at)
    assert checks.consume(kill) is None
    assert checks.diagnostic == "Boss kill seen, but no eligible keystone start was recorded."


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


@pytest.mark.parametrize(
    ("receipt_second", "cast_before_boss", "enabled", "expected_bosses", "completed", "cast_variant"), [
        (None, False, True, [{3207}], False, "normal"),
        (4, True, True, [], False, "normal"),
        (4, False, True, [{3207}, {3207, 3208}, {3207, 3208, 3209}], True, "normal"),
        (7, False, True, [{3207}], False, "normal"),
        (8, False, True, [{3207}], False, "normal"),
        (12, False, True, [{3207}], False, "normal"),
        (-1, True, True, [{3207}, {3207, 3208}, {3207, 3208, 3209}], True, "normal"),
        (None, False, False, [{3207}, {3207, 3208}, {3207, 3208, 3209}], True, "normal"),
        (None, False, True, [{3207}], False, "damaged_name"),
        (None, False, True, [{3207}], False, "damaged_guid"),
        (4, False, True, [{3207}], False, "damaged_time"),
        (4, False, True, [{3207}], False, "late_line"),
        (-1, False, True, [{3207}, {3207, 3208}, {3207, 3208, 3209}], True, "damaged_time"),
    ],
)
def test_mind_freeze_preserves_checks_before_a_locked_cast(tmp_path, receipt_second, cast_before_boss, enabled,
                                                         expected_bosses, completed, cast_variant):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    start = provider.started_at + timedelta(seconds=2)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    local = 'Player-1234-ABBCCD,"Local",0x511,0x0'
    teammate = 'Player-1234-ABCDEF,"Other",0x512,0x0'
    spell = ',Creature-0-0-2825-9-123-ABC,"NPC",0xa48,0x0,47528,"Mind Freeze",0x10'
    cast = f"SPELL_CAST_SUCCESS,{local}{spell}"
    locked_cast = cast.replace('47528,"Mind Freeze"', '221562,"Asphyxiate"') if receipt_second == 8 else cast
    key = 'CHALLENGE_MODE_START,"Den of Nalorakk",2825,586,10,[162,10,9]'
    combatant = f"COMBATANT_INFO,Player-1234-ABBCCD,{stats},250,[(1,2,3)],()"
    end = "CHALLENGE_MODE_END,2825,1,10,1342231,331.284546,3677.304199"
    payloads = [
        (-1, HEADER), (0, key), (0, combatant),
        (1, f"SPELL_CAST_SUCCESS,{teammate}{spell}"),
        (2, f"SPELL_CAST_FAILED,{local}{spell}"),
        (3, 'ENCOUNTER_START,3207,"The Hoardmonger",8,5,2825'),
        (5, 'ENCOUNTER_END,3207,"The Hoardmonger",8,5,0,2000'),
        (5, 'ENCOUNTER_START,3207,"The Hoardmonger",8,5,2825'),
        (6, 'ENCOUNTER_END,3207,"The Hoardmonger",8,5,1,1000'),
        (7, locked_cast), (8, 'ENCOUNTER_START,3208,"Sentinel of Winter",8,5,2825'),
        (9, 'ENCOUNTER_END,3208,"Sentinel of Winter",8,5,1,1000'),
        (10, 'ENCOUNTER_START,3209,"Nalorakk",8,5,2825'),
        (11, 'ENCOUNTER_END,3209,"Nalorakk",8,5,1,1000'),
        (12, end),
    ]
    if cast_before_boss:
        # A wipe must not activate a pending permit.
        payloads.insert(7, (5, cast))
    lines = []
    for offset, payload in payloads:
        encoded = line(payload, start + timedelta(seconds=offset), "0")
        if offset == 7:
            if cast_variant == "damaged_name":
                encoded = encoded.replace(b"Mind Freeze", b"Mind\xffFreeze")
            elif cast_variant == "damaged_guid":
                encoded = encoded.replace(b"Player-1234-ABBCCD", b"Player-1234-ABB\xffCD")
            elif cast_variant == "damaged_time":
                encoded = b"unreadable time  " + encoded.split(b"  ", 1)[1]
        lines.append(encoded)
    append(logs / "WoWCombatLog.txt", b"".join(lines))
    events, errors = provider.poll()
    assert not errors
    unverified = cast_variant in {"damaged_guid", "damaged_time"}
    assert sum(event.spell_id == 47528 for event in events) == (
        2 if cast_before_boss else int(not unverified and receipt_second != 8)
    )
    assert sum(event.name == "SPELL_CAST_UNVERIFIED" for event in events) == int(unverified)
    if cast_variant == "late_line":
        index = next(i for i, event in enumerate(events) if event.spell_id == 47528)
        events[index] = replace(events[index], event_at=start + timedelta(seconds=5, milliseconds=999))

    received = None if receipt_second is None else start + timedelta(seconds=receipt_second)
    checks = CombatLogChecks()
    scope = tmp_path / "slot.json"
    receipts = {"mind_freeze": None if receipt_second == 8 else received} if enabled else {}
    if receipt_second == 8:
        receipts["asphyxiate"] = None
    checks.observe_access(scope, {"den_of_nalorakk"}, {"death_knight_blood"}, 10,
                          provider.started_at, spell_receipts=receipts)
    reports, diagnostics, notices = [], [], []
    invalidations = []
    deferred_notice = "Mind Freeze permit received: you can use it in your next key. This key did not pass spell verification."
    for event in events:
        if report := checks.consume(event):
            reports.append(report[1])
        if checks.diagnostic:
            diagnostics.append(checks.diagnostic)
        if checks.run_invalidated_notice:
            invalidations.append((event.name, checks.run_invalidated_notice))
        notices.extend((event.name, notice) for notice in checks.spell_notices)
        if receipt_second == 8 and event.spell_id == 221562:
            receipts["mind_freeze"] = received
            checks.observe_access(scope, {"den_of_nalorakk"}, {"death_knight_blood"}, 10,
                                  received, spell_receipts=receipts)
            assert checks.deferred_notices(received) == [deferred_notice]
            assert not checks.deferred_notices(received)
            notices.append(("RECEIVED_ITEMS", deferred_notice))
        if enabled and receipt_second == 4 and event.name == "ENCOUNTER_END":
            expected_pending = {"mind_freeze": "Pending"} if event.encounter_result == "Wipe" else {}
            if event.encounter_result == "Kill" and cast_before_boss:
                expected_pending = {"mind_freeze": "Next key"}
            assert checks.pending_spell_unlocks(scope, receipts) == expected_pending
            assert not checks.pending_spell_unlocks(tmp_path / "other-slot.json", receipts)
        if receipt_second in {7, 8} and event.encounter_result == "Kill" and event.encounter_id == 3208:
            assert checks.pending_spell_unlocks(scope, receipts) == {"mind_freeze": "Next key"}
    assert not checks.pending_spell_unlocks(scope, receipts)
    assert [run.bosses for run in reports if run.result == "partial"] == expected_bosses
    assert any(run.result == "timed" for run in reports) is completed
    if completed:
        assert not invalidations
    else:
        (event_name, notice), = invalidations
        assert event_name == ("SPELL_CAST_UNVERIFIED" if unverified else "SPELL_CAST_SUCCESS")
        assert notice.startswith("Run invalidated: ")
        assert ("Asphyxiate" if receipt_second == 8 else "Mind Freeze") in notice
        assert "Checks already awarded are kept." in notice
    if unverified and not completed:
        assert any("possible Mind Freeze cast could not be verified" in message for message in diagnostics)
    if cast_variant in {"damaged_name", "late_line"}:
        assert any("Mind Freeze used while locked" in message for message in diagnostics)
    if receipt_second == 12:
        assert notices == [("CHALLENGE_MODE_END", deferred_notice)]
    elif receipt_second == 8:
        assert notices == [("RECEIVED_ITEMS", deferred_notice)]
    elif receipt_second == 7 or (receipt_second == 4 and cast_before_boss):
        assert notices == [("SPELL_CAST_SUCCESS", deferred_notice)]
    elif receipt_second == 4:
        assert notices == [("ENCOUNTER_END", "Mind Freeze unlocked: you can now use it in this key.")]
    else:
        assert not notices

    if received is not None:
        # The next key starts with the permit even if the previous run was invalidated.
        events_path = logs / "WoWCombatLog.txt"
        for offset, payload in ((20, key), (20, combatant), (21, cast), (22, end)):
            append(events_path, line(payload, start + timedelta(seconds=offset), "0"))
        retry, errors = provider.poll()
        assert not errors
        reports = [report for event in retry if (report := checks.consume(event))]
        assert [run.result for _, run in reports] == ["timed"]


def test_tracked_spell_ids_and_pet_ownership(tmp_path):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    stamp = provider.started_at + timedelta(seconds=1)
    local = 'Player-1-ABC,"Local",0x511,0x0'
    own_pet = 'Pet-0-123-2813-42-17252-000001,"Felguard",0x1111,0x0'
    other_pet = 'Pet-0-123-2813-42-17252-000002,"Felguard",0x1112,0x0'
    target = 'Creature-0-123-2813-42-123-000001,"NPC",0x10a48,0x0'
    payloads = [HEADER, START, f'SPELL_CAST_SUCCESS,{other_pet},{target},89766,"Axe Toss",0x1']
    expected = []
    for key, permit in SPELL_PERMITS.items():
        for spell_id in permit["spell_ids"]:
            caster = own_pet if spell_id in permit.get("pet_spell_ids", ()) else local
            payloads.append(f'SPELL_CAST_SUCCESS,{caster},{target},{spell_id},"Any locale",0x1')
            expected.append((spell_id, (key,)))
    payloads.extend((
        f'SPELL_CAST_SUCCESS,{local},{target},204490,"Sigil of Silence",0x1',
        f'SPELL_AURA_APPLIED,{local},{target},202137,"Sigil of Silence",0x1',
        f'SPELL_INTERRUPT,{other_pet},{target},89766,"Axe Toss",0x1',
        f'SPELL_CAST_SUCCESS,{other_pet},{target},6358,"Seduction",0x20',
        f'SPELL_CAST_SUCCESS,{own_pet},{target},47481,"Gnaw",0x1',
        f'SPELL_CAST_SUCCESS,{own_pet},{target},91800,"Gnaw",0x1',
        f'SPELL_CAST_SUCCESS,{own_pet},{target},91797,"Monstrous Blow",0x1',
        f'SPELL_CAST_SUCCESS,{local},{target},357210,"Deep Breath",0x4',
        f'SPELL_CAST_SUCCESS,{local},{target},403631,"Breath of Eons",0x40',
        f'SPELL_AURA_APPLIED,{local},{target},372245,"Terror of the Skies",0x4',
        f'SPELL_CAST_SUCCESS,{local},{target},207685,"Sigil of Misery",0x20',
        f'SPELL_CAST_SUCCESS,{own_pet},{target},118905,"Capacitor Totem",0x8',
        f'SPELL_CAST_SUCCESS,{local},{target},49575,"Death Grip effect",0x20',
        f'SPELL_CAST_SUCCESS,{local},{target},1263566,"Abomination Limb effect",0x20',
        f'SPELL_CAST_SUCCESS,{local},{target},1263568,"Abomination Limb effect",0x20',
        f'SPELL_CAST_SUCCESS,{local},{target},142895,"Ring of Peace effect",0x8',
        f'SPELL_CAST_SUCCESS,{local},{target},237371,"Ring of Peace effect",0x8',
        f'SPELL_CAST_SUCCESS,{local},{target},102794,"Ursol\'s Vortex effect",0x8',
        f'SPELL_CAST_SUCCESS,{local},{target},61391,"Typhoon effect",0x8',
        f'SPELL_CAST_SUCCESS,{local},{target},6770,"Sap",0x1',
    ))
    append(logs / "WoWCombatLog.txt", b"".join(line(payload, stamp, "0") for payload in payloads))
    events, errors = provider.poll()
    assert not errors
    assert [(event.spell_id, event.spell_permits) for event in events if event.spell_permits] == expected


@pytest.mark.parametrize("sigil_pending", [False, True])
def test_vengeance_interrupt_permits_unlock_independently(tmp_path, sigil_pending):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    start = provider.started_at + timedelta(seconds=2)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    local = 'Player-1-ABC,"Local",0x511,0x0'
    target = 'Creature-0-123-2813-42-123-000001,"NPC",0x10a48,0x0'
    payloads = [
        (-1, HEADER), (0, START), (0, f"COMBATANT_INFO,Player-1-ABC,{stats},581,[(1,2,3)],()"),
        (1, f'SPELL_CAST_SUCCESS,{local},{target},47528,"Mind Freeze",0x10'),
        (2, 'ENCOUNTER_START,3101,"Kystia",8,5,2813'),
        (3, 'ENCOUNTER_END,3101,"Kystia",8,5,1,1000'),
        (4, f'SPELL_CAST_SUCCESS,{local},{target},183752,"Disrupt",0x1'),
        (5, f'SPELL_CAST_SUCCESS,{local},{target},202137,"Sigil of Silence",0x1'),
        (6, END),
    ]
    append(logs / "WoWCombatLog.txt", b"".join(
        line(payload, start + timedelta(seconds=offset), "0") for offset, payload in payloads
    ))
    events, errors = provider.poll()
    assert not errors
    checks = CombatLogChecks()
    receipts = {"mind_freeze": None, "disrupt": start + timedelta(seconds=2),
                "sigil_of_silence": start + timedelta(seconds=2) if sigil_pending else None}
    checks.observe_access(tmp_path / "slot.json", {"murder_row"}, {"demon_hunter_vengeance", "death_knight_blood"},
                          10, provider.started_at, spell_receipts=receipts)
    notices, reports = [], []
    for event in events:
        if report := checks.consume(event):
            reports.append(report[1].result)
        notices.extend(checks.spell_notices)
    assert notices[0] == "Disrupt unlocked: you can now use it in this key."
    if sigil_pending:
        assert notices[1:] == ["Sigil of Silence unlocked: you can now use it in this key."]
        assert reports == ["partial", "timed"]
    else:
        assert len(notices) == 1
        assert reports == ["partial"]
        assert checks.diagnostic.startswith("Sigil of Silence used while locked.")


@pytest.mark.parametrize(("spec", "spec_id", "permit", "spell_id", "receipt_second", "completed"), [
    ("paladin_holy", 65, "blessing_of_freedom", 1044, None, False),
    ("shaman_restoration", 264, "wind_rush_totem", 192077, None, False),
    ("shaman_restoration", 264, "wind_rush_totem", 192077, 2, True),
    ("priest_holy", 257, "angelic_feather", 73325, None, True),
    ("warlock_affliction", 265, "demonic_gateway", 113896, None, True),
    ("warlock_affliction", 265, "demonic_gateway", 111771, None, False),
])
def test_movement_checks_follow_the_agreed_rules(tmp_path, spec, spec_id, permit, spell_id, receipt_second, completed):
    logs = tmp_path / "Logs"
    logs.mkdir()
    provider = CombatLogProvider(str(logs))
    start = provider.started_at + timedelta(seconds=2)
    stats = "1,265,622,44483,3402,0,0,0,0,861,861,861,24,0,682,682,682,111,920,685,685,685,1179"
    local = 'Player-1-ABC,"Local",0x511,0x0'
    ally = 'Player-1-DEF,"Ally",0x512,0x0'
    payloads = [
        (-1, HEADER), (0, START), (0, f"COMBATANT_INFO,Player-1-ABC,{stats},{spec_id},[(1,2,3)],()"),
        (1, f'SPELL_CAST_SUCCESS,{ally},{local},1044,"Blessing of Freedom",0x2'),
        (1, f'SPELL_CAST_START,{local},{ally},111771,"Demonic Gateway",0x20'),
        (2, 'ENCOUNTER_START,3101,"Kystia",8,5,2813'),
        (3, 'ENCOUNTER_END,3101,"Kystia",8,5,1,1000'),
        (4, f'SPELL_CAST_SUCCESS,{local},{ally},{spell_id},"Spell",0x2'),
        (5, END),
    ]
    append(logs / "WoWCombatLog.txt", b"".join(
        line(payload, start + timedelta(seconds=offset), "0") for offset, payload in payloads
    ))
    events, errors = provider.poll()
    assert not errors
    checks = CombatLogChecks()
    received_at = None if receipt_second is None else start + timedelta(seconds=receipt_second)
    checks.observe_access(tmp_path / "slot.json", {"murder_row"}, {spec}, 10, provider.started_at,
                          spell_receipts={permit: received_at})
    notices, reports = [], []
    for event in events:
        if report := checks.consume(event):
            reports.append(report[1].result)
        notices.extend(checks.spell_notices)

    assert reports == (["partial", "timed"] if completed else ["partial"])
    assert notices == (["Wind Rush Totem unlocked: you can now use it in this key."] if receipt_second else [])
