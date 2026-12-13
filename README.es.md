# Archiwow Midnight m+

[English](README.md) · **Español**

APWorld de [Archipelago](https://archipelago.gg/) para **World of Warcraft Retail: Midnight, Mythic+ Season 2**. Se juega en WoW y los checks se envían desde **JyroPielago MidnightS2**. Recibir un `Dungeon Permit` desbloquea esa mazmorra según las reglas de la sesión.

- [Descargas de la versión v0.6.2](https://github.com/jyrocchi/archiwow-midnight-m-plus/releases/tag/v0.6.2)
- APWorld y cliente JyroPielago MidnightS2: [`dist/wowmidnights2.apworld`](dist/wowmidnights2.apworld)
- Game ID: `WoWMidnightS2`
- YAML de prueba: [`examples/warlock_any_spec.yaml`](examples/warlock_any_spec.yaml)
- Registro de keys: [`tracker.md`](tracker.md)
- Addon de registro manual v0.3.2: [`dist/APWoW.zip`](dist/APWoW.zip) · [guía y diseño](docs/addon-midnight.md)

## Instalación y configuración

1. Instala **Archipelago 0.6.8** y abre `wowmidnights2.apworld` con Archipelago Launcher. También puedes copiarlo a `C:\ProgramData\Archipelago\custom_worlds\`. Si estás actualizando, reemplaza el archivo anterior y vuelve a abrir el cliente; no hace falta regenerar la seed.
2. Para preparar un slot, abre **Archipelago Launcher → Options Creator** y selecciona `WoWMidnightS2`. En **Goal**, configura **Progression Balance**, **Minimum Keystone Level** y **Victory Requirement**. En **Character → List your Class/Spec → Edit**, escribe al menos tres letras de la clase o la spec para ver sugerencias. Exporta el YAML para el anfitrión o parte de un [ejemplo](examples/). Usa nombres de slot distintos en una sesión multijugador.
3. Abre **Archipelago Launcher → JyroPielago MidnightS2**, introduce la dirección del servidor y pulsa **Connect**. Cuando aparezca `Enter slot name:`, escribe tu nombre de slot en **Command** y pulsa Enter.
4. Revisa en **Journey** los permisos, checks y progreso de **Goal**. Configura [Combat Log en vivo](#combat-log-en-vivo) para el envío automático o usa el [addon opcional](#importar-una-key-desde-wow) para importar runs manualmente.

Para jugar con permisos de hechizos, marca **Spells Unlock** debajo de la lista de especializaciones en **Character** antes de exportar el YAML. Con `spell_unlocks: true`, la seed nueva reparte esos permisos como relleno en los checks existentes.

### Combat Log en vivo

1. Abre **JyroPielago MidnightS2 → Combat Log**. Con **Browse…**, elige la carpeta de WoW, `_retail_` o `Logs`. También puedes escribir la ruta y pulsar Enter. El lector empieza al seleccionar la carpeta, sigue el `WoWCombatLog*.txt` más reciente y vuelve a iniciarse al abrir el cliente.
2. Habilita **Advanced Combat Logging** en WoW. Usa `/combatlog` para iniciar el registro si ningún addon lo está haciendo.

   **Nota:** Puedes ignorar este paso si tienes instalado un addon que activa `/combatlog` automáticamente, como Raider.IO.

3. Conecta tu slot y activa **Auto: on** para enviar checks. La preferencia queda guardada. El cliente debe estar abierto y conectado al slot antes de iniciar cada key.
4. Cambia a **Auto: off** para seguir leyendo el log sin enviar checks nuevos. La pestaña muestra los eventos, la hora de lectura, el retraso y por qué no se pudo enviar un check en modo Auto.

Con **"Auto: on"**, el lector debe detectar el inicio de la key y verificar que la mazmorra y la especialización ya estaban desbloqueadas para poder enviar checks. Si abres el lector con una key en curso, puede recuperar el ID de la mazmorra y el nivel de los últimos 64 MiB del log actual para mostrarlos. Si el lector no detectó el inicio, importa el reporte de `/apwow` desde **Journey**. WoW puede tardar en escribir los eventos de combate en el disco, así que los checks no siempre aparecen en el momento en que muere el boss.

`Dungeon ID` es el ID de modo desafío (por ejemplo, Murder Row `587`); `Instance ID` identifica el mapa (`2813`). La spec solo se atribuye al jugador local. Los checks pendientes de confirmación se reintentan en el mismo slot al reconectar. `Reset / empty end` identifica el cierre con ceros.

**Timed** y **Overtime** comparan la duración oficial del cierre con la tabla `MapChallengeMode` de Blizzard, [verificada para Retail 12.1.7](https://wago.tools/db2/MapChallengeMode/csv?build=12.1.7.71401). Si falta la ID de la dungeon o no se puede validar la run, usa **Journey → Import Run from Clipboard** con el código del addon (en caso de emergencia si no se sube automatico `usa el addon /apwow`). El lector trabaja en solo lectura y solo envía a Archipelago los IDs de los checks en modo Auto.

Se contrastó el formato con [WowCoach V22](https://wowcoach.gg/docs/combat-log), [wow-mplus-logs](https://github.com/cody-young/wow-mplus-logs) y logs reales de Retail 12.1.5 y 12.1.7. El retraso incluye lo que tarda WoW en escribir al disco; [Archon describe que Midnight puede tardar varios minutos después del combate](https://www.archon.gg/wow/articles/help/archon-app-help-and-faq).

### Importar una key desde WoW

1. Extrae [`dist/APWoW.zip`](dist/APWoW.zip) en `World of Warcraft/_retail_/Interface/AddOns`. Al entrar a Retail **12.1.7**, haz clic en el icono de APWoW a la izquierda del minimapa o ejecuta `/apwow` para abrir el panel. El addon registra la spec, los bosses y las fuerzas en las Mythic+ de Midnight Season 2.
2. Durante o después de la key, pulsa **Prepare copy** y copia el texto `WOWMPLUS1:…` con Ctrl+C.
3. En **Journey**, pulsa **Import Run from Clipboard** y revisa los checks pendientes. La vista previa todavía no envía nada.
4. Si la key pertenece a esta sesión y ya tenías los permisos al iniciarla, pulsa **Send checks**. Una key válida en tiempo también se añade al panel **Goal**.

En seeds nuevas, importar una key parcial solo propone bosses observados; una key terminada fuera de tiempo puede añadir los checks de completado sin avanzar Goal. La importación manual es el respaldo de emergencia: no verifica el uso de hechizos, aunque la especialización tenga permisos de hechizos en la semilla. El addon no se conecta al servidor ni puede comprobar cuándo recibiste los permisos de mazmorra y especialización.

Si te reconectas en mitad de una key, `/apwow` recupera los bosses y las fuerzas que WoW todavía muestra en la instancia. Si WoW confirma que la misma key terminó durante el corte, el reporte da todos sus bosses y `Keystone Completed`, aunque el tiempo no se pueda verificar. `Keystone Timed` y el progreso de Goal requieren un resultado confirmado en tiempo. Copia el reporte con **Prepare copy** e impórtalo en **Journey**.

## Versiones y dependencias

- **Archipelago 0.6.8**, probado con el instalador oficial para Windows. [Tag `0.6.8`](https://github.com/ArchipelagoMW/Archipelago/tree/0.6.8), commit `54803be064fc7e80c4628777ed0b46a9390f255f`.
- **Manual `manual_stable_20260319`**, commit [`f14927694656a33923817cd1b2ef556cab3eedda`](https://github.com/ManualForArchipelago/Manual/tree/f14927694656a33923817cd1b2ef556cab3eedda). El core y el cliente de Manual se distribuyen dentro del APWorld.
- Para **reconstruir** el archivo: Python 3.14 (probado con 3.14.7), Git y las dependencias fijadas en `requirements-dev.txt`. Para **jugar** basta con Archipelago, el APWorld y acceso a las mazmorras de la rotación en WoW Retail.

## Reglas y opciones

**Dificultad.** `goal_difficulty` fija el mínimo para todos los checks y para la victoria: `prueba` (+2), `chill` (+10, predeterminado), `express` (+12), `normal` (+15), `hard` (+18) o `insano` (+20). No cuentan Mythic 0, Heroic ni Normal. Puedes empezar directamente en el nivel elegido o superior.

**Permisos.** Toda seed nueva entrega dos permisos de mazmorra elegidos al azar y reparte los seis restantes en el Multiworld. Solo cuentan las keys iniciadas durante esta sesión, después de recibir el permiso correspondiente y con una especialización habilitada. Los permisos no se pueden añadir mediante inventarios iniciales ni compartir mediante `item_links`. `Headpat!` es relleno sin efecto en WoW.

El nombre `Headpat!` se usa en las seeds nuevas. Las ya generadas mantienen el nombre de relleno guardado en su paquete de datos.

**Especializaciones.** Incluye al menos un ID en `selected_specializations`. Puedes elegir varias specs de una misma clase o mezclar clases y roles. Los IDs válidos están en [`src/catalog/specializations.json`](src/catalog/specializations.json).

**Permisos de especialización.** La seed elige al azar tu spec inicial entre las seleccionadas. Si solo eliges una, empiezas con esa. Cada otra spec requiere su `Specialization Permit` del Multiworld. Las seeds antiguas conservan sus checks y recompensas originales.

**Checks base.** En las seeds nuevas son 28 encuentros y, por cada mazmorra, `Keystone Completed` y `Keystone Timed`. Una finalización fuera de tiempo da solo `Completed`; una finalización a tiempo puede dar ambos. Los bosses derrotados cuentan aunque se abandone la key. Las seeds anteriores conservan la lista de checks con la que se generaron.

**Checks de especialización.** Si eliges más de una spec, se añade automáticamente un check de completado por mazmorra y spec seleccionada. Con las tres specs de Warlock tienes **68 checks** (44 base y 24 de spec). Una key fuera de tiempo puede dar el check de completado de su spec.

**`victory_requirement`.** `any_spec` requiere las ocho mazmorras en tiempo usando cualquier combinación de specs desbloqueadas. **Alerta:** `all_specs` exige hacer las ocho en tiempo con cada spec seleccionada (24 keys con tres specs; 40 con cinco) y está pensado para sesiones largas. Las keys fuera del tiempo o anteriores a la sesión no cuentan. Los checks de especialización son recompensas separadas de la meta.

Al confirmar la victoria, el servidor libera las recompensas pendientes con `release_mode: auto`. Con `goal` o `enabled`, el cliente solicita la liberación automáticamente. Si el anfitrión la desactivó, la victoria se registra y los checks restantes siguen pendientes.

El panel **Goal** muestra las keys terminadas a tiempo. **Any Spec** también cuenta los checks `Keystone Timed` ya confirmados por Archipelago. El cliente guarda localmente las keys con su especialización, por dirección del servidor, seed y slot. Para una partida nueva de la misma seed con un registro independiente, usa otra dirección o puerto.

El cliente comprueba los permisos de mazmorra y especialización al registrar checks; esta restricción también se aplica a `/send`.

Referencias: [rotación oficial de Blizzard](https://worldofwarcraft.blizzard.com/en-us/news/24294369/), [listado de encuentros](https://conquestcapped.com/guides/wow/mythic-plus-dungeons-list/), [documentación de Manual](https://github.com/ManualForArchipelago/Manual/tree/manual_stable_20260319/docs) y [conexión del cliente](https://github.com/ManualForArchipelago/Manual/blob/manual_stable_20260319/docs/play/connect-client.md).

## Checks

Al completar checks puedes obtener estas recompensas en Archipelago:

| Recompensa | Descripción |
| --- | --- |
| Dungeon permit | Desbloquea una mazmorra concreta para tu slot. Para obtener checks en ella, necesitas su permiso antes de iniciar la key. |
| Spec permit | Desbloquea una de las especializaciones que seleccionaste para tu slot. Para obtener checks con esa spec, necesitas su permiso antes de iniciar la key. |
| Spell permit | Recompensa opcional de relleno para una spec seleccionada si activas **Spells Unlock**. Combat Log Auto verifica el uso del hechizo en M+; el permiso no modifica la habilidad en WoW. |
| Headpat! | Recompensa de relleno sin efecto en WoW. |

### Permisos de hechizos por clase

El catálogo contiene **105 permisos** repartidos en **CC**, **Interrupts** y **Movement**. Solo se incluyen los que corresponden a tus especializaciones seleccionadas. Se reparten en los checks existentes y no son necesarios para progresar. Las habilidades unidas por `/` comparten un permiso.

| Clase | CC (48) | Interrupts (20) | Movement (37) |
| --- | --- | --- | --- |
| Caballero de la Muerte | Asphyxiate; Blinding Sleet; Death Grip; Gorefiend's Grasp (Blood); Abomination Limb (Blood) | Mind Freeze | Death's Advance / Death Charge; Wraith Walk |
| Cazador de Demonios | Chaos Nova / Void Nova; Imprison; Sigil of Misery | Disrupt; Sigil of Silence (Vengeance) | Fel Rush (Havoc); Infernal Strike (Vengeance); Shift (Devourer); Vengeful Retreat (Havoc, Devourer) |
| Druida | Mighty Bash; Maim; Incapacitating Roar; Hibernate; Cyclone; Ursol's Vortex; Typhoon | Skull Bash (Feral, Guardian); Solar Beam (Balance) | Dash / Tiger Dash; Wild Charge; Stampeding Roar |
| Evocador | Sleep Walk | Quell (Devastation, Augmentation) | Hover / Warp; Rescue; Zephyr |
| Cazador | Intimidation; Binding Shot; Freezing Trap | Counter Shot (Beast Mastery, Marksmanship); Muzzle (Survival); Wailing Arrow (Beast Mastery, Marksmanship) | Disengage; Aspect of the Cheetah; Harpoon (Survival) |
| Mago | Polymorph; Mass Polymorph; Ring of Frost; Dragon's Breath; Supernova | Counterspell | Blink / Shimmer; Alter Time |
| Monje | Leg Sweep; Paralysis; Song of Chi-Ji; Ring of Peace | Spear Hand Strike (Brewmaster, Windwalker) | Roll / Chi Torpedo; Tiger's Lust; Transcendence: Transfer; Flying Serpent Kick (Windwalker) |
| Paladín | Hammer of Justice; Blinding Light | Rebuke (Protection, Retribution); Avenger's Shield / Divine Toll (Protection) | Divine Steed; Blessing of Freedom |
| Sacerdote | Holy Word: Chastise (Holy); Shackle Horror; Psychic Scream | Silence (Shadow) | Angelic Feather |
| Pícaro | Cheap Shot; Kidney Shot; Gouge; Blind | Kick | Sprint; Shadowstep (Assassination, Subtlety); Grappling Hook (Outlaw) |
| Chamán | Capacitor Totem; Hex; Thunderstorm (Elemental) | Wind Shear | Gust of Wind / Spirit Walk; Wind Rush Totem; Feral Lunge (Enhancement) |
| Brujo | Shadowfury; Mortal Coil; Seduction / Mesmerize; Fear; Howl of Terror | Spell Lock; Axe Toss (Demonology) | Burning Rush; Demonic Circle: Teleport; Demonic Gateway |
| Guerrero | Storm Bolt; Shockwave; Intimidating Shout | Pummel; Disrupting Shout (Protection) | Charge; Heroic Leap; Intervene; Piercing Howl |

**Spell Unlocks** muestra el estado de cada permiso. Los recibidos antes de iniciar una llave están activos desde el inicio. En una llave válida, los permisos pendientes se activan con la próxima baja de jefe confirmada o al terminar la llave. Si usas una habilidad bloqueada, conservas los checks ya otorgados, pero no cuentan los que quedan ni el Goal; los permisos pendientes se reservan para la próxima llave. El cliente avisa en rojo al invalidar una run y en azul cuando un permiso se activa o queda reservado para la siguiente llave. Las variantes de Polymorph y Hex comparten su permiso base. Demonic Gateway solo requiere permiso al colocarlo.

## Para agentes de IA

### Build y pruebas

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
# Opcional: habilita las pruebas reales del generador de Archipelago en Windows.
$env:ARCHIPELAGO_DIR = 'C:\ProgramData\Archipelago'
.\.venv\Scripts\python.exe .\scripts\build_apworld.py
.\.venv\Scripts\python.exe .\scripts\build_addon.py
```

El build valida los catálogos, regenera los datos de Manual, verifica la estructura, ejecuta Pytest y empaqueta `dist/wowmidnights2.apworld`. La integración usa un APWorld temporal en `custom_worlds` y no sobrescribe una versión distinta ya instalada. Si tienes allí un build anterior con el mismo nombre, muévelo temporalmente fuera de `custom_worlds` antes de ejecutar la integración. Sin `ARCHIPELAGO_DIR`, se ejecutan las pruebas que no requieren Archipelago. Para solo comprobar catálogos y estructura: `python scripts/validate_project.py`.

Los catálogos editables están en `src/catalog/`; el generador crea `items.json`, `locations.json` y `categories.json` en `src/data/`. Los índices explícitos de dungeon, boss y spec mantienen los IDs estables al reordenar el JSON o al elegir otras specs o dificultad. Conserva esos índices al modificar una temporada publicada. `src/hooks/` integra las opciones, el filtrado por slot, los permisos iniciales y las reglas. `src/logic/` contiene la lógica independiente; `tests/` cubre datos, opciones, victoria y generación. `examples/` incluye configuraciones listas para editar.

### Sesión local en Windows

Desde la raíz del proyecto en PowerShell, ajusta `$ap` si Archipelago se instaló en otra carpeta. Usa una carpeta de prueba nueva para cada ejecución.

```powershell
$ap = 'C:\ProgramData\Archipelago'
$world = '.\dist\wowmidnights2.apworld'
$installed = Join-Path $ap 'custom_worlds\wowmidnights2.apworld'
if ((Test-Path $installed) -and (Get-FileHash $installed).Hash -ne (Get-FileHash $world).Hash) {
    throw 'Ya hay un APWorld distinto instalado. Usa una instalación de prueba separada.'
}
Copy-Item $world $installed

$test = New-Item -ItemType Directory -Path ".\local\test-$(Get-Date -Format yyyyMMdd-HHmmss)" -Force
$players = (New-Item -ItemType Directory -Path (Join-Path $test.FullName 'Players')).FullName
$output = (New-Item -ItemType Directory -Path (Join-Path $test.FullName 'output')).FullName
Copy-Item .\examples\warlock_any_spec.yaml $players

Push-Location $ap
try {
    & "$ap\ArchipelagoGenerate.exe" --player_files_path $players --outputpath $output --seed 30319 --spoiler 3
    if ($LASTEXITCODE -ne 0) { throw 'Falló la generación de la seed' }
    $seed = (Get-ChildItem $output -Filter 'AP_*.zip' | Select-Object -First 1).FullName
    & "$ap\ArchipelagoServer.exe" $seed --host 127.0.0.1 --port 38230 --release_mode auto --collect_mode disabled
} finally {
    Pop-Location
}
```

Abre **JyroPielago MidnightS2** y conecta `WarlockTest` a `127.0.0.1:38230`. El servidor usa el ZIP sin extraer. La configuración de ejemplo tiene **68 checks** (44 base y 24 de spec), y la meta requiere las ocho mazmorras en tiempo a **+10** o superior. `--release_mode auto` libera los checks restantes al ganar; `--collect_mode disabled` evita recoger también objetos de otros mundos.

Para probar el envío automático, usa un log de prueba y el slot local. Comprueba en **Journey** que los checks del boss llegan antes de terminar la key y que **Goal** solo avanza con un completado en tiempo. Mantén los logs, seeds y guardados de prueba fuera de Git; `local/` está ignorado.
