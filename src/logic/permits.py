"""Dungeon Permit requirements shared by generation and Manual Client."""

from .catalog import PERMITS

ANY_PERMIT_RULE = "{HasAnyDungeonPermit()}"
ALL_PERMITS_RULE = "{HasAllDungeonPermits()}"
PERMIT_RULES = {f"{{HasDungeonPermit({dungeon_id})}}": permit for dungeon_id, permit in PERMITS.items()}


def permit_error(requirement: str, received_permits: set[str]) -> str | None:
    if requirement == ANY_PERMIT_RULE:
        if not received_permits:
            return "This check requires at least one Dungeon Permit."
    elif requirement == ALL_PERMITS_RULE:
        missing = len(set(PERMITS.values()) - received_permits)
        if missing:
            return f"Victory requires all eight Dungeon Permits ({missing} still missing)."
    else:
        permit = PERMIT_RULES.get(requirement)
        if permit is not None and permit not in received_permits:
            return f"Required item: {permit}."
    return None
