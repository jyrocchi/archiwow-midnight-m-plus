from typing import Optional, Any
from BaseClasses import MultiWorld


# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the category, False to disable it, or None to use the default behavior
def before_is_category_enabled(multiworld: MultiWorld, player: int, category_name: str) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the item, False to disable it, or None to use the default behavior
def before_is_item_enabled(multiworld: MultiWorld, player: int, item:  dict[str, Any]) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the location, False to disable it, or None to use the default behavior
def before_is_location_enabled(multiworld: MultiWorld, player: int, location:  dict[str, Any]) -> Optional[bool]:
    world = multiworld.worlds[player]
    if check_set := location.get("keystone_check_set"):
        return {
            "legacy": world.keystone_result_checks == 0,
            "result": world.keystone_result_checks >= 1,
            "overtime": world.keystone_result_checks == 1,
        }[check_set]
    specialization = location.get("specialization_id")
    if specialization is None:
        return None
    options = world.options
    if location["spec_check_mode"] == "training":
        # Keep the old addresses usable when reconstructing a seed that already had Training.
        return (
            world.legacy_training_enabled
            and specialization in options.selected_specializations.value
        )
    return (
        bool(options.multi_spec.value or options.multi_class.value)
        and options.spec_check_mode.current_key == location["spec_check_mode"]
        and specialization in options.selected_specializations.value
    )

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the event, False to disable it, or None to use the default behavior
def before_is_event_enabled(multiworld: MultiWorld, player: int, event:  dict[str, Any]) -> Optional[bool]:
    return None
