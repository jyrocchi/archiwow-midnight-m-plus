from Options import Accessibility, Choice, OptionList, ProgressionBalancing, Toggle, Visibility

from ..logic.catalog import CLASSES, KEYSTONE_LEVELS, SPECIALIZATIONS


class ProgressionBalance(ProgressionBalancing):
    """Move progression items earlier to reduce the chance of waiting for checks in a multiworld."""

    display_name = "Progression Balance"


class FullAccessibility(Accessibility):
    default = Accessibility.option_full
    visibility = Visibility.none

    @classmethod
    def from_any(cls, data):
        return cls(cls.default)


class GoalDifficulty(Choice):
    """Minimum Mythic+ level for every check and for victory. Higher keys count too.

    Every seed starts with two random Dungeon Permits. The other six are placed in the multiworld.
    """

    display_name = "Minimum Keystone Level"
    option_prueba = KEYSTONE_LEVELS["prueba"]
    option_chill = KEYSTONE_LEVELS["chill"]
    option_express = KEYSTONE_LEVELS["express"]
    option_normal = KEYSTONE_LEVELS["normal"]
    option_hard = KEYSTONE_LEVELS["hard"]
    option_insano = KEYSTONE_LEVELS["insano"]
    default = option_chill

    @classmethod
    def get_option_name(cls, value):
        return f"{super().get_option_name(value)} (+{value})"


def _specialization_reference() -> str:
    specs_by_class = {class_id: [] for class_id in CLASSES}
    for spec in SPECIALIZATIONS.values():
        specs_by_class[spec["class_id"]].append(spec["name"])
    return "\n".join(
        f"{entry['name']}: {', '.join(specs_by_class[class_id])}"
        for class_id, entry in CLASSES.items()
    )


class SelectedSpecializations(OptionList):
    __doc__ = (
        f"[size=13sp]Class / Spec Reference — Type 3+ letters in Edit\n{_specialization_reference()}[/size]"
    )

    display_name = "List your Class/Spec ('warlock_affliction' for example)"
    # OptionList preserves duplicates so generation can report them as errors.
    valid_keys = frozenset(SPECIALIZATIONS)
    default = ("warlock_affliction",)


class SpellsUnlock(Toggle):
    """Add spell permits for your selected specializations as filler rewards in existing checks.

    Combat Log Auto requires the matching permit to use a locked spell during a keystone.
    """

    display_name = "Spells Unlock"


class VictoryRequirement(Choice):
    """Any Spec: Time each of the eight dungeons once, using any mix of unlocked specs.

    All Specs: Time all eight dungeons with every selected spec. With three specs, that is 24 timed keys.

    WARNING: All Specs is a very time-consuming victory requirement, especially with multiple classes or specs.
    Recommended for long-term Archipelago sessions. Specialization reward checks are separate from victory.
    """

    display_name = "Victory Requirement"
    option_any_spec = 0
    option_all_specs = 1
    default = option_any_spec


def before_options_defined(options):
    options.update({
        "progression_balancing": ProgressionBalance,
        "accessibility": FullAccessibility,
        "selected_specializations": SelectedSpecializations,
        "spell_unlocks": SpellsUnlock,
        "goal_difficulty": GoalDifficulty,
        "victory_requirement": VictoryRequirement,
    })
    return options


def after_options_defined(options):
    pass


def before_option_groups_created(groups):
    return {
        "Goal": [ProgressionBalance, GoalDifficulty, VictoryRequirement],
        "Character": [SelectedSpecializations, SpellsUnlock],
        **groups,
    }


def after_option_groups_created(groups):
    return groups
