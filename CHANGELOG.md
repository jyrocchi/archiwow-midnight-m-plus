# Changelog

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
