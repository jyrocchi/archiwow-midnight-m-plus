"""Read-only live diagnostics for Retail V22 (https://wowcoach.gg/docs/combat-log)."""

import csv
import os
import re
import stat
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .catalog import SPELL_PERMITS


EVENTS = {
    b"CHALLENGE_MODE_START", b"CHALLENGE_MODE_END", b"ENCOUNTER_START", b"ENCOUNTER_END",
    b"COMBATANT_INFO", b"UNIT_DIED", b"ZONE_CHANGE", b"COMBAT_LOG_VERSION",
}
ACTOR_PREFIXES = (b"SPELL_", b"SWING_", b"RANGE_", b"ENVIRONMENTAL_", b"DAMAGE_")
PERMIT_BY_SPELL_ID = {spell_id: key for key, permit in SPELL_PERMITS.items() for spell_id in permit["spell_ids"]}
PET_SPELL_IDS = {spell_id for permit in SPELL_PERMITS.values() for spell_id in permit.get("pet_spell_ids", ())}
TRACKED_SPELL_FIELD = re.compile(rb",(" + b"|".join(str(spell_id).encode() for spell_id in PERMIT_BY_SPELL_ID) + rb")(?=,|$)")
PLAYER_GUID = re.compile(r"Player-[0-9]+-[0-9a-fA-F]+")
CAST_WITH_UNREADABLE_TIME = re.compile(rb"^[^,]{0,64}(?: {2,}|\t)SPELL_CAST_SUCCESS,")
TIMESTAMP = re.compile(
    rb"(\d{1,2})/(\d{1,2})/(\d{4}) (\d{1,2}):(\d{2}):(\d{2})\.(\d{3})([+-]?\d{1,2})?"
    rb"(?: {2,}|[ \t]*\t)"
)
CHUNK_SIZE = 2 * 1024 * 1024
MAX_LINE_SIZE = 256 * 1024
CONTEXT_BYTES = 64 * 1024 * 1024


def resolve_logs_folder(selection: str) -> Path:
    if not selection.strip():
        raise ValueError("Select the World of Warcraft Retail folder.")
    folder = Path(selection.strip()).expanduser().resolve()
    if folder.name.casefold() == "logs" and folder.is_dir():
        return folder
    if (folder / "_retail_").is_dir():
        return folder / "_retail_" / "Logs"
    if folder.is_dir() and (folder.name.casefold() == "_retail_" or (folder / "Wow.exe").is_file()):
        return folder / "Logs"
    raise ValueError("Select the World of Warcraft installation, its _retail_ folder, or its Logs folder.")


@dataclass(frozen=True)
class CombatLogEvent:
    name: str
    event_at: datetime
    read_at: datetime
    instance_id: int | None = None
    dungeon_id: int | None = None
    key_level: int | None = None
    encounter_id: int | None = None
    encounter_result: str | None = None
    spec_id: int | None = None
    key_result: str | None = None
    detail: str = ""
    duration_ms: int | None = None
    difficulty: int | None = None
    build: str | None = None
    stream: object = None
    spec_at: datetime | None = None
    matched_encounter: bool = False
    spell_id: int | None = None
    timestamp_verified: bool = True
    spell_permits: tuple[str, ...] = ()

    @property
    def delay_ms(self) -> float:
        return (self.read_at - self.event_at).total_seconds() * 1000


