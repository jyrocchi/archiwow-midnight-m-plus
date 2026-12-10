from Options import Choice, OptionList, Range, Toggle

from ..logic.catalog import CLASSES, DUNGEONS, KEYSTONE_LEVELS


class GoalDifficulty(Choice):
    """Minimum Mythic+ level for every check and for victory: Chill +10, Express +12, Normal +15, Hard +18, Insano +20."""

    display_name = "Goal Difficulty"
    option_chill = KEYSTONE_LEVELS["chill"]
    option_express = KEYSTONE_LEVELS["express"]
    option_normal = KEYSTONE_LEVELS["normal"]
    option_hard = KEYSTONE_LEVELS["hard"]
    option_insano = KEYSTONE_LEVELS["insano"]
    default = option_chill


MainClass = type("MainClass", (Choice,), {
    "__module__": __name__,
    "__doc__": "Your class when Multi-Class is disabled.",
    "display_name": "Main Class",
    "default": CLASSES["warlock"]["index"],
    **{f"option_{class_id}": entry["index"] for class_id, entry in CLASSES.items()},
})


class MultiSpec(Toggle):
    """Enable at least two specializations and allow more than one per class."""

    display_name = "Multi-Spec"


class MultiClass(Toggle):
    """Enable at least two classes. All enabled specializations must match your selected role."""

    display_name = "Multi-Class"


class Role(Choice):
    """The shared role when Multi-Class is enabled. Any is only allowed without Multi-Class."""

    display_name = "Role"
    option_any = 0
    option_tank = 1
    option_healer = 2
    option_dps = 3
    default = option_any


class SelectedSpecializations(OptionList):
    """List of enabled class_spec IDs, such as warlock_affliction or druid_restoration."""

    display_name = "Selected Specializations"
    # OptionList preserves duplicates so generation can report them as errors.
    default = ("warlock_affliction",)


class SpecCheckMode(Choice):
    """
    Short: Complete any Mythic+ dungeon at the selected difficulty with each enabled specialization.
    Recommended for shorter Archipelago sessions.

    Full: Complete all eight Mythic+ dungeons at the selected difficulty with every enabled specialization.
    These are reward checks only. Full can be combined with Any Spec victory.
    WARNING: This is a very time-consuming challenge, especially when multiple classes and
    specializations are selected. Recommended for long-term Archipelago sessions.
    """

    display_name = "Specialization Check Mode"
    option_short = 0
    option_full = 1
    default = option_short


class VictoryRequirement(Choice):
    """
    Any Spec: Complete all eight Mythic+ dungeons in time at the selected difficulty using any enabled specialization.
    All Specs: Complete all eight Mythic+ dungeons in time at the selected difficulty with every enabled specialization.
    """

    display_name = "Victory Requirement"
    option_any_spec = 0
    option_all_specs = 1
    default = option_any_spec


class StartingDungeons(Range):
    """Number of randomly selected Dungeon Permits you start with."""

    display_name = "Starting Dungeons"
    range_start = 1
    range_end = len(DUNGEONS)
    default = 2


def before_options_defined(options):
    options.update({
        "goal_difficulty": GoalDifficulty,
        "main_class": MainClass,
        "multi_spec": MultiSpec,
        "multi_class": MultiClass,
        "role": Role,
        "selected_specializations": SelectedSpecializations,
        "spec_check_mode": SpecCheckMode,
        "victory_requirement": VictoryRequirement,
        "starting_dungeons": StartingDungeons,
    })
    return options


def after_options_defined(options):
    pass


def before_option_groups_created(groups):
    return groups


def after_option_groups_created(groups):
    return groups
