# Datamine MCP

Servidor MCP para que un LLM opere **Datamine Studio RM 1.3.36 (64-bit)** (`C:\Program Files\Datamine\StudioRM`): procesos, comandos 3D, tablas `.dm`, macros y drivers de formato.
Principio (el mismo del Mineplan MCP): decompilar para descubrir, no para reimplementar. Cada número sale de Datamine y se valida contra otro cálculo de Datamine.

## Dónde mirar (en este orden)

| Archivo | Qué es |
|---|---|
| `ESTADO.md` | Avance, próximas 3 tareas, fallas abiertas. **Leer primero.** |
| `FLUJO.md` | Tareas del flujo (sondajes → modelo → diseño subterráneo → integración) con proceso, tool y estado. |
| `datamine-mcp\server\recetas\funciones.json` | **Mapa de funciones** (trazabilidad). No leer entero: `tools\pendientes.py` o grep. |
| `KB_Datamine\HECHOS.md` | Hechos técnicos confirmados (con fuente). `KB_Datamine\00_INDICE.md` para notas largas. |
| `docs\VISION.md` | Arquitectura del MCP y cómo crece hacia datos reales. |

## Carpetas

| Ruta | Contenido |
|---|---|
| `_inventario\` | Generado por `scripts\f0..f3`: `binarios.csv`, `nativo_exports.csv` (232 k filas), `com_api.json`, `comandos.json` (323 procesos con firma), `ayuda_temas.csv`. **Grep, no leer enteros.** |
| `_decomp\` → `C:\Datos-Rars\datamine-mcp\decomp` | Salidas de Ghidra/ILSpy/REA. No distribuir. |
| `KB_Datamine\_ayuda_decompilada\` → `C:\Datos-Rars\datamine-mcp\ayuda` | 42 CHM decompilados (5 378 temas). `StudioRM\Process_Help_XML` (procesos), `Command_Help` (comandos 3D), `Macro_Command_Help`, `MSO`, `Decline_Optimizer`. |
| `_salidas\` → `C:\Datos-Rars\datamine-mcp\salidas` | `corridas\` (pruebas), `mapa\index.html` y `mapa\_artifact\index.html` (mapa del MCP), `loop\`, `eval\`. |
| `mapa\` | Mapa del MCP en el esquema neutro `mapa-mcp/1` (el del Mapa MinePlan MCP): `generar.py`, `correr_pruebas.py`, `adaptar_plantilla.py` (plantilla neutra + tema Datamine) y `plantilla.html` (generada, no editar). |
| `datamine-mcp\server\` | `servidor.py` (MCPServer, 18 tools `dm_*`, registrado en `.mcp.json`), `studio.py` (gestor: hilo COM, vigilante, narración) y `recetas\`. |
| `scripts\` | `f0_binarios`, `f1_com_api`, `f2_comandos`, `f3_ayuda` (inventario, idempotentes) · `loop_desarrollo.ps1`. |
| `tools\` | `generar_mapa.py` (fusiona inventario con el mapa; nunca baja estados), `generar_tablero.py`, `pendientes.py`, `marcar.py`. |

Proyecto Ghidra existente: `C:\Datos-Rars\datamine-ghidra\DataDataMine.gpr` (tiene `StudioRM.exe`). Ghidra 12.1.4 y JDK 21 en `C:\Datos-Rars\ghidra`. ILSpy en `C:\Datos-Rars\ghidra\tools\ILSpy`.

## Canales (cómo se llega a cada función)

| Canal | Vía | Necesita Studio RM abierto |
|---|---|---|
| `archivo` | COM `DmFile.DmTable` / `DmSchema` (lee y escribe `.dm`) | No |
| `proceso` | `ParseCommand("ESTIMA &IN=.. *X=.. @P=..")` (& archivos, * campos, @ parámetros) | Sí |
| `comando` | `ParseCommand("create-shells Param=..; ..")` — comandos 3D; muchos piden clics | Sí |
| `macro` | `.mac` por `XRUN`/`NOXRUN` | Sí |
| `com` | `Datamine.StudioRM.Application` (DmApplication, DmProject, DmCommands…) | Sí |
| `modulo` | MSO (`stopeopt.exe`), Decline Optimizer, Reshaper, UC | Sí / exe |
| `driver` | Data Source Drivers (Surpac, MineSight, Vulcan, CAD, STL, GDAL…) | Según driver |
| `nativo`, `net` | Exports de DLL / ensamblados .NET: solo para descubrir | — |
| ~~`puntero`~~ | **Descartado.** Nunca clics, teclado ni capturas de pantalla (computer-use) sobre Studio RM | — |

Estados del mapa: **registrado** (tool + prueba automática) · **validado** (probado a mano contra Datamine) · **definido** (vía y firma conocidas) · **planeado** (existe, vía por descubrir) · **descartado** (razón técnica comprobada).

## Reglas

- **Todo vía Datamine.** Un cálculo propio solo vale como comprobación dentro de una prueba.
- Solo lectura sobre proyectos y tablas por defecto; escribir en copias bajo `_salidas\`.
- **Sin puntero, nunca.** Prohibido computer-use (clics, teclado, capturas, abrir apps) para Studio RM: corta el trabajo del usuario y, si no está activo, el MCP se cae. Lo que pide diálogo o clic se resuelve como ingreso automático (parámetros, `XMLCommand`, script grabado, proceso equivalente) o queda **bloqueado** en el mapa con su razón. Plan: `docs\PLAN_MCP_VIVO.md`.
- No abrir Studio RM ni mandarle comandos sin que el usuario lo pida en el momento. `Dispatch` se engancha a la instancia abierta; una por sesión, visible y reutilizada.
- **Prueba en vivo = experiencia de usuario completa** (`docs\PRUEBAS_EN_VIVO.md`): Command y Output visibles, cada paso narrado en Output, construcción tramo a tramo, cámara que acerca, rota y encuadra (`tools\camara.py`), órbita y resumen final. Ejemplo: `tools\mostrar_caso.py` + `tools\vivo_ruta.py`.
- Comando o método COM nuevo: probarlo aislado primero (un mal `ParseCommand` puede dejar Studio RM esperando un clic).
- Ejecutables de Datamine que abran ventana: nunca desde bash; lanzar oculto.
- No compilar DLL ni usar `Add-Type` con C# (antivirus administrado). No cargar DLL de Datamine en procesos de Datamine.
- Código decompilado, ayudas y binarios: uso interno, no se suben a GitHub.
- Nada inventado: cada hecho con su fuente (archivo de ayuda, XML del proceso, RVA o prueba).

## Agentes y loop

| Agente (`.claude\agents\`) | Modelo | Tarea | Rol |
|---|---|---|---|
| `datamine-consulta` | Haiku, bajo | corta | Responde una duda puntual con grep en `_inventario` y la ayuda. Solo lectura |
| `datamine-verificador` | Haiku, bajo | corta | Corre pruebas, devuelve pasa/falla. No edita |
| `datamine-investigador` | Fable | larga | Cómo lo hace Datamine: ayuda, `_decomp`, REA/Ghidra/ILSpy. Solo lectura; devuelve ficha |
| `datamine-desglosador` | Sonnet | larga | Recorre un grupo `planeado` del mapa y lo desglosa/define con `tools\marcar.py` |
| `datamine-ejecutor` | Sonnet | media | Implementa una especificación cerrada con su prueba |

La sesión principal (Opus) planifica y delega; no lee binarios ni archivos grandes. Loop sin usuario: `scripts\loop_desarrollo.ps1` (`-Prompt docs\loop\ciclo_mapa.md`; rama `loop/<fecha>`, sin push, sin Studio RM; se corta creando `_salidas\loop\STOP`).

## Cómo trabajar

- Cada sesión: ≤ 3 tareas de `FLUJO.md` o un grupo del mapa. Hecho = prueba pasa (o ficha con fuente) + `funciones.json`, `FLUJO.md` y `ESTADO.md` al día.
- Cambiar filas del mapa solo con `tools\marcar.py` (nunca a mano, nunca bajar estados) y después `tools\generar_tablero.py` (atajo de `mapa\generar.py`).
- Pruebas: `datamine-mcp\tests\test_*.py` imprimen `OK texto` / `FALLA texto` y salen con 1 si algo falla; `live_*.py` abren Studio RM y solo corren con pedido del usuario. Se corren con `mapa\correr_pruebas.py` (deja la corrida en `_salidas\corridas\`, que el mapa muestra). Comprobaciones sin script (inventarios, revisiones a mano) van a `datamine-mcp\tests\registro_pruebas.json`; casos del usuario a `casos_usuario.json`.
- Subir de estado por prueba: cada línea `OK [canal:función,...] texto` nombra lo que comprueba contra Datamine; con la corrida en verde, `tools\subir_por_prueba.py <prueba>` pasa esas filas a **validado** (y a las ya validadas les suma la prueba). **Registrado** solo cuando además hay tool del MCP. Comprobar contra otro cálculo independiente (otra API de Datamine o `tests\_dm_formato.py`), nunca contra sí misma.
- Objetos que abren diálogos fuera de Studio RM (ScriptHelper, DSDIE3.Convert): probarlos solo en un proceso aparte con tope de tiempo y matar lo que quede (ver HECHOS).
- Siempre en verde: `test_catalogo.py` (coherencia del mapa, nada bajó respecto del último commit) y `test_inventario.py` (el inventario coincide con la instalación).
- `ESTADO.md` se sobrescribe (≤ 2 KB). Este archivo ≤ 8 KB.
- Bash: scripts de Python siempre a archivo (`python -` con heredoc se cuelga).
- Informes para el usuario: PDF A4 sobrio (ReportLab, Helvetica, azul marino). Respuestas en español y concisas.
