# Archiwow Midnight m+ Season2 (Futuramente S3)

**English** · [Español](README.es.md)

An [Archipelago](https://archipelago.gg/) world for **World of Warcraft Retail: Midnight, Mythic+ Season 2**. You play in WoW, and **JyroPielago MidnightS2** sends checks to Archipelago. Dungeon permits unlock the dungeons you can play for your slot.

[Download v0.6.2](https://github.com/jyrocchi/archiwow-midnight-m-plus/releases/tag/v0.6.2) · [`wowmidnights2.apworld`](dist/wowmidnights2.apworld) · [Optional WoW addon](dist/APWoW.zip)

## Installation and Setup

1. Install **Archipelago 0.6.8** and open `wowmidnights2.apworld` with Archipelago Launcher. On Windows, you can also copy it into `C:\ProgramData\Archipelago\custom_worlds\`. To update an existing installation, replace the file and reopen the client. You do not need to regenerate your seed.
2. To configure your slot, open **Archipelago Launcher → Options Creator** and select `WoWMidnightS2`. In **Goal**, set **Progression Balance**, **Minimum Keystone Level**, and **Victory Requirement**. Under **Character → List your Class/Spec → Edit**, type at least three letters of a class or specialization to see suggestions. Export the YAML for your host or start from an [example](examples/). Use a different slot name for each player in a multiworld.
3. Open **Archipelago Launcher → JyroPielago MidnightS2**, enter the server address, and click **Connect**. At the `Enter slot name:` prompt, type your slot name in **Command**.
4. Open **Journey** to see dungeon permits, checks, and timed runs in **Goal**. Set up automatic tracking or use the optional addon to import runs manually.

To play with spell permits, check **Spells Unlock** below the specialization list under **Character** before exporting the YAML. With `spell_unlocks: true`, a new seed places the permits as filler rewards in existing checks.

### Automatic tracking with Combat Log

1. In WoW, enable **Advanced Combat Logging**. Use `/combatlog` to start logging if another addon is not already doing so.

   **Note:** You can skip this step if you have an addon such as Raider.IO that runs `/combatlog` automatically.

2. In **JyroPielago → Combat Log**, click **Browse…** and select the WoW installation, `_retail_`, or `Logs` folder. You can also paste the path and press Enter. The reader follows the latest `WoWCombatLog*.txt` and remembers the folder when you reopen the client.
3. While connected to your slot, switch to **Auto: on** before the keystone starts. The client remembers this setting. **Auto: off** still shows log events without sending new checks.

With **"Auto: on"**, the reader must see the key start and verify that the dungeon and specialization were unlocked at that point before it can send checks. If you open the reader mid-run, it can recover the dungeon ID and key level from the latest 64 MiB of the current log for display. Use the manual import if the reader missed the key start. WoW can take time to write combat events to disk, so checks do not always appear the moment a boss dies.

### Manual import with APWoW

1. Extract [`APWoW.zip`](dist/APWoW.zip) into `World of Warcraft/_retail_/Interface/AddOns`. In WoW, click the APWoW icon to the left of the minimap or type `/apwow` to open the panel.
2. During or after the key, click **Prepare copy** and copy the `WOWMPLUS1:…` report with Ctrl+C.
3. In **Journey**, click **Import Run from Clipboard** and review the proposed checks. If the run belongs to your session and both permissions were unlocked before it started, click **Send checks**. The equivalent commands are `/wow_import <code>` and `/wow_confirm`.

APWoW can recover progress still visible in WoW after reconnecting. Manual import is the emergency fallback: it does not verify spell usage, even for specializations with Spell Permits. If APWoW can verify that the same key finished but cannot verify the timer, the import can grant boss and completion checks. **Keystone Timed** and Goal progress require a verified in-time result.

## Versions and Dependencies

| Component | Version or requirement |
| --- | --- |
| Archipelago | [0.6.8](https://github.com/ArchipelagoMW/Archipelago/tree/0.6.8), tested with the official Windows installer |
| APWorld | **v0.6.2**, Game ID `WoWMidnightS2`; includes the JyroPielago client |
| World of Warcraft | **Retail: Midnight, Mythic+ Season 2**; Combat Log timing and the addon were tested on Retail **12.1.7** |
| Optional WoW addon | **APWoW 0.3.2** for manual imports; not required for automatic Combat Log tracking |
| Manual core | [`manual_stable_20260319`](https://github.com/ManualForArchipelago/Manual/tree/f14927694656a33923817cd1b2ef556cab3eedda), bundled with the APWorld |

Python, Git, and the packages in [`requirements-dev.txt`](requirements-dev.txt) are for building and testing; players do not need to install them.

## Rules and Options

| Option | What it does |
| --- | --- |
| `goal_difficulty` | Minimum key level for checks and Goal: `prueba` (+2), `chill` (+10, default), `express` (+12), `normal` (+15), `hard` (+18), or `insano` (+20). Higher keys count; Mythic 0, Heroic, and Normal do not. |
| `selected_specializations` | Choose at least one [specialization ID](src/catalog/specializations.json). You can combine classes and roles. |
| `spell_unlocks` | Optional. Enable spell permits for the selected specializations. Defaults to `false`. |
| `victory_requirement` | `any_spec` requires timing all eight dungeons using any combination of unlocked specs. `all_specs` requires timing all eight on **each** selected spec: 24 timed keys with three specs, for example. |

- **Permits.** New seeds start with two random dungeon permits. The remaining six are placed in the multiworld. Your starting spec is chosen from the selected list; any others require their own **Specialization Permit**. A key counts only if you start it during the session and already have both permissions. Permits cannot be added through starting inventories or shared through `item_links`.
- **Checks.** New seeds have **44 base checks**: 28 boss encounters and two per dungeon for **Keystone Completed** and **Keystone Timed**. Defeated bosses count even if you abandon the key. Overtime clears count toward completion, but not timing. With multiple selected specs, each dungeon also has one completion check per selected spec. Older seeds keep their original checks and rewards. `Headpat!` is a filler item with no in-game effect.
- **Goal and release.** The client records victory automatically when you meet the goal and have all eight dungeon permits. **Any Spec** also counts `Keystone Timed` checks already confirmed by Archipelago. Timed runs with specialization details are stored locally by server address, seed, and slot. `release_mode: auto` sends the slot’s remaining rewards on victory; if release is disabled, victory still registers and those checks remain pending.

See the [tracker notes](tracker.md), [Blizzard’s dungeon rotation](https://worldofwarcraft.blizzard.com/en-us/news/24294369/), and the [APWoW design notes](docs/addon-midnight.md) for more detail.

## Checks

Completing checks can earn these rewards in Archipelago:

| Reward | Description |
| --- | --- |
| Dungeon permit | Unlocks a specific dungeon for your slot. To earn checks there, you need its permit before starting the key. |
| Spec permit | Unlocks one of your selected specializations for your slot. To earn checks with that spec, you need its permit before starting the key. |
| Spell permit | Optional filler reward for a selected specialization when **Spells Unlock** is enabled. Combat Log Auto validates spell use in Mythic+; the permit does not change the spell in WoW. |
| Headpat! | Filler reward with no in-game effect. |

### Spell permits by class

The catalog contains **105 permits** across **CC**, **Interrupts**, and **Movement**. Only permits applicable to your selected specializations can enter your item pool. They fill existing checks and are never required for progression. Names joined with `/` share one permit.

| Class | CC (48) | Interrupts (20) | Movement (37) |
| --- | --- | --- | --- |
| Death Knight | Asphyxiate; Blinding Sleet; Death Grip; Gorefiend's Grasp (Blood); Abomination Limb (Blood) | Mind Freeze | Death's Advance / Death Charge; Wraith Walk |
| Demon Hunter | Chaos Nova / Void Nova; Imprison; Sigil of Misery | Disrupt; Sigil of Silence (Vengeance) | Fel Rush (Havoc); Infernal Strike (Vengeance); Shift (Devourer); Vengeful Retreat (Havoc, Devourer) |
| Druid | Mighty Bash; Maim; Incapacitating Roar; Hibernate; Cyclone; Ursol's Vortex; Typhoon | Skull Bash (Feral, Guardian); Solar Beam (Balance) | Dash / Tiger Dash; Wild Charge; Stampeding Roar |
| Evoker | Sleep Walk | Quell (Devastation, Augmentation) | Hover / Warp; Rescue; Zephyr |
| Hunter | Intimidation; Binding Shot; Freezing Trap | Counter Shot (Beast Mastery, Marksmanship); Muzzle (Survival); Wailing Arrow (Beast Mastery, Marksmanship) | Disengage; Aspect of the Cheetah; Harpoon (Survival) |
| Mage | Polymorph; Mass Polymorph; Ring of Frost; Dragon's Breath; Supernova | Counterspell | Blink / Shimmer; Alter Time |
| Monk | Leg Sweep; Paralysis; Song of Chi-Ji; Ring of Peace | Spear Hand Strike (Brewmaster, Windwalker) | Roll / Chi Torpedo; Tiger's Lust; Transcendence: Transfer; Flying Serpent Kick (Windwalker) |
| Paladin | Hammer of Justice; Blinding Light | Rebuke (Protection, Retribution); Avenger's Shield / Divine Toll (Protection) | Divine Steed; Blessing of Freedom |
| Priest | Holy Word: Chastise (Holy); Shackle Horror; Psychic Scream | Silence (Shadow) | Angelic Feather |
| Rogue | Cheap Shot; Kidney Shot; Gouge; Blind | Kick | Sprint; Shadowstep (Assassination, Subtlety); Grappling Hook (Outlaw) |
| Shaman | Capacitor Totem; Hex; Thunderstorm (Elemental) | Wind Shear | Gust of Wind / Spirit Walk; Wind Rush Totem; Feral Lunge (Enhancement) |
| Warlock | Shadowfury; Mortal Coil; Seduction / Mesmerize; Fear; Howl of Terror | Spell Lock; Axe Toss (Demonology) | Burning Rush; Demonic Circle: Teleport; Demonic Gateway |
| Warrior | Storm Bolt; Shockwave; Intimidating Shout | Pummel; Disrupting Shout (Protection) | Charge; Heroic Leap; Intervene; Piercing Howl |

**Spell Unlocks** shows the state of each permit. Permits received before starting a key are active immediately. In a valid key, pending permits activate at the next confirmed boss kill or when the key finishes. If you use a locked spell, you keep checks already awarded, but the remaining checks and Goal do not count; pending permits wait until the next key. The client shows red invalidation and blue permit notices. Polymorph and Hex variants share their base permit. Demonic Gateway requires a permit only to place it.

## For AI Agents

### Build and Tests

Run from the repository root in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Optional: enable integration tests with the official Windows generator.
$env:ARCHIPELAGO_DIR = 'C:\ProgramData\Archipelago'

.\.venv\Scripts\python.exe .\scripts\build_apworld.py
.\.venv\Scripts\python.exe .\scripts\build_addon.py
```

`build_apworld.py` validates the catalogs, regenerates Manual data, runs Pytest, and produces `dist/wowmidnights2.apworld`. Integration tests require Archipelago 0.6.8 and refuse to overwrite a different APWorld already installed in `custom_worlds`. If necessary, use a separate test installation or temporarily move the conflicting build outside that directory. Without `ARCHIPELAGO_DIR`, those integration tests are skipped. For a quick catalog and structure check, run `python scripts/validate_project.py`.

Edit the source catalogs in [`src/catalog/`](src/catalog/) rather than generated item, location, or category JSON in `src/data/`. Keep explicit dungeon, boss, and spec indices stable so existing IDs do not change. Eligibility and Combat Log logic are in [`src/logic/`](src/logic/), seed generation hooks in [`src/hooks/`](src/hooks/), and the Lua addon in [`addon/APWoW/`](addon/APWoW/).

### Local Session on Windows

Run this from the repository root. Adjust `$ap` for your test installation. The script generates a fresh test seed and holds the server open on `127.0.0.1:38230`.

```powershell
$ap = 'C:\ProgramData\Archipelago'
$world = '.\dist\wowmidnights2.apworld'
$installed = Join-Path $ap 'custom_worlds\wowmidnights2.apworld'
if ((Test-Path $installed) -and (Get-FileHash $installed).Hash -ne (Get-FileHash $world).Hash) {
    throw 'A different APWorld is installed. Use a separate test installation.'
}
Copy-Item $world $installed

$test = New-Item -ItemType Directory -Path ".\local\test-$(Get-Date -Format yyyyMMdd-HHmmss)" -Force
$players = (New-Item -ItemType Directory -Path (Join-Path $test.FullName 'Players')).FullName
$output = (New-Item -ItemType Directory -Path (Join-Path $test.FullName 'output')).FullName
Copy-Item .\examples\warlock_any_spec.yaml $players

Push-Location $ap
try {
    & "$ap\ArchipelagoGenerate.exe" --player_files_path $players --outputpath $output --seed 30319 --spoiler 3
    if ($LASTEXITCODE -ne 0) { throw 'Seed generation failed' }
    $seed = (Get-ChildItem $output -Filter 'AP_*.zip' | Select-Object -First 1).FullName
    & "$ap\ArchipelagoServer.exe" $seed --host 127.0.0.1 --port 38230 --release_mode auto --collect_mode disabled
} finally {
    Pop-Location
}
```

Open **JyroPielago MidnightS2** and connect to `127.0.0.1:38230` as `WarlockTest`. The server uses the ZIP without extracting it. The example produces **68 checks** (44 base and 24 specialization checks) and requires timing all eight dungeons at **+10** or higher.

To test automatic tracking, use a test Combat Log and the local slot. Verify in **Journey** that boss checks arrive before the key ends and that **Goal** only advances for an in-time completion. Keep local logs, generated seeds, and saves out of Git; `local/` is ignored.
