# Midnight Season 2 Mythic+ Setup

1. Install Archipelago 0.6.8 and place `manual_wowmidnight_riceware.apworld` in its `custom_worlds` folder.
2. Generate a template in the Launcher or copy a provided example YAML. Set the game and the options section to `Manual_WoWMidnight_Riceware`. Put one YAML per player in the `Players` folder and run Generate.
3. Host the resulting ZIP with Archipelago Server. Use `--release_mode auto --collect_mode disabled` so Victory sends every remaining item in the winning player's world to its recipient. Open Manual Client, enter the server address (for example, `127.0.0.1:38230`), select `Manual_WoWMidnight_Riceware` and connect using the YAML's slot name. You can also open the generated `.apmanual` file to load the game.
4. In the Manual tab, expand a green dungeon to find its checks and enabled specializations. Report eligible boss, forces, completion and specialization checks as you earn them in WoW.
5. In the Goal panel, expand a dungeon and mark each qualifying run in time under its specialization. After you have all eight permits and have timed the required keys, click **Victory**.

With multiple selected specs, the first one in the YAML is available at the start. Receive each other spec's Specialization Permit before using it. Permits are placed among existing checks, including dungeon and specialization completion checks in Full mode.

All gameplay verification is manual. Keep a record of your timed runs from this session and use only enabled specializations and permitted dungeons.
