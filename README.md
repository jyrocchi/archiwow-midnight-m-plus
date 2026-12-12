# Archiwow Midnight m+

APWorld de [Archipelago](https://archipelago.gg/) para **World of Warcraft Retail: Midnight, Mythic+ Season 2**. Se juega en WoW y los checks se envían desde **JyroPielago MidnightS2**. Recibir un `Dungeon Permit` desbloquea esa mazmorra según las reglas de la sesión.

- [Descargas de la versión v0.5.3](https://github.com/jyrocchi/archiwow-midnight-m-plus/releases/tag/v0.5.3)
- APWorld y cliente JyroPielago MidnightS2: [`dist/wowmidnights2.apworld`](dist/wowmidnights2.apworld)
- Game ID: `WoWMidnightS2`
- YAML de prueba: [`examples/warlock_any_spec.yaml`](examples/warlock_any_spec.yaml)
- Registro de keys: [`tracker.md`](tracker.md)
- Addon de registro manual v0.3.0: [`dist/APWoW.zip`](dist/APWoW.zip) · [guía y diseño](docs/addon-midnight.md)

## Versiones y dependencias

- **Archipelago 0.6.8**, probado con el instalador oficial para Windows. [Tag `0.6.8`](https://github.com/ArchipelagoMW/Archipelago/tree/0.6.8), commit `54803be064fc7e80c4628777ed0b46a9390f255f`.
- **Manual `manual_stable_20260319`**, commit [`f14927694656a33923817cd1b2ef556cab3eedda`](https://github.com/ManualForArchipelago/Manual/tree/f14927694656a33923817cd1b2ef556cab3eedda). El core y el cliente de Manual se distribuyen dentro del APWorld.
- Para **reconstruir** el archivo: Python 3.14 (probado con 3.14.7), Git y las dependencias fijadas en `requirements-dev.txt`. Para **jugar** basta con Archipelago, el APWorld y acceso a las mazmorras de la rotación en WoW Retail.

## Sesión local en Windows

Desde la raíz del proyecto en PowerShell. Cambia `$ap` si Archipelago se instaló en otra carpeta. El directorio `local\Players` debe contener solo los YAML de la sesión que vas a generar.

```powershell
$ap = 'C:\ProgramData\Archipelago'
Copy-Item .\dist\wowmidnights2.apworld "$ap\custom_worlds\"

New-Item -ItemType Directory -Force .\local\Players, .\local\output | Out-Null
Copy-Item .\examples\warlock_any_spec.yaml .\local\Players\
$players = (Resolve-Path .\local\Players).Path
$output = (Resolve-Path .\local\output).Path

Push-Location $ap
& "$ap\ArchipelagoGenerate.exe" --player_files_path $players --outputpath $output --seed 30319 --spoiler 3
Pop-Location
```

Para crear un YAML sin editarlo a mano, abre **Archipelago Launcher → Options Creator** y elige `WoWMidnightS2`. En **Goal**, configura **Progression Balance**, **Minimum Keystone Level** y **Victory Requirement**. En **Character**, pasa el cursor sobre **List your Class/Spec** para ver la lista completa, con una línea por clase. Pulsa **Edit** y escribe al menos tres letras de la clase o de la spec para ver sugerencias. Exporta el YAML a `Players`. También puedes copiar un [ejemplo](examples/). Para varios jugadores, usa nombres distintos y pon sus YAML en el mismo directorio.

Con la configuración de ejemplo, la seed `30319` tiene 44 checks base y 24 de especialización. Empiezas con 2 permisos de mazmorra y una de las tres specs de Warlock. El pool contiene 6 permisos de mazmorra, 2 permisos de especialización y 60 `Headpat!`. La meta requiere 8 keys distintas +10 o superiores en tiempo.

1. En una segunda ventana de PowerShell, desde la raíz del proyecto, inicia el servidor con el ZIP **sin extraer**. Mantén la ventana abierta:

   ```powershell
   $ap = 'C:\ProgramData\Archipelago'
   $seed = (Resolve-Path .\local\output\AP_25451137034267129249.zip).Path
   Push-Location $ap
   & "$ap\ArchipelagoServer.exe" $seed --host 127.0.0.1 --port 38230 --release_mode auto --collect_mode disabled
   Pop-Location
   ```

   Para otra seed, sustituye el nombre del ZIP por el que imprimió el generador. Conserva el guardado del servidor para reanudar la sesión. `--release_mode auto` hace que Archipelago envíe a sus destinatarios todas las recompensas pendientes del slot que ganó; `--collect_mode disabled` evita que también se recojan sus objetos en mundos de otros jugadores. Si reanudas un guardado que tenía release desactivado, escribe `/option release_mode auto` en la consola del servidor. `127.0.0.1` solo acepta clientes del mismo equipo; para una LAN, inicia con `--host 0.0.0.0` y conecta los clientes a la IP privada del anfitrión.
2. Abre **Archipelago Launcher → JyroPielago MidnightS2**. El cliente usa `WoWMidnightS2` automáticamente. En **Server** escribe `127.0.0.1:38230` y pulsa **Connect**. Cuando aparezca `Enter slot name:`, escribe `WarlockTest` en **Command** y pulsa Enter. También puedes abrir el `.apmanual` extraído del ZIP con el Launcher para precargar el slot.
3. En **Journey**, despliega las mazmorras para ver sus checks y specs. El verde indica checks disponibles, el rojo indica que faltan permisos y el gris indica que todos están completos. **Combat Log** e **Import Run from Clipboard** registran los checks y actualizan **Goal**. Al completar la meta con los ocho permisos, el cliente registra la victoria automáticamente.

También puedes conectar directamente con el `.apmanual` **generado para tu slot dentro del ZIP**. El `.apworld` de `dist/` instala el mundo. Con el servidor ya abierto, ejecuta desde la raíz del proyecto:

```powershell
$ap = 'C:\ProgramData\Archipelago'
$zip = '.\local\output\AP_25451137034267129249.zip'
Expand-Archive -LiteralPath $zip -DestinationPath .\local\warlock-client -Force
$manual = (Resolve-Path -LiteralPath '.\local\warlock-client\AP_25451137034267129249_P1_WarlockTest.apmanual').Path
& "$ap\ArchipelagoLauncherDebug.exe" $manual -- --connect 127.0.0.1:38230
```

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

El panel **Goal** muestra las keys terminadas a tiempo. El cliente guarda ese progreso en este equipo, por dirección del servidor, seed y slot. Para una partida nueva de la misma seed con un registro independiente, usa otra dirección o puerto.

El cliente comprueba los permisos de mazmorra y especialización al registrar checks; esta restricción también se aplica a `/send`.

## Importar una key desde WoW

1. Extrae [`dist/APWoW.zip`](dist/APWoW.zip) en `World of Warcraft/_retail_/Interface/AddOns`. Al entrar a Retail **12.1.7**, ejecuta `/apwow` para abrir el panel. El addon registra la spec, los bosses y las fuerzas en las Mythic+ de Midnight Season 2.
2. Durante o después de la key, pulsa **Prepare copy** y copia el texto `WOWMPLUS1:…` con Ctrl+C.
3. En **Journey**, pulsa **Import Run from Clipboard** y revisa los checks pendientes. La vista previa todavía no envía nada.
4. Si la key pertenece a esta sesión y ya tenías los permisos al iniciarla, pulsa **Send checks**. Una key válida en tiempo también se añade al panel **Goal**. También puedes usar `/wow_import <código>` y `/wow_confirm` desde **Command**.

En seeds nuevas, importar una key parcial solo propone bosses observados; una key terminada fuera de tiempo puede añadir los checks de completado sin avanzar Goal. El addon no se conecta al servidor ni puede comprobar cuándo recibiste los permisos.

Si te reconectas en mitad de una key, `/apwow` recupera los bosses y las fuerzas que WoW todavía muestra en la instancia. Si WoW confirma que la misma key terminó durante el corte, el reporte da todos sus bosses y `Keystone Completed`, aunque el tiempo no se pueda verificar. `Keystone Timed` y el progreso de Goal requieren un resultado confirmado en tiempo. Copia el reporte con **Prepare copy** e impórtalo en **Journey**.

## Combat Log en vivo

1. Abre **JyroPielago MidnightS2 → Combat Log**. Con **Browse…**, elige la carpeta de WoW, `_retail_` o `Logs`. También puedes escribir la ruta y pulsar Enter. El lector empieza al seleccionar la carpeta, sigue el `WoWCombatLog*.txt` más reciente y vuelve a iniciarse al abrir el cliente.
2. Habilita **Advanced Combat Logging** en WoW; si Raider.IO no registra automáticamente, activa `/combatlog` manualmente. Conecta tu slot y activa **Auto: on** para enviar checks. La preferencia queda guardada. El cliente debe estar abierto y conectado al slot antes de iniciar cada key.
3. Cambia a **Auto: off** para seguir leyendo el log sin enviar checks nuevos. La pestaña muestra los eventos, la hora de lectura, el retraso y por qué no se pudo enviar un check en modo Auto.

Si abres el lector con una key en curso, puede recuperar el ID y el nivel de los últimos 64 MiB del log actual. Ese historial solo aporta contexto al diagnóstico: para enviar checks de esa run, importa el reporte de `/apwow` desde **Journey**.

Para abrir el cliente con el lector ya activo y el envío automático habilitado, puedes pasar `--combat-log-auto-folder "C:\ruta\World of Warcraft\_retail_"` entre sus argumentos, después del `--` del Launcher.

`Dungeon ID` es el ID de modo desafío (por ejemplo, Murder Row `587`); `Instance ID` identifica el mapa (`2813`). La spec solo se atribuye al jugador local. Auto requiere haber observado los permisos de mazmorra y spec antes de empezar la key. Los checks pendientes de confirmación se reintentan en el mismo slot al reconectar. `Reset / empty end` identifica el cierre con ceros.

**Timed** y **Overtime** comparan la duración oficial del cierre con la tabla `MapChallengeMode` de Blizzard, [verificada para Retail 12.1.7](https://wago.tools/db2/MapChallengeMode/csv?build=12.1.7.71401). Si falta la cabecera o no se puede validar la run, usa **Journey → Import Run from Clipboard** con el código del addon. El lector trabaja en solo lectura y solo envía a Archipelago los IDs de los checks en modo Auto.

Se contrastó el formato con [WowCoach V22](https://wowcoach.gg/docs/combat-log), [wow-mplus-logs](https://github.com/cody-young/wow-mplus-logs) y logs reales de Retail 12.1.5 y 12.1.7. El retraso incluye lo que tarda WoW en escribir al disco; [Archon describe que Midnight puede tardar varios minutos después del combate](https://www.archon.gg/wow/articles/help/archon-app-help-and-faq).

## Build y pruebas

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
# Opcional: habilita las pruebas reales del generador de Archipelago en Windows.
$env:ARCHIPELAGO_DIR = 'C:\ProgramData\Archipelago'
.\.venv\Scripts\python.exe .\scripts\build_apworld.py
```

El build valida los catálogos, regenera los datos de Manual, verifica la estructura, ejecuta Pytest y empaqueta `dist/wowmidnights2.apworld`. La integración usa un APWorld temporal en `custom_worlds` y no sobrescribe una versión distinta ya instalada. Si tienes allí un build anterior con el mismo nombre, muévelo temporalmente fuera de `custom_worlds` antes de ejecutar la integración. Sin `ARCHIPELAGO_DIR`, se ejecutan las pruebas que no requieren Archipelago. Para solo comprobar catálogos y estructura: `python scripts/validate_project.py`.

Los catálogos editables están en `src/catalog/`; el generador crea `items.json`, `locations.json` y `categories.json` en `src/data/`. Los índices explícitos de dungeon, boss y spec mantienen los IDs estables al reordenar el JSON o al elegir otras specs o dificultad. Conserva esos índices al modificar una temporada publicada. `src/hooks/` integra las opciones, el filtrado por slot, los permisos iniciales y las reglas. `src/logic/` contiene la lógica independiente; `tests/` cubre datos, opciones, victoria y generación. `examples/` incluye configuraciones listas para editar.

Referencias: [rotación oficial de Blizzard](https://worldofwarcraft.blizzard.com/en-us/news/24294369/), [listado de encuentros](https://conquestcapped.com/guides/wow/mythic-plus-dungeons-list/), [documentación de Manual](https://github.com/ManualForArchipelago/Manual/tree/manual_stable_20260319/docs) y [conexión del cliente](https://github.com/ManualForArchipelago/Manual/blob/manual_stable_20260319/docs/play/connect-client.md).
