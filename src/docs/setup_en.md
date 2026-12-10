# Midnight Season 2 Mythic+ Setup

1. Install Archipelago 0.6.8 and place `wowmidnights2.apworld` in its `custom_worlds` folder.
2. Open **Options Creator** from the Launcher and select `WoWMidnightS2`. Choose your character, minimum keystone level, and victory goal, then export the YAML to `Players`. You can also copy one of the example YAMLs.
3. Host the resulting ZIP with Archipelago Server. Use `--release_mode auto --collect_mode disabled` so Victory sends every remaining item in the winning player's world to its recipient. Open **JyroPielago MidnightS2** and connect using the address and slot name, or open the generated `.apmanual` file to select the slot.
4. In **Combat Log**, select your WoW Retail folder and start with **Auto: on** before entering the dungeon. To report a run using the addon instead, copy the export and select **Journey → Import Run from Clipboard**.
5. In **Journey**, expand a dungeon to see its checks and specializations. After you have all eight permits and timed the required keys, the client reports Victory and releases any remaining rewards automatically if the server permits releasing.

In **Character**, list at least one class/spec ID (such as `warlock_affliction`). You can mix classes and roles. You start with two random Dungeon Permits and one randomly chosen spec from your selection. Receive each other spec's Specialization Permit before using it. Selecting multiple specs adds a reward check per dungeon and selected spec.

Only runs started during this session with an enabled specialization and the corresponding Dungeon Permit count.