class _RetailParser:
    def __init__(self):
        self.version = None
        self.build = None
        self._clear_context()

    def _clear_context(self):
        self.key = None  # instance ID, challenge-mode dungeon ID, keystone level
        self.zone = None
        self.encounter = None  # encounter ID, difficulty ID, instance ID
        self.local_guid = None
        self.specs = {}
        self.last_key_event_at = None

    def parse(self, line: bytes, read_at: datetime, started_at: datetime | None) -> CombatLogEvent | None:
        if line.startswith(b"\xef\xbb\xbf"):
            line = line[3:]
        match = TIMESTAMP.match(line)
        if not match:
            if self.key and (cast := CAST_WITH_UNREADABLE_TIME.match(line)):
                body = line[cast.end():].rstrip(b"\r")
                if candidates := TRACKED_SPELL_FIELD.findall(body):
                    return self._tracked_cast(body, candidates, self.last_key_event_at, read_at, timestamp_verified=False)
            return None
        payload = line[match.end():].rstrip(b"\r")
        name, _, body = payload.partition(b",")
        candidates = TRACKED_SPELL_FIELD.findall(body) if self.key and name == b"SPELL_CAST_SUCCESS" else ()
        actor_candidate = self.local_guid is None and name.startswith(ACTOR_PREFIXES) and b"Player-" in body
        if name not in EVENTS and not (candidates or actor_candidate):
            return None
        try:
            month, day, year, hour, minute, second, ms = map(int, match.groups()[:7])
            offset = match[8]
            tz = timezone(timedelta(hours=int(offset))) if offset is not None else None
            event_at = datetime(year, month, day, hour, minute, second, ms * 1000, tz)
            if offset is None:
                # A missing offset uses the host's local offset for the event date.
                event_at = event_at.astimezone()
        except ValueError:
            if candidates:
                return self._tracked_cast(body, candidates, self.last_key_event_at, read_at, timestamp_verified=False)
            return None
        if started_at is not None and event_at < started_at:
            return None
        try:
            if candidates:
                event = self._tracked_cast(body, candidates, event_at, read_at)
            else:
                event = self._payload(name, body.decode("utf-8"), event_at, read_at)
        except (ValueError, IndexError, csv.Error):
            if name in EVENTS:
                return CombatLogEvent(name.decode(), event_at, read_at, detail="Unrecognized or incomplete layout")
            return None
        if event is not None and self.key:
            self.last_key_event_at = event_at
        return event

    def _tracked_cast(self, body, candidates, event_at, read_at, *, timestamp_verified=True):
        # The previous event anchors an unreadable timestamp in file order only.
        if event_at is None:
            return None
        possible = tuple(dict.fromkeys(PERMIT_BY_SPELL_ID[int(candidate)] for candidate in candidates))
        try:
            fields = next(csv.reader([body.decode("utf-8", errors="replace")], strict=True))
            identity_found = self._identify_local(fields)
            guid = fields[0]
            is_player = PLAYER_GUID.fullmatch(guid) is not None
            known_local_player = is_player and guid == self.local_guid
            flags = int(fields[2], 16) if not known_local_player else 1
            affiliation = flags & 0xF
            other_player = is_player and self.local_guid is not None and not known_local_player
            spell_id = int(fields[8])
            permit = PERMIT_BY_SPELL_ID.get(spell_id)
            if (permit is None or other_player or affiliation in {0x2, 0x4, 0x8}
                    or (guid.startswith(("Pet-", "Creature-", "Vehicle-")) and spell_id not in PET_SPELL_IDS)):
                if identity_found and timestamp_verified:
                    return self._event(b"LOCAL_PLAYER_IDENTIFIED", event_at, read_at, detail="Player GUID with Mine flag")
                return None
            possible = (permit,)
            own_pet = (spell_id in PET_SPELL_IDS and guid.startswith(("Pet-", "Creature-"))
                       and affiliation == 1 and bool(flags & 0x3000))
            if timestamp_verified and (known_local_player or own_pet):
                caster = "local player" if known_local_player else "local pet"
                return self._event(b"SPELL_CAST_SUCCESS", event_at, read_at, spell_id=spell_id,
                                   spell_permits=possible, detail=f"{SPELL_PERMITS[permit]['name']} ({caster})")
        except (ValueError, IndexError, csv.Error):
            pass
        names = ", ".join(SPELL_PERMITS[key]["name"] for key in possible)
        return self._event(b"SPELL_CAST_UNVERIFIED", event_at, read_at, timestamp_verified=timestamp_verified,
                           spell_permits=possible, detail=f"Possible cast ({names}): unreadable layout, source or timestamp")

    def _payload(self, name, body, event_at, read_at):
        if name == b"COMBAT_LOG_VERSION":
            fields = next(csv.reader([body]))
            header = dict(zip(fields[1::2], fields[2::2]))
            version = fields[0] if fields else "?"
            build = header.get("BUILD_VERSION")
            self.version = version == "22" and header.get("PROJECT_ID") == "1"
            # Retail can write another header just after CHALLENGE_MODE_START,
            # even when the client began tailing the file after the first header.
            if not self.version or (self.build is not None and build != self.build):
                self._clear_context()
            self.build = build if self.version else None
            detail = f"V{version}, build {build or '?'}"
            if not self.version:
                detail += " (unsupported format; event decoding paused)"
            if header.get("ADVANCED_LOG_ENABLED") == "0":
                detail += " (advanced logging off)"
            return self._event(name, event_at, read_at, detail=detail)
        if self.version is False:
            return None

        # COMBATANT_INFO contains nested arrays/tuples. Only parse the scalar
        # prefix: Midnight puts the spec immediately before the talents array.
        if name == b"COMBATANT_INFO":
            prefix, marker, _ = body.partition(",[")
            fields = prefix.split(",")
            if not marker or len(fields) < 25 or not fields[0].startswith("Player-"):
                raise ValueError("Invalid combatant")
            guid, spec = fields[0], int(fields[-1])
            self.specs[guid] = (spec if spec > 0 else None, event_at)
            return self._event(name, event_at, read_at, spec_id=spec if spec > 0 and guid == self.local_guid else None,
                               detail="Local player" if guid == self.local_guid else "Group or unconfirmed player")

        fields = next(csv.reader([body], strict=True))
        if name not in EVENTS or name == b"UNIT_DIED":
            identity_found = self._identify_local(fields)
            if name == b"UNIT_DIED":
                return self._event(name, event_at, read_at, detail=f"Destination: {fields[4].split('-')[0]}")
            if identity_found:
                return self._event(b"LOCAL_PLAYER_IDENTIFIED", event_at, read_at, detail="Player GUID with Mine flag")
            return None
        if name == b"ZONE_CHANGE":
            zone, difficulty = int(fields[0]), int(fields[2])
            if zone != (self.key[0] if self.key else self.zone):
                self.encounter = None
                self.specs.clear()
                self.key = None
            self.zone = zone
            return self._event(name, event_at, read_at, instance_id=self.zone, difficulty=difficulty,
                               detail=f"{fields[1]} (difficulty {difficulty})")
        if name == b"CHALLENGE_MODE_START":
            instance_id, dungeon_id, level = map(int, fields[1:4])
            if min(instance_id, dungeon_id) <= 0 or level < 2 or not fields[4].startswith("["):
                raise ValueError("Invalid key start")
            self.key = (instance_id, dungeon_id, level)
            self.zone = instance_id
            self.encounter = None
            # A log file can span multiple characters without a version change.
            self.local_guid = None
            self.specs.clear()
            return self._event(name, event_at, read_at, detail=fields[0])
        if name == b"CHALLENGE_MODE_END":
            instance_id, completed, level, duration_ms = map(int, fields[:4])
            matched_key = self.key if self.key and self.key[0] == instance_id else None
            if completed == level == duration_ms == 0:
                result = "Reset / empty end"
            elif completed == 1 and level >= 2 and duration_ms > 0 and (not matched_key or level == matched_key[2]):
                result = "Completed (timing unknown)"
            else:
                result = "Incomplete / unconfirmed end"
            event = self._event(
                name, event_at, read_at, instance_id=instance_id,
                dungeon_id=matched_key[1] if matched_key else None, key_level=level if level >= 2 else None,
                encounter_id=None, key_result=result, duration_ms=duration_ms,
                detail=f"Completed flag: {completed}; elapsed: {duration_ms} ms"
                       + ("" if matched_key else "; no matching start in this session"),
            )
            if matched_key:
                self.key = self.encounter = None
            return event

        encounter_id, difficulty, size = int(fields[0]), int(fields[2]), int(fields[3])
        if name == b"ENCOUNTER_START":
            instance_id = int(fields[4])
            self.encounter = (encounter_id, difficulty, instance_id)
            return self._event(name, event_at, read_at, instance_id=instance_id, difficulty=difficulty,
                               detail=f"{fields[1]} (difficulty {difficulty}, group {size})")
        success, duration_ms = int(fields[4]), int(fields[5])
        matched_encounter = self.encounter is not None and self.encounter[:2] == (encounter_id, difficulty)
        result = {0: "Wipe", 1: "Kill"}.get(success) if encounter_id > 0 and duration_ms > 0 else None
        event = self._event(
            name, event_at, read_at, encounter_id=encounter_id, encounter_result=result or "Empty / unconfirmed end",
            instance_id=self.encounter[2] if matched_encounter else (self.key[0] if self.key else self.zone),
            difficulty=difficulty, duration_ms=duration_ms, matched_encounter=matched_encounter,
            detail=f"{fields[1]}; success flag: {success}; elapsed: {duration_ms} ms"
                   + ("" if matched_encounter else "; no matching start in this session"),
        )
        if matched_encounter:
            self.encounter = None
        return event

    def _identify_local(self, fields):
        if self.local_guid is not None:
            return False
        for guid_index, flags_index in ((0, 2), (4, 6)):
            if len(fields) > flags_index and PLAYER_GUID.fullmatch(fields[guid_index]):
                try:
                    affiliation = int(fields[flags_index], 16) & 0xF
                except ValueError:
                    continue
                if affiliation == 0x1:
                    self.local_guid = fields[guid_index]
                    return True
        return False

    def _event(self, name, event_at, read_at, **values):
        instance_id, dungeon_id, level = self.key or (self.zone, None, None)
        spec_id, spec_at = self.specs.get(self.local_guid, (None, None))
        defaults = dict(instance_id=instance_id, dungeon_id=dungeon_id, key_level=level,
                        encounter_id=self.encounter[0] if self.encounter else None,
                        spec_id=spec_id, spec_at=spec_at, build=self.build)
        defaults.update(values)
        return CombatLogEvent(name.decode(), event_at, read_at, **defaults)


