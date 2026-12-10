# Diseño del addon de seguimiento Mythic+ para Midnight

**Base verificada (9 de diciembre de 2026):** Retail está en [Midnight 12.1.7](https://us.forums.blizzard.com/en/wow/t/midnight-1217-known-issues-and-information-updated-december-7/2435304), con [hotfixes del 8 de diciembre](https://worldofwarcraft.blizzard.com/en-us/news/24315749/hotfixes-december-8-2026). Blizzard documenta [12.2 Eclipse y Season 3 como PTR](https://us.forums.blizzard.com/en/wow/t/midnight-eclipse-ptr-development-notes/2437748). El primer prototipo apunta a las ocho mazmorras de Season 2; la rotación de Season 3 necesita su propio catálogo.

La primera versión está en [`addon/APWoW/`](../addon/APWoW/) y se distribuye como [`APWoW.zip`](../dist/APWoW.zip). Es un addon Lua de solo lectura: muestra el personaje, la spec, el nivel de la key, los bosses pendientes y las fuerzas enemigas. El jugador copia un resumen con `/apwow` → **Prepare copy** y lo revisa en **Journey → Import Run from Clipboard** antes de enviarlo.

En **JyroPielago APWoW MidnightS2**, arrastra el panel con el botón izquierdo para moverlo. El addon guarda la posición por personaje y la restaura al volver a entrar.

## Qué lee el addon

| Dato | API y eventos de Retail 12.1.7 | Qué se guarda |
| --- | --- | --- |
| Personaje y spec | `UnitFullName("player")`, `UnitClass("player")`, `C_SpecializationInfo.GetSpecialization()` y `C_SpecializationInfo.GetSpecializationInfo(index)`. Refrescar en `PLAYER_ENTERING_WORLD` y `PLAYER_SPECIALIZATION_CHANGED` para `player`. | Nombre y reino para mostrar; ID numérico de spec para identificarla. Fijar la spec al iniciar la key. Si cambia durante el intento, marcar el registro para revisión en vez de asignarle el resultado a la última spec. |
| Inicio de key | `CHALLENGE_MODE_START`, `C_ChallengeMode.GetActiveChallengeMapID()` y `C_ChallengeMode.GetActiveKeystoneInfo()`. Tras entrar o recargar, reconciliar con el contexto de instancia y la key activa. | ID de intento, mapa Mythic+, nivel y hora de inicio. No aceptar una mazmorra Mythic 0 por el solo hecho de estar en una instancia. |
| Bosses y fuerzas | En `SCENARIO_CRITERIA_UPDATE` y `SCENARIO_POI_UPDATE`, leer `C_ScenarioInfo.GetScenarioStepInfo().numCriteria` y `C_ScenarioInfo.GetCriteriaInfo(i)`. | Objetivos de boss completados y máximo progreso confirmado de fuerzas enemigas. Si se abandona la key, las observaciones válidas se mantienen como progreso parcial. |
| Resultado | Usar `C_ChallengeMode.GetChallengeCompletionInfo()`: `mapChallengeModeID`, `level`, `time` en milisegundos, `onTime` y `practiceRun`. Después de reconectar, exigir un escenario completado y vincularlo al registro guardado por el inicio, o por instancia, mapa y nivel si se borró el temporizador. | Completado en tiempo, fuera de tiempo o con tiempo sin verificar. Si no se verifica el completado, conserva solo el progreso parcial. |

Los IDs hacen que la interfaz funcione también en español: `specId` se mapea a un identificador del catálogo como `warlock_affliction`. Para las mazmorras, `mapChallengeModeID` se mapea a `dungeon_id`; **no se debe reutilizar `zone_id`** del catálogo de WoW, pues identifica otra cosa. Los criterios de tipo `165` pueden identificar encuentros mediante `assetID` (Dungeon Encounter ID), como usa WarpDeplete. Antes de habilitar sugerencias de bosses, hay que verificar esos IDs para las ocho mazmorras y para encuentros agrupados como Adderis and Aspix.

### Enemy Forces

Usar el criterio ponderado (`isWeightedProgress`) del escenario, no un recuento de bajas ni la suma de valores por NPC. WarpDeplete 5.4.5 separa este criterio de los bosses, normaliza el valor actual con `totalQuantity` y limita la barra al 100%. En esa versión, `quantityString` **puede llevar un `%` aunque represente un conteo absoluto**. Validar en Retail los campos y las unidades antes de elegir el lector; no interpretar el sufijo como prueba de que ya es un porcentaje.

Los umbrales de **25%, 50%, 75% y 100%** salen del máximo confirmado del intento, sin redondear hacia arriba para otorgarlos. Si el cliente devuelve datos ausentes o protegidos, conservar la última lectura válida, mostrar que falta una lectura actual y no inventar un check. Usar `issecretvalue` (e `issecrettable` para tablas) antes de operar con datos potencialmente protegidos. No usar valores secretos para cálculos, comparaciones, exportación ni `SavedVariables`. El log de combate (`COMBAT_LOG_EVENT_UNFILTERED`) no es la fuente del tracker.

## Qué se comparte con Archipelago

El formato `WOWMPLUS1` contiene temporada, mapa, spec, nivel, hora de inicio, fuerzas en centésimas de porcentaje, encuentros observados y resultado (`partial`, `completed` si el tiempo no se pudo verificar, `timed` u `overtime`). Desde APWoW 0.1.2 los campos se separan con `:` porque la interfaz de WoW interpreta `|t` como marcado y puede quitarlo de `|timed`. El cliente sigue aceptando los códigos antiguos con `|` si están completos.

El cliente normaliza los IDs con [`wow_ids.json`](../src/catalog/wow_ids.json), descarta checks ya enviados o ausentes de la seed y comprueba nivel y permisos actuales. Una key completada permite reclamar todos sus bosses, incluso si alguno murió durante el corte, y sus checks de completado. Solo una key confirmada en tiempo cuenta para Goal.

La importación no prueba que la key se inició durante la sesión ni que los permisos se tenían en ese momento. Al confirmar, el jugador comprueba esas condiciones. Si se recibe un permiso después de iniciar la key, esta no se vuelve válida retroactivamente.

El addon de WoW no puede abrir el WebSocket de Archipelago. `SavedVariablesPerCharacter` conserva la key activa y el último registro al recargar o salir. Si ese guardado falta pero la key sigue activa, el addon puede empezar un registro recuperado con el mapa, nivel, spec actual y el inicio estimado a partir del temporizador de Blizzard. Lee los bosses y fuerzas que todavía expone el escenario. Una key distinta empieza su propio reporte, sin heredar bosses de la anterior. Usa `/wow_import` para revisar el código recuperado en el cliente.

## Prueba de viabilidad

El servidor local de Archipelago 0.6.8 aceptó diez checks de Murder Row +10 con datos simulados: cuatro al confirmar un informe parcial y seis al confirmar el completado en tiempo. Reimportar ambos informes descartó los duplicados. El completado se añadió al registro local de Goal sin declarar Victory.

1. Prototipo de diagnóstico para capturar en una key real de Retail 12.1.7: ID de mapa y nivel, ID de spec, criterios de bosses y valores de fuerzas. Contrastar con el tracker de Blizzard o WarpDeplete, en localizaciones en/es.
2. Verificar un completado en tiempo, otro fuera de tiempo, abandono después de algún boss, `/reload` en mitad de la key y dos keys seguidas de la misma mazmorra. Probar que una lectura final de fuerzas que vuelve a cero no elimina los umbrales ya observados.
3. Confirmar los 28 encuentros, los umbrales sin redondeo, el filtro de permisos/spec y que reimportar un mismo intento no vuelve a enviar checks. Recién después decidir si vale la pena añadir importación al cliente.

**Referencias:** [API de Blizzard 12.1.7](https://github.com/Gethe/wow-ui-source/tree/b18f66778c663357622c38cc9b2c13e3b17bd6cb/Interface/AddOns/Blizzard_APIDocumentationGenerated); WarpDeplete 5.4.5 ([eventos](https://github.com/happenslol/WarpDeplete/blob/v5.4.5/Events.lua), [criterios](https://github.com/happenslol/WarpDeplete/blob/v5.4.5/State.lua)); [IDs de mapas y temporada](https://raider.io/api/v1/mythic-plus/static-data?expansion_id=11), [IDs de encuentros](https://github.com/DeadlyBossMods/DBM-Dungeons/tree/7924e5b795e9d72fdb17e0e348ac8c6d059598dc) e [IDs de specs](https://warcraft.wiki.gg/wiki/SpecID). Esas tablas se usan como referencias estáticas; el addon no hace peticiones a servicios externos. La detección aún debe probarse en una key real.
