# Changelog

## 0.6.2

- **APWoW 0.3.2** añade un botón a la izquierda del minimapa de WoW. Haz clic izquierdo para abrir o cerrar el panel de Mythic+. El comando `/apwow` sigue disponible.

Si ya tienes el cliente v0.6.1, basta con actualizar el addon. Puedes seguir usando la misma seed.

## 0.6.1

- **Goal: Any Spec** recupera el progreso a partir de los checks `Keystone Timed` confirmados por Archipelago, aunque falte el historial local.
- El cliente y **APWoW 0.3.1** muestran el nuevo icono de JyroPielago. La ilustración del panel del addon se ajustó a la zona derecha.

Puedes actualizar ambos archivos y seguir usando la misma seed.

## 0.6.0

- **Character → Spells Unlock** activa hasta 105 permisos opcionales de **CC**, **Interrupts** y **Movement**, según las especializaciones elegidas. Son recompensas de relleno en los checks existentes.
- La pestaña **Spell Unlocks** muestra qué habilidades están bloqueadas, pendientes o desbloqueadas. **Combat Log Auto** avisa en rojo al invalidar una llave y en azul al activar un permiso o dejarlo pendiente para la siguiente.
- El cliente vuelve a identificar al personaje local y su especialización al iniciar cada llave. Si falla el registro automático, la importación manual de `/apwow` queda disponible como respaldo sin verificar hechizos.
- Las seeds nuevas ya no generan un archivo `.apmanual`. Con el `.apworld` instalado, basta con conectarse usando la dirección de la sala y el nombre del slot.

Para actualizar el cliente, reemplaza `wowmidnights2.apworld` y vuelve a abrirlo. Genera una seed nueva si quieres activar **Spells Unlock** en una partida que aún no tiene esos permisos. El addon opcional **APWoW 0.3.0** no requiere actualización.

## 0.5.3

- **Combat Log** empieza a leer al seleccionar la carpeta. El cliente guarda la ruta y el modo **Auto**, y los restaura al abrirse. **Auto: off** permite seguir viendo los eventos sin enviar checks nuevos.
- Las cabeceras repetidas de WoW ya no hacen que el lector pierda la key activa. Si abres el cliente en mitad de una run, puede recuperar el ID de mazmorra y el nivel para el diagnóstico. Si Auto no observó el inicio, importa el reporte de `/apwow` desde **Journey**.
- Verificado con logs reales de Den of Nalorakk +10 y Voidscar Arena +9: el cliente restauró Auto y un servidor de prueba confirmó los 10 checks.

Para actualizar, reemplaza `wowmidnights2.apworld` y vuelve a abrir el cliente. No hace falta regenerar la seed ni actualizar el addon de WoW.

## 0.5.2

- **Goal → Minimum Keystone Level** incluye **Prueba (+2)** (`goal_difficulty: prueba`) para seeds nuevas. Las keys +2 o superiores cuentan para los checks; la meta sigue requiriendo completarlas en tiempo. **Chill (+10)** sigue siendo el valor predeterminado.

## 0.5.1

- **APWoW 0.3.0** recupera el progreso de una key al reconectar, incluidos los bosses y las fuerzas que Blizzard todavía muestra en la instancia.
- Si la key terminó durante el corte y se puede vincular al intento guardado, el reporte permite reclamar todos los bosses y los checks de completado, incluido el de especialización cuando corresponda. **Keystone Timed** y **Goal** solo avanzan si se confirma que la key terminó en tiempo.
- Para importar un reporte recuperado, actualiza tanto `APWoW.zip` en WoW como `wowmidnights2.apworld` en Archipelago. En el cliente, usa **Journey → Import Run from Clipboard**.

## 0.5.0

- Options Creator nativo de Archipelago 0.6.8 con dos secciones: **Goal** reúne Progression Balance, Minimum Keystone Level y Victory Requirement; **Character** usa una sola lista de especializaciones, con autocompletado y una referencia de las 13 clases y 40 specs.
- Las seeds nuevas empiezan con dos permisos de mazmorra aleatorios y una spec elegida al azar de la lista. Puedes mezclar clases y roles; al elegir varias specs se añade automáticamente un check de completado por mazmorra y spec. Accessibility queda fijada en Full.
- **Combat Log → Browse…** abre el selector de carpetas de Windows. El cliente detecta el log más reciente y sigue leyendo cuando WoW rota el archivo.
- Verificado en una sala de archipelago.gg: conexión desde JyroPielago, envío de checks, victoria y liberación automática de los checks pendientes.

Descarga `wowmidnights2.apworld` para instalar el mundo y el cliente. `APWoW.zip` contiene el addon opcional para la importación manual.

## 0.4.0

- APWorld `WoWMidnightS2` con el cliente **JyroPielago MidnightS2** incluido. Se abre desde el Launcher de Archipelago 0.6.8 o desde el `.apmanual` del slot.
- Combat Log de WoW Retail en solo lectura. Registra jefes, keys completadas y keys en tiempo, valida los permisos al inicio y reintenta los checks pendientes al reconectar. La importación desde el portapapeles sigue disponible como respaldo.
- Las seeds nuevas tienen 44 checks base: 28 jefes, 8 completados y 8 en tiempo. El resultado en tiempo compara la duración del log con los límites de Blizzard verificados para Retail 12.1.7.
- **Journey** muestra el progreso sin botones de marcado manual. El cliente reporta la victoria al completar el objetivo y libera los checks restantes si el servidor lo permite.
- Icono de Jyrodoro en el cliente. El addon **JyroPielago APWoW MidnightS2** (`0.2.0`) tiene un panel más compacto, guarda su posición por personaje e incluye la ilustración al 30 % sobre el fondo de Blizzard.

Descarga `wowmidnights2.apworld` para instalar el mundo y el cliente en Archipelago. `APWoW.zip` es el addon opcional de WoW que permite exportar runs para importarlas manualmente.

## 0.3.0

- APWorld de Midnight Season 2 basado en Manual estable `manual_stable_20260319` para Archipelago 0.6.8.
- Ocho mazmorras, 68 checks base, permisos iniciales aleatorios y relleno dinámico.
- Trece clases, 40 especializaciones y opciones Single-Spec, Multi-Spec y Multi-Class con checks Short/Full.
- Meta manual Any Spec/All Specs, evaluador de completados independiente y tracker Markdown.
- El Launcher entrega los argumentos a Manual Client al abrir un `.apmanual`, y el cliente lee los datos del slot del archivo.
- Manual Client habilita los checks por permiso recibido y aplica la misma regla a `/send`. La meta se habilita al reunir los ocho permisos.
- La pestaña Manual muestra desplegables de mazmorras, objetivos y clases/especializaciones, con colores por estado y registro local de keys en tiempo.
- Configuración de ejemplo Warlock Full + Any Spec: checks independientes por especialización y mazmorra, con una sola key en tiempo por mazmorra para ganar.
- Las sesiones con varias specs empiezan con la primera del YAML. El resto se desbloquea mediante Specialization Permits repartidos en los checks existentes del Multiworld, sin checks adicionales de Training en seeds nuevas.
- Victory libera las recompensas pendientes del slot con la liberación habilitada en el servidor.
- El objeto de relleno ahora se llama `Headpat!`. Conserva el ID `1009`.
- Addon opcional APWoW y revisión de checks de Mythic+ mediante `/wow_import` y `/wow_confirm`.
- Build reproducible, ejemplos YAML y pruebas unitarias y de generación.