@dataclass
class _LogCursor:
    offset: int = 0
    partial: bytes = b""
    dropping_line: bool = False
    parser: _RetailParser = field(default_factory=_RetailParser)
    stream: object = field(default_factory=object)

    def lines(self, chunk):
        parts = (self.partial + chunk).split(b"\n")
        self.partial = parts.pop()
        if self.dropping_line and parts:
            parts.pop(0)
            self.dropping_line = False
        if len(self.partial) > MAX_LINE_SIZE or self.dropping_line:
            self.partial = b""
            self.dropping_line = True
        return (line for line in parts if len(line) <= MAX_LINE_SIZE)


class CombatLogProvider:
    """One diagnostic session. Poll serially, preferably off the UI thread."""

    def __init__(self, selection: str):
        self.folder = resolve_logs_folder(selection)
        self._cursors = {}
        files = sorted(self._files(), key=self._recency, reverse=True)
        for _, info in files:
            self._cursors[self._identity(info)] = _LogCursor(info.st_size)
        now = datetime.now(timezone.utc)
        self.started_at = now.replace(microsecond=now.microsecond // 1000 * 1000)
        self.latest_log = files[0][0] if files else None
        self._followed = {self._identity(files[0][1])} if files else set()
        self.recovered_key = self._recover_context(*files[0]) if files else None

    def _recover_context(self, path, info):
        """Restore parser context without delivering historical events to Auto."""
        identity = self._identity(info)
        offset = max(0, info.st_size - CONTEXT_BYTES)
        cursor = _LogCursor(offset)
        try:
            with path.open("rb") as log:
                opened = os.fstat(log.fileno())
                if self._identity(opened) != identity or opened.st_size < info.st_size:
                    return None
                if offset:
                    log.seek(offset - 1)
                    cursor.dropping_line = log.read(1) != b"\n"
                while cursor.offset < info.st_size:
                    chunk = log.read(min(CHUNK_SIZE, info.st_size - cursor.offset))
                    if not chunk:  # Truncated during recovery; the next poll will reopen it.
                        return None
                    cursor.offset += len(chunk)
                    for line in cursor.lines(chunk):
                        cursor.parser.parse(line, self.started_at, None)
        except OSError:
            return None
        self._cursors[identity] = cursor
        return cursor.parser.key

    def _files(self):
        try:
            paths = list(self.folder.iterdir())
        except FileNotFoundError:
            return
        for path in paths:
            name = path.name.casefold()
            if name.startswith("wowcombatlog") and name.endswith(".txt"):
                try:
                    info = path.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if stat.S_ISREG(info.st_mode):
                    yield path, info

    @staticmethod
    def _identity(info):
        return info.st_dev, info.st_ino, getattr(info, "st_birthtime", None)

    @staticmethod
    def _recency(entry):
        path, info = entry
        return info.st_mtime_ns, path.name.casefold()

    def poll(self) -> tuple[list[CombatLogEvent], list[str]]:
        events, errors = [], []
        files = sorted(self._files(), key=self._recency, reverse=True)
        self.latest_log = files[0][0] if files else None
        if files:
            self._followed.add(self._identity(files[0][1]))
        visited = set()
        for path, info in files:
            identity = self._identity(info)
            # A new file can appear before WoW finishes writing to the previous one.
            if identity not in self._cursors:
                self._followed.add(identity)
            if identity in visited or identity not in self._followed:
                continue
            visited.add(identity)
            cursor = self._cursors.setdefault(identity, _LogCursor())
            if info.st_size < cursor.offset:
                cursor = self._cursors[identity] = _LogCursor()
            if info.st_size == cursor.offset:
                continue
            try:
                with path.open("rb") as log:
                    if self._identity(os.fstat(log.fileno())) != identity:
                        continue  # Rotated between discovery and open; retry on the next scan.
                    log.seek(cursor.offset)
                    chunk = log.read(min(CHUNK_SIZE, info.st_size - cursor.offset))
                    read_at = datetime.now(timezone.utc)
            except FileNotFoundError:
                continue
            except OSError as error:
                errors.append(f"{path.name}: {error.strerror or error}")
                continue
            cursor.offset += len(chunk)
            for line in cursor.lines(chunk):
                event = cursor.parser.parse(line, read_at, self.started_at)
                if event:
                    events.append(replace(event, stream=cursor.stream))
        events.sort(key=lambda event: event.event_at)
        return events, errors
