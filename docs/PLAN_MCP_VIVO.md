# Plan: MCP de Studio RM en vivo y sin puntero — 18-10-2026

**Regla nueva (dura):** el MCP nunca usa control de la computadora (puntero, teclado, capturas). Todo pasa por COM, procesos, macros y DmFile. Studio RM se ve en vivo (otro monitor si se quiere), pero nadie le hace clic. Lo que hoy pide un diálogo o un clic se mapea como ingreso automático o queda **bloqueado** en el mapa con su razón. Canal `puntero`: descartado.

## Lo que ya se sabe (18-10)
- `GetActiveObject("Datamine.StudioRM.Application")` falla con Studio RM abierto (no está en la ROT). `Dispatch` levanta otra instancia, que se cierra al soltarla.
- `StudioRM.exe` es MFC 9 (`mfc90u.dll`, por ordinal): el COM lo publica la fábrica de MFC (instancia por cliente). A confirmar con Ghidra.
- `CreateProject` en una instancia recién lanzada dio `RPC_E_SERVERFAULT`: faltó esperar a que esté lista (o pide otros parámetros).
- La ayuda trae el IDL completo (`index\StudioCore_8idl_source.html`, 139 interfaces): `ParseCommand`, `ExecuteCommand`, `XMLCommand(xml, params)`, `CreateProject`, `OpenProject`, `NewProject(ShowWizard)`, `Visible`, `PumpMessages`, `LockCommandLicense`; `IDmProject.AddFile`, `RunMacroFile`, `CloseNoSave`; `ControlBars.Command.Suppress`.

## Fases (cada una cierra con prueba en verde, mapa, FLUJO y ESTADO)

**V0 · Reglas (30 min).** CLAUDE.md y HECHOS: prohibido computer-use; canal `puntero` descartado; las pruebas `live_*` usan solo el gestor de V2.

**V1 · Decompilar la superficie de control (3-4 h, sin Studio RM).**
1. IDL de la ayuda → `_inventario\com_idl.json` (interfaz, método, firma, doc) y filas `com:` en el mapa con `marcar.py` (reemplaza la typelib SYS_WIN32 ilegible).
2. Ghidra sobre `StudioRM.exe` y DLL de núcleo: registro COM (`COleObjectFactory`, REGCLS, `RegisterActiveObject`), banderas de línea de comandos (`-Embedding`, `/Automation`), cómo `ParseCommand`, `ExecuteCommand` y `XMLCommand` despachan, qué usan los diálogos para leer valores y si hay modo silencioso (`Command.Suppress`, `Options`).
3. Formato de los scripts grabados (ayuda `recording_and_playback_of_scripts` y los `.htm` de tutoriales): ahí están las respuestas de los diálogos por script.
Prueba: `test_com_idl.py` (IDL = mapa, nada bajó).

**V2 · Gestor de instancia (3 h).** El servidor MCP es el dueño de la instancia: la lanza una vez por sesión, la mantiene viva mientras corre (no se cierra al terminar una prueba), `Visible = True`, ventana movida al monitor elegido con Win32 (`SetWindowPos`, sin entrada de usuario), espera de "lista" (sondeo con tope), vigilante que lista las ventanas modales del proceso y las reporta (título y clase) en vez de quedarse colgado, y `PumpMessages` entre llamadas. Si el usuario ya tiene su Studio RM, el MCP usa la suya propia y lo dice (adjuntarse a una instancia ajena depende de V1.2).
Prueba: `live_instancia.py` (lanzar, lista, visible, monitor, cerrar solo la propia).

**V3 · Servidor MCP mínimo (4 h).** `datamine-mcp\server\` (FastMCP, Python): `estado`, `abrir_proyecto`, `crear_proyecto`, `agregar_archivo`, `guardar/cerrar`, `leer_tabla`/`escribir_tabla` (DmFile), `correr_proceso` (ParseCommand con `&`, `*`, `@`), `correr_macro` (XRUN / RunMacroFile), `comando` (solo los clasificados sin diálogo), `cargar_en_vista` (para ver en vivo lo calculado). Cada tool con prueba; las funciones pasan a **registrado**.
Prueba: `live_proyecto.py` (crear, abrir, agregar, correr COPY y STATS, releer con DmFile).

**V4 · Comandos con diálogo → ingreso automático (4-6 h, por grupos).** Por cada comando: parámetros en línea, `XMLCommand`, script grabado o proceso equivalente; si no hay vía, **bloqueado** con la evidencia. Empezar por los del caso: `extrude-strings`, `link-*`, `create-ramp-string`, `wireframe-volume` (o `TRIVOL`), carga y coloreo de objetos en la vista 3D.

**V5 · Retomar el caso Scooplab con el MCP.** F3 (`live_ciclo_scooplab.py` sobre el gestor de V2: ciclo = dorado ± 0.01 min), F2 (sólidos por la vía de V4, volumen contra sección × longitud), F4 (strings coloreados por velocidad en la vista, captura por la API de la vista, no por pantalla), informe y mapa.

## Avance (18-10-2026)
- V0, V1: hechas (`KB_Datamine\V1_SUPERFICIE_COM.md`, ficha Ghidra `_decomp\com_registro\FICHA.md`).
- V2: `datamine-mcp\server\studio.py`. Sin puente: `Dispatch` se engancha a la instancia abierta. Un hilo COM y una llamada a la vez; el vigilante cierra "Error de script", confirma avisos de un botón y reporta el resto.
- V3: `datamine-mcp\server\servidor.py`, 18 tools `dm_*`, registrado en `.mcp.json`. `test_servidor.py` 11/11 (stdio, sin Studio RM) y `live_servidor.py` 11/11 en vivo con experiencia completa.
- V5-F3: hecha (también por las tools). Pendiente: V4 (comandos con diálogo, F2 sólidos).

## Orden y tiempo
V0 → V1 → V2 → V3 → V5-F3 → V4 → V5-F2/F4. Unas 20-25 h. Hasta V2, ninguna prueba abre Studio RM; desde V2, solo por el gestor y con tu permiso por sesión.
