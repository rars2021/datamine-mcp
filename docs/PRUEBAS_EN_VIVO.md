# Pruebas en vivo: experiencia del usuario

Pedido de André (18-10-2026). Cuando una prueba es **explícitamente en vivo**, el usuario mira el flujo de trabajo completo en
Studio RM, como si un minero lo estuviera haciendo. Ver el resultado al final no basta: se ve cómo se construye.

## Qué tiene que verse
1. **Studio RM visible** en su monitor y con el proyecto de la prueba activo. Las ventanas **Command** (procesos corriendo) y **Output** (narración) quedan abiertas.
2. **Narración en Output** (`[MCP] …`) antes de cada paso: qué se hace, con qué datos y con qué resultado (p. ej. "Seg 4/16 · acarreo · −15 % · 23.4 m · 8 km/h · 10.5 s").
3. **Construcción paso a paso:** tramo a tramo, string a string o sólido a sólido. Nunca cargar todo de golpe.
4. **Cámara que acompaña:** encuadre general en planta, acercamiento al elemento que se construye y ángulo oblicuo que deje ver la pendiente y el acarreo. Al final, órbita de 360° y vista de cierre.
5. **Pausas legibles** (0.5 a 1.5 s por paso) y un resumen final en Output con los números que da Datamine.
6. Lo calculado lo calcula Datamine (procesos y macros). La animación solo presenta datos que Datamine ya produjo.

## Cómo, sin puntero (probado el 18-10-2026)
| Necesidad | Vía |
|---|---|
| Engancharse a la sesión abierta | `Dispatch("Datamine.StudioRM.Application")` (fábrica ATL MULTIPLEUSE) |
| Narrar | `ControlBars.Output.WriteLine("[MCP] …")` |
| Ver la consola | `ControlBars.Command.Visible = True`; leerla con `tools\leer_consola.py` |
| Cargar en la vista 3D | `ActiveProject.Data.LoadFile(ruta)`; `Data.UnloadObjectByName(nombre)` para recargar |
| Dirección de cámara | `ParseCommand("view-by-three-points @point=x,y,z,1 ×3")` (`tools\camara.py`) |
| Acercamiento y centro | `ActiveProject.Design.ViewDef.SetViewExtents(xc, yc, zc, tam_h, tam_v, hither, yon)` + `redraw-display` |
| Encuadrar todo | `ParseCommand("zoom-all-extents")` |
| Diálogos que aparezcan | `tools\dialogos.py` (lista; cierra con `WM_CLOSE` o pulsa el botón por mensaje) |
| Evidencia | `tools\captura_ventana.py` (PrintWindow de la ventana de Studio RM, no de la pantalla) |
Ejemplo completo: `tools\mostrar_caso.py` (carga y colorea) + `tools\vivo_ruta.py` (construcción con cámara y órbita).

## Prohibido
Clics, teclado o capturas de pantalla (computer-use), traer ventanas al frente u ocultar las del usuario. Si algo no tiene vía programática, se dice y se investiga; no se resuelve con el puntero.
