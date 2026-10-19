# V1 · Superficie de control de Studio RM (sin puntero) — 18-10-2026

Plan: `docs\PLAN_MCP_VIVO.md`. Prueba: `datamine-mcp\tests\test_com_idl.py`.

## V1.1 · IDL de la ayuda → mapa
- `tools\extraer_idl.py` reconstruye los 7 IDL de la ayuda (`_ayuda_decompilada\index\*_8idl_source.html`) en `_inventario\idl\*.idl` y los resume en `_inventario\com_idl.json`: 105 interfaces (1 970 miembros), 22 de eventos, 80 coclases y 62 enums.
- `tools\generar_mapa.py` crea una fila `com:<Interfaz>.<Miembro>[put]` por miembro (`archivo:` para DmFile), en estado **definido**. Las 65 coclases de `StudioRM.exe` pasan de planeado a definido. El mapa crece de 1 772 a 3 639 filas.
- Se contrastó con dos fuentes independientes: las páginas Doxygen de las 112 interfaces coinciden; Studio.idl declara las mismas 65 coclases que la typelib de `StudioRM.exe`. La typelib registrada de DmFile (la copia de MinePlan, `C:\MineSight\DmFile.dll`) está contenida en DmFile.idl. Los 6 miembros que solo trae el IDL (`GetSignature`, `SetColumnName`…) existen en la DmFile de Datamine.
- API de control para V2-V3: `IDmApplication` tiene `Visible`, `Left/Top/Right/Bottom` (mover la ventana a otro monitor sin puntero), `WindowHandle`, `Version`, `ParseCommand`, `ExecuteCommand`, `XMLCommand`, `PumpMessages`, `CreateProject`, `NewProject(ShowWizard)`, `OpenProject`, `OpenFile`, `ControlBars`, `Commands`, `Options` y `LockCommandLicense`. `IDmProject` (hereda de `IDmDocument`) tiene `AddFile`, `RunMacroFile`, `SetNameForMacro`, `DBObjExists`, `GetDBObjFilePath`, `SyncProjectWithFolder`, `CloseNoSave`, `Folder`, `ScriptFile`, `Data` y `Design`. Hay eventos `IDmApplicationEvents`, `IDmProjectEvents`, `IDmDataEvents`…, que permiten avisos sin sondeo.

## V1.3 · Cómo pasan los scripts de Datamine las respuestas (ingreso automático)
Fuentes: `StudioRM_ScriptingTutorial\Studio_Scripting\Holes3D_script.htm` (script grabado) y 12 scripts de `Html\scripting\` con 303 llamadas a `ParseCommand` (`sp_dumpdesignV3.htm`, `sp_quickpitV3.htm`…).
| Forma | Ejemplo | Para qué |
|---|---|---|
| Proceso | `sortx &IN=dhcollar &OUT=tempcollar *KEY1=BHID @ORDER=1` | archivos `&`, campos `*`, parámetros `@`: así graba Studio RM lo que se llena en el diálogo |
| Respuestas entre comillas | `condition-string '100.0' '0.0' '55.0'`, `erase-string 'yes'`, `road-string-colour '5.0'` | preguntas o diálogos del comando, en orden |
| Clic en la vista | `smooth-string @point=-4.869,-40.065,0.0,1`, `select-string @point=…` | un clic 3D pasa como coordenadas |
| Atributo | `new-string @attribute='COLOUR',17.0` | atributo del objeto nuevo |
| Clave=Valor; | `create-shells SampleFile=_vb_holes; Isolevel=0.5; …` | comandos con hoja de parámetros |
| Sin argumentos | `select-string`, `cancel-command` | conmutadores y comandos simples |
Consecuencia para V4: cada comando con diálogo se prueba con estas formas (las respuestas que grabe una sesión de grabación hecha por el usuario son la referencia). Lo que no acepte ninguna queda **bloqueado** con evidencia.

## Adjuntarse a la sesión del usuario
- `ScriptHelper.getApplication()` (`Html\scripting\SCT\ScriptHelper.sct`, línea 714) usa `window.external` cuando el script corre dentro de Studio RM. Fuera de él crea `new ActiveXObject("Datamine.StudioRM.Application")`: una instancia nueva. No hay ROT.
- `InterfaceBroker.exe` (`Common Files\Datamine\Components`) es un servidor local con `IDmInterfaceBroker.Add(IUnknown, out cookie)`, `Get(cookie)` y `Remove(cookie)`: sirve para compartir un puntero de interfaz entre procesos.
- Diseño propuesto para V2, por probar en vivo: una página puente corre dentro de Studio RM (por `IDmProject.ScriptFile` del proyecto o abierta una vez), registra `window.external` en el broker y deja el cookie en un archivo. El MCP lo toma con `Get(cookie)` y opera la misma sesión que ve el usuario. Si no funciona, el MCP lanza y mantiene su propia instancia visible.

## V1.2 · Ghidra (registro y despacho COM)
Ficha en `_decomp\com_registro\FICHA.md`: fábricas ATL MULTIPLEUSE (Dispatch se engancha a la instancia abierta, sin puente); `ParseCommand` = modo script síncrono, `ExecuteCommand` = como teclear; `XMLCommand` arma procesos desde el XML de `Html\commands`; no hay modo silencioso global; `CreateProject` acepta `overwrite=yes` y falla con RPC_E_SERVERFAULT si la app no terminó de arrancar. Confirmado en vivo el 18-10-2026 (F3 y vista 3D). El puente con InterfaceBroker ya no hace falta.
