# Archiwow Midnight m+

APWorld de [Archipelago](https://archipelago.gg/) para **World of Warcraft Retail: Midnight, Mythic+ Season 2**. Se juega en WoW y se envían los checks desde **Manual Client**. Recibir un `Dungeon Permit` desbloquea esa mazmorra según las reglas de la sesión.

- APWorld: [`dist/manual_wowmidnight_riceware.apworld`](dist/manual_wowmidnight_riceware.apworld)
- Game ID: `Manual_WoWMidnight_Riceware`
- YAML de prueba: [`examples/warlock_short.yaml`](examples/warlock_short.yaml)
- Registro de keys: [`tracker.md`](tracker.md)
- Addon de registro manual: [`dist/APWoW.zip`](dist/APWoW.zip) · [guía y diseño](docs/addon-midnight.md)

## Versiones y dependencias

- **Archipelago 0.6.8**, probado con el instalador oficial para Windows. [Tag `0.6.8`](https://github.com/ArchipelagoMW/Archipelago/tree/0.6.8), commit `54803be064fc7e80c4628777ed0b46a9390f255f`.
- **Manual `manual_stable_20260319`**, commit [`f14927694656a33923817cd1b2ef556cab3eedda`](https://github.com/ManualForArchipelago/Manual/tree/f14927694656a33923817cd1b2ef556cab3eedda). El core y el cliente de Manual se distribuyen dentro del APWorld.
- Para **reconstruir** el archivo: Python 3.14 (probado con 3.14.7), Git y las dependencias fijadas en `requirements-dev.txt`. Para **jugar** basta con Archipelago, el APWorld y acceso a las mazmorras de la rotación en WoW Retail.

## Sesión local en Windows

Desde la raíz del proyecto en PowerShell. Cambia `$ap` si Archipelago se instaló en otra carpeta. El directorio `local\Players` debe contener solo los YAML de la sesión que vas a generar.

```powershell
$ap = 'C:\ProgramData\Archipelago'
Copy-Item .\dist\manual_wowmidnight_riceware.apworld "$ap\custom_worlds\"

New-Item -ItemType Directory -Force .\local\Players, .\local\output | Out-Null
Copy-Item .\examples\warlock_short.yaml .\local\Players\
$players = (Resolve-Path .\local\Players).Path
$output = (Resolve-Path .\local\output).Path

Push-Location $ap
& "$ap\ArchipelagoGenerate.exe" --player_files_path $players --outputpath $output --seed 30319 --spoiler 3
Pop-Location
```

Para crear otros YAML, copia un [ejemplo](examples/) y ajusta `name` y las opciones individuales. También puedes reiniciar el Launcher tras instalar el APWorld, elegir **Generate Template Options** y editar el YAML del Game ID anterior. Para varios jugadores, usa nombres distintos y pon sus YAML en el mismo directorio, incluidos los de juegos oficiales.

Con la configuración de ejemplo, la seed `30319` produce `AP_25451137034267129249.zip`: 68 checks base y 3 de especialización. Empiezas con 2 permisos de mazmorra y Affliction Warlock. El pool contiene 6 permisos de mazmorra, 2 permisos de especialización y 63 `Headpat!`. La meta requiere 8 keys distintas +10 o superiores en tiempo.

1. En una segunda ventana de PowerShell, desde la raíz del proyecto, inicia el servidor con el ZIP **sin extraer**. Mantén la ventana abierta:

   ```powershell
   $ap = 'C:\ProgramData\Archipelago'
   $seed = (Resolve-Path .\local\output\AP_25451137034267129249.zip).Path
   Push-Location $ap
   & "$ap\ArchipelagoServer.exe" $seed --host 127.0.0.1 --port 38230 --release_mode auto --collect_mode disabled
   Pop-Location
   ```

   Para otra seed, sustituye el nombre del ZIP por el que imprimió el generador. Conserva el guardado del servidor para reanudar la sesión. `--release_mode auto` hace que Archipelago envíe a sus destinatarios todas las recompensas pendientes del slot que ganó; `--collect_mode disabled` evita que también se recojan sus objetos en mundos de otros jugadores. Si reanudas un guardado que tenía release desactivado, escribe `/option release_mode auto` en la consola del servidor. `127.0.0.1` solo acepta clientes del mismo equipo; para una LAN, inicia con `--host 0.0.0.0` y conecta los clientes a la IP privada del anfitrión.
2. Abre **Archipelago Launcher → Manual Client**. En **Server** escribe `127.0.0.1:38230`; en **Manual Game ID**, selecciona `Manual_WoWMidnight_Riceware`. Pulsa **Connect**. Cuando aparezca `Enter slot name:`, escribe `WarlockTest` en **Command** y pulsa Enter. También puedes abrir el `.apmanual` extraído del ZIP con el Launcher para precargar el Game ID.
3. En **Manual**, despliega las mazmorras a la izquierda para ver sus checks y specs. Una mazmorra o clase está en verde mientras tenga algún check disponible, en rojo si los pendientes requieren permisos, y en gris cuando se completan todos. Pulsa **Check** solo cuando hayas cumplido el objetivo en WoW. A la derecha puedes desplegar el objetivo y la lista de clases. En **Goal**, registra cada key válida con **Mark timed** en la fila de su spec; **Undo** corrige una entrada. Cuando se cumpla la meta y tengas los ocho permisos, pulsa **Victory** para que el servidor libere las recompensas pendientes a sus destinatarios.

También puedes conectar directamente con el `.apmanual` **generado para tu slot dentro del ZIP**. El `.apworld` de `dist/` es el instalador del mundo; abrirlo con el Launcher inicia la instalación, no Manual Client. Con el servidor ya abierto, ejecuta desde la raíz del proyecto:

```powershell
$ap = 'C:\ProgramData\Archipelago'
$zip = '.\local\output\AP_25451137034267129249.zip'
Expand-Archive -LiteralPath $zip -DestinationPath .\local\warlock-client -Force
$manual = (Resolve-Path -LiteralPath '.\local\warlock-client\AP_25451137034267129249_P1_WarlockTest.apmanual').Path
& "$ap\ArchipelagoLauncherDebug.exe" $manual -- --connect 127.0.0.1:38230
```

## Reglas y opciones

**Dificultad.** `goal_difficulty` fija el mínimo para todos los checks y para la victoria: `chill` (+10, predeterminado), `express` (+12), `normal` (+15), `hard` (+18) o `insano` (+20). No cuentan Mythic 0, Heroic ni Normal. Puedes empezar directamente en el nivel elegido o superior.

**Permisos.** `starting_dungeons` toma un valor de 1 a 8 (2 por defecto). La seed entrega ese número de permisos aleatorios de inicio y reparte los demás en el Multiworld. Solo cuentan las keys iniciadas durante esta sesión, después de recibir el permiso correspondiente y con una especialización habilitada. `Headpat!` es relleno sin efecto en WoW. Para conservar un único permiso por mazmorra, usa `starting_dungeons` en lugar de los inventarios iniciales avanzados de Archipelago; los permisos tampoco se pueden compartir mediante `item_links`.

El nombre `Headpat!` se usa en las seeds nuevas. Las ya generadas mantienen el nombre de relleno guardado en su paquete de datos.

**Especializaciones.** Los IDs válidos están en [`src/catalog/specializations.json`](src/catalog/specializations.json). `role` limita la selección cuando `multi_class` está activado; `main_class` la limita cuando está desactivado.

| `multi_spec` | `multi_class` | `selected_specializations` |
| --- | --- | --- |
| `false` | `false` | Una sola spec de `main_class`. |
| `true` | `false` | Al menos dos specs de `main_class`; pueden mezclar roles. |
| `false` | `true` | Una spec por clase, al menos dos clases, todas de `role`. |
| `true` | `true` | Al menos dos clases, varias specs por clase permitidas, todas de `role`. |

**Permisos de especialización.** Si seleccionas varias specs, empiezas con la primera de `selected_specializations`; cada otra spec seleccionada se desbloquea al recibir su `Specialization Permit` del Multiworld. Una clase queda disponible al recibir el permiso de cualquiera de sus specs seleccionadas. Los permisos se reparten en los checks con recompensa que ya existen, incluidos los de completar una mazmorra con una spec en Full. Las seeds nuevas no tienen checks de Training; las que ya se generaron conservan sus checks y recompensas originales.

**Checks base.** Son 28 encuentros, 32 umbrales de Enemy Forces y 8 `Keystone Completed`, sin duplicarlos por especialización. Un check solo cuenta una vez por sesión, incluso si cambias de semana. A 76% puedes registrar 25%, 50% y 75%. Los bosses y umbrales alcanzados cuentan aunque se abandone la key. Una finalización fuera de tiempo cuenta para los checks normales y de especialización.

**`spec_check_mode`.** Solo añade checks cuando `multi_spec` o `multi_class` están activos. `short` añade un check por spec por completar cualquier mazmorra permitida. `full` añade ocho por spec, uno por cada mazmorra; es una modalidad para sesiones largas.

Para jugar con checks por mazmorra y spec sin aumentar el requisito de victoria, usa [`examples/warlock_full_any_spec.yaml`](examples/warlock_full_any_spec.yaml): `spec_check_mode: full` con `victory_requirement: any_spec`. Con las tres specs de Warlock tendrás **92 checks** (68 base y 24 de spec). Tras desbloquear Destruction, puedes marcar su check de Murder Row incluso con una key fuera de tiempo; los de Affliction y Demonology se mantienen separados. Si la key fue en tiempo y la marcas en Goal, Murder Row ya cuenta para la victoria.

**`victory_requirement`.** Es independiente de Short/Full. `any_spec` requiere las ocho mazmorras en tiempo usando cualquier combinación de specs desbloqueadas; se puede ganar solo con la spec inicial. `all_specs` requiere desbloquear todas las specs seleccionadas y hacer las ocho en tiempo con cada una (24 keys con tres specs; 40 con cinco). Las keys fuera del tiempo o anteriores a la sesión no cuentan. No es necesario vaciar todos los checks; la lógica de Archipelago requiere los ocho permisos de mazmorra y el jugador confirma las keys en tiempo antes de pulsar la meta.

Al pulsar **Victory**, se liberan las recompensas sin reclamar de tu mundo con `release_mode: auto`. Si el anfitrión usa `goal` o `enabled`, el Manual Client solicita esa liberación tras enviar Victory. Si el servidor la desactiva, el anfitrión puede habilitarla o ejecutarla. Liberar recompensas no registra keys en tiempo para el Goal.

El panel **Goal** guarda los marcados manuales en este equipo, por dirección del servidor, seed y slot. No envía checks de recompensa al pulsar **Mark timed**. Para una partida nueva de la misma seed con un registro independiente, usa otra dirección o puerto.

**Checks manuales.** Manual Client comprueba los permisos de mazmorra y los de los checks específicos de spec; esta restricción también se aplica a `/send`. Si marcas checks directamente, verifica que la key era de esta sesión, al nivel requerido y que ya tenías la mazmorra y la spec desbloqueadas al empezar.

## Importar una key desde WoW

1. Instala el [APWorld actualizado](dist/manual_wowmidnight_riceware.apworld) y vuelve a abrir Manual Client para que aparezcan los comandos de importación. Extrae [`dist/APWoW.zip`](dist/APWoW.zip) en `World of Warcraft/_retail_/Interface/AddOns`. Al entrar a Retail **12.1.7**, ejecuta `/apwow` para abrir el panel. El addon registra la spec, los bosses y las fuerzas en las Mythic+ de Midnight Season 2.
2. Durante o después de la key, pulsa **Prepare copy** y copia el texto `WOWMPLUS1:…` con Ctrl+C.
3. En la pestaña **Manual**, pulsa **Import from clipboard** y revisa los checks pendientes. La vista previa todavía no envía nada.
4. Si la key pertenece a esta sesión y ya tenías los permisos al iniciarla, pulsa **Send checks**. Una key válida en tiempo también se añade al panel **Goal**; el botón **Victory** sigue siendo manual. También puedes usar `/wow_import <código>` y `/wow_confirm` desde **Command**.

Importar una key parcial solo propone bosses y umbrales observados; una key terminada fuera de tiempo puede añadir los checks de completado sin avanzar Goal. El addon no se conecta al servidor ni puede comprobar cuándo recibiste los permisos.

## Combat Log en vivo (POC)

1. Instala el APWorld de esta rama y abre **Manual Client → Combat Log**. Puedes dejar Archipelago desconectado.
2. Pulsa **Browse…** o escribe la ruta de WoW Retail (`World of Warcraft`, `_retail_` o `_retail_/Logs`). Pulsa **Start** antes de insertar la piedra. En WoW, habilita **Advanced Combat Logging** y activa `/combatlog` manualmente.
3. Juega una Mítica+ y compara el inicio, nivel, especialización, wipes, bosses derrotados y cierre con lo que muestra el juego. El diagnóstico muestra la hora del evento, la hora de lectura y su diferencia. Usa **Copy** para copiar las últimas 1.000 filas y **Stop** para terminar la sesión.

`Dungeon ID` es el ID de modo desafío (por ejemplo, Murder Row `587`); `Instance ID` identifica el mapa (`2813`). La spec solo se atribuye al GUID `Player-…` con afiliación **Mine**; puede quedar en blanco hasta que aparezcan tanto ese GUID como su `COMBATANT_INFO`. `Reset / empty end` identifica el cierre con ceros. `Completed (timing unknown)` confirma que acabó, pero el log no dice si fue a tiempo. El retraso incluye el tiempo que tardó WoW en escribir al disco: [Archon describe que Midnight puede escribir varios minutos después del combate](https://www.archon.gg/wow/articles/help/archon-app-help-and-faq).

El lector sondea `_retail_/Logs` en modo de solo lectura, parte del final de los archivos existentes y filtra eventos anteriores a **Start**, incluso si llegan después. Si se mueve un archivo fuera de la carpeta antes del siguiente sondeo, pueden perderse sus últimos bytes; tampoco se puede detectar de forma fiable un truncamiento que vuelva a superar el offset entre sondeos. Los diagnósticos se quedan en el cliente y no envían checks ni datos a Archon. El flujo **Import from clipboard** sigue disponible.

Se contrastó el formato con [WowCoach V22](https://wowcoach.gg/docs/combat-log), [wow-mplus-logs](https://github.com/cody-young/wow-mplus-logs) y archivos reales de Retail 12.1.5 y 12.1.7. La comparación simultánea con el juego queda para la prueba en vivo. Después, la integración con el motor de checks necesitará deduplicación, persistencia, recuperación y validación de permisos; para Enemy Forces habrá que contrastar los NPC IDs con la rotación y los valores de [Mythic Dungeon Tools](https://github.com/Nnoggie/MythicDungeonTools).

## Build y pruebas

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
# Opcional: habilita las pruebas reales del generador de Archipelago en Windows.
$env:ARCHIPELAGO_DIR = 'C:\ProgramData\Archipelago'
.\.venv\Scripts\python.exe .\scripts\build_apworld.py
```

El build valida los catálogos, regenera los datos de Manual, verifica la estructura, ejecuta Pytest y empaqueta `dist/manual_wowmidnight_riceware.apworld`. La integración usa un APWorld temporal en `custom_worlds` y no sobrescribe una versión distinta ya instalada. Si tienes allí un build anterior, muévelo temporalmente fuera de `custom_worlds` antes de ejecutar la integración. Sin `ARCHIPELAGO_DIR`, se ejecutan las pruebas que no requieren Archipelago. Para solo comprobar catálogos y estructura: `python scripts/validate_project.py`.

Los catálogos editables están en `src/catalog/`; el generador crea `items.json`, `locations.json` y `categories.json` en `src/data/`. Los índices explícitos de dungeon, boss y spec mantienen los IDs estables al reordenar el JSON o al elegir otras specs o dificultad. Conserva esos índices al modificar una temporada publicada. `src/hooks/` integra las opciones, el filtrado por slot, los permisos iniciales y las reglas. `src/logic/` contiene la lógica independiente; `tests/` cubre datos, opciones, victoria y generación. `examples/` incluye configuraciones listas para editar.

Referencias: [rotación oficial de Blizzard](https://worldofwarcraft.blizzard.com/en-us/news/24294369/), [listado de encuentros](https://conquestcapped.com/guides/wow/mythic-plus-dungeons-list/), [documentación de Manual](https://github.com/ManualForArchipelago/Manual/tree/manual_stable_20260319/docs) y [conexión del cliente](https://github.com/ManualForArchipelago/Manual/blob/manual_stable_20260319/docs/play/connect-client.md).
