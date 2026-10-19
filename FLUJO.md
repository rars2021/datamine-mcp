# Flujo de trabajo en Datamine — estado por tarea

Métrica de avance del MCP. Los procesos y comandos nombrados existen en Studio RM 1.3.36 (`_inventario\comandos.json` o `KB_Datamine\_ayuda_decompilada\StudioRM\Command_Help`); **que sirvan para la tarea está por confirmar** al tocar cada una.

Estados: **vivo** = probado en Studio RM con prueba automática · **consola** = prueba automática sin Studio RM · **manual** = probado a mano · **falta** = sin prueba · **fuera** = no lo hace Datamine.
Bloques A–E: geología y recursos (para cuando haya datos reales). F–G: el caso Uchucchacua / Scooplab.

## A · Proyecto y datos

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| A01 | Leer y escribir tablas `.dm` sin Studio RM | `DmFile.DmTable`, `DmSchema` | archivo | `dm_tabla_leer` `dm_tabla_escribir` `test_dmfile.py` `test_servidor.py` | consola |
| A02 | Abrir o crear un proyecto `.rmproj`, con Studio RM visible y sin puntero (gestor de instancia, plan V2) | `IDmApplication.CreateProject`, `IDmApplication.OpenProject`, `IDmApplication.Visible`, `IDmApplication.Left`, `IDmProject.AddFile` (IDL de la ayuda) | com | `dm_conectar` `dm_proyecto_crear` `dm_proyecto_abrir` `dm_proyecto_agregar` `live_servidor.py` | vivo |
| A05 | Superficie COM completa desde los IDL de la ayuda (plan V1) | `extraer_idl` → `_inventario\com_idl.json` | com | `extraer_idl` `test_com_idl.py` | consola |
| A03 | Importar CSV o texto a `.dm` | `INPFIL`, driver TEXT | proceso / driver | | falta |
| A04 | Listar campos, rangos y registros | `DDLIST`, `LIST`, `STATS` | proceso | | falta |

## B · Sondajes

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| B01 | Unir collar, survey y ensayes; desurvey | `HOLES3D`, `DESURV` | proceso | | falta |
| B02 | Compositos por longitud y por banco | `COMPDH`, `COMPBE`, `COMPSE` | proceso | | falta |
| B03 | Estadística, histogramas, desagrupamiento | `STATS`, `HISTOG`, `DECLUST`, `QUANTILE` | proceso | | falta |

## C · Interpretación y wireframes

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| C01 | Strings de interpretación de veta por sección | `new-string` (clics 3D), `write-all-strings` (diálogo) | comando | | falta |
| C02 | Wireframe de veta por enlace de strings | `link-strings` (clics 3D); afines `LINK3D`, `LINKPE`; conmutadores `link-*-switch` definidos | comando | | falta |
| C03 | Verificar y cubicar el wireframe | `wireframe-verify`, `wireframe-volume` (diálogo); `TRIVOL` | comando / proceso | | falta |

## D · Modelo de bloques y estimación

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| D01 | Prototipo del modelo | `PROTOM` | proceso | | falta |
| D02 | Rellenar wireframes con celdas | `TRIFIL`, `WIREFILL`; `model-from-multiple-wireframes` (diálogo) | proceso / comando | | falta |
| D03 | Variograma experimental y ajuste | `VGRAM`, `VARFIT` | proceso | | falta |
| D04 | Estimación (IDW, kriging) | `ESTIMA` | proceso | | falta |
| D05 | Validación cruzada y swath plots | `XVALID`, `SWATHPLT` | proceso | | falta |
| D06 | Categorización de recursos | `RESCAT` | proceso | | falta |

## E · Recursos y reservas

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| E01 | Ley-tonelaje del modelo | `GRTON`, `TONGRAD` | proceso | | falta |
| E02 | Evaluar wireframes contra el modelo | `TABRES`; `evaluate-wireframe` (diálogo), afín `TRIVAL` | proceso / comando | | falta |
| E03 | Dilución | `DILUTE`, `DILUTMOD` | proceso | | falta |

## F · Diseño subterráneo (caso Mina Socorro, Uchucchacua)

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| F01 | Eje de galería o rampa con pendiente dada | `create-ramp-string`, `adjust-to-gradient` (clics 3D); `set-design-parameter("<p>")` definido | comando | | falta |
| F02 | Sólido de la labor desde eje y sección | `extrude-strings`, `link-complete-drive`, `outline-drive-in-segments` (diálogo) | comando | | falta |
| F03 | Chimeneas y ore pass | vía por definir (string vertical + sólido) | comando | | falta |
| F04 | Tajeos con Mineable Shape Optimizer | MSO (`Bin\stopeopt.exe`) | modulo | | falta |
| F05 | Rampa óptima entre accesos | Decline Optimizer | modulo | | falta |
| F06 | Tonelaje y ley de las labores contra el modelo | `drive-evaluation-switch` definido; `evaluate-wireframe` (diálogo); `TABRES` | comando / proceso | | falta |
| F07 | Red y rutas de Scooplab como tablas `.dm` (ejes, curvas, nodos, segmentos, ruta; trazo de diseño) | `DmFile` | archivo | `scooplab_a_dm` `test_scooplab_red.py` | consola |
| F08 | Sólidos de las labores del caso (4×4, 3×3.7, 3×3) y volumen contra sección × longitud | `extrude-strings`, `link-complete-drive`, `create-ramp-string`; `wireframe-volume` (diálogo); `TRIVOL` | comando / proceso | | falta |
| F09 | Tiempo por tramo y ciclo de acarreo (regla de velocidad de Scooplab); ruta coloreada por velocidad en la vista 3D | `EXTRA`, `MGSORT`, `ACCMLT`, `STATS`, `JOIN`, `COPY` por macro `XRUN` | proceso / macro | `live_ciclo_scooplab.py` `mostrar_caso` | vivo |
| F10 | Ciclo de minado del tajo 6675-2 (opcional) | `DmFile`; secuenciador (licencia SCH, sin comprobar) | archivo / modulo | | falta |

## G · Integración y entrega

| Tarea | Qué | Vía Datamine | Canal | Tools | Estado |
|---|---|---|---|---|---|
| G01 | Exportar labores a Surpac (`.str`, `.dtm`) | driver SURPAC | driver | | falta |
| G02 | Exportar la red de labores a Scooplab (`red.json`) | `DmFile` + conversión (comprobación) | archivo | | falta |
| G03 | Exportar a MinePlan | driver MineSight | driver | | falta |
| G04 | Plots, vistas y capturas | `create-plot-view`, `PLOT*`, VR; vista 3D en vivo: `view-by-three-points`, `zoom-all-extents` | comando / proceso | `dm_vista_cargar` `dm_camara` `dm_captura` `live_servidor.py` | vivo |
| G05 | Procedimiento reproducible (macro o script grabado) | `XRUN`, `NOXRUN`, grabación de scripts | macro | | falta |
