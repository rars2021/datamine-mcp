# Hechos confirmados sobre Datamine Studio RM 1.3.36

Un hecho por línea, con su fuente. Sin fuente no entra.

## Instalación
- Studio RM 1.3.36 (64-bit) en `C:\Program Files\Datamine\StudioRM`; además Data Source Drivers 3.26.45 (x86 y x64), Table Editor 3.25.16, Data Converter 3.24.57, License Services 5.1.23. — registro Uninstall, 18-10-2026.
- `Bin\StudioRM.exe` declara FileVersion y ProductVersion **1.3.56.0**, aunque el instalador registra 1.3.36: el exe vino en un parche posterior. — `test_inventario.py`, 18-10-2026.
- `Bin\StudioRM.exe` (45 MB) es nativo x64; 120 nativos x64 y 31 ensamblados .NET en `Bin\`. — `scripts\f0_binarios.py`.
- Hay módulos de diseño subterráneo instalados: Mineable Shape Optimizer v3 (`Bin\stopeopt.exe`, `Bin\MSO3\`), Decline Optimizer (`Bin\DeclineOptimizer.dll`) y la ayuda `Help\Studio3_UG_Design_Tutorial.chm`. Licencia de cada uno: sin comprobar.
- `DmFile.dll` (typelib "Datamine File 1.0") está registrada desde `C:\MineSight\DmFile.dll`: MinePlan instala su propia copia. — `HKCR\TypeLib\{DD4DE81F-…}`.

## Automatización
- La ayuda de algunos comandos 3D los corre con `oDmApp.ParseCommand("<comando> <parámetros>")`. — ayuda `StudioRM\…\CreateIsoshells_Scripting.htm`, `make-dtm-from-objects.htm`.
- La ayuda de otros usa `oDmsApplication.ExecuteCommand("<comando>")`; no está claro cuándo va cada método ni si los dos sirven para procesos. — `Command_Help\drive-evaluation-switch.htm` (revisión del 18-10-2026).
- Sintaxis de procesos: `&` archivos, `*` campos, `@` parámetros.
- `IDmApplication` declara `ExecuteCommand(BSTR Command)` y `ParseCommand(BSTR CommandString)` sin descripción, más `CreateProject(sName, sFolder, sParameters)`, `OpenProject`, `ActiveProject` y `Visible`; `IDmProject` trae `AddFile`, `RunMacroFile(bsFilePath, bsFunctionName)` y `DBObjExists`. El IDL completo está en la ayuda: `_ayuda_decompilada\index\StudioCore_8idl_source.html` (vía para leer los 65 tipos sin la typelib). — `index\interfaceStudioCoreLib_1_1IDmApplication.html`, `…IDmProject.html`.
- Una macro se corre desde un script con `oDmApp.ParseCommand("xrun Macro18.mac 1")` (archivo y nombre del `!START`). En la macro, un proceso va como `!EXTRA &IN(a),&OUT(b),@PRINT=1` seguido de sus expresiones y `go`; campos con `*KEY1(CAMPO)`. — `StudioRM_Macros_Tutorial\Exercises\running_macros_from_scripts.htm`, `_Macro16.mac`, `_Run_Macro18.htm` (S3MacrosTut).
- EXTRA: campos de hasta 8 caracteres, `;n` / `;aN` para crear, `if … elseif … else … end`, `min()`/`max()`; ACCMLT suma todos los campos numéricos (hasta 25) por claves y descarta los de texto que no son clave; STATS acepta claves y da `TOTAL`. — `Process_Help_XML\extra.htm`, `accmlt.htm`, `stats.htm`. — `Html\commands\*.xml` (323 procesos con archivos, campos, parámetros, rangos y defaults).
- Studio RM graba y reproduce scripts de lo hecho en la interfaz. — `StudioRM_ScriptingTutorial\recording_and_playback_of_scripts.htm`.
- ProgID `Datamine.StudioRM.Application` y 30 clases `Datamine.StudioRM.*` (Project, Commands, Selection, System…) registradas. — `HKCR`.
- La typelib de `StudioRM.exe` (recurso TYPELIB 1, 65 tipos) es **SYS_WIN32**: desde Python x64 se leen los nombres de tipo pero `GetTypeInfo` falla con `TYPE_E_CANTLOADLIBRARY`; los métodos de `DmApplication` etc. quedan por leer. — `scripts\f1_com_api.py`, copia en `_decomp\StudioRM_typelib.tlb`.

- Con Studio RM abierto por el usuario, `GetActiveObject("Datamine.StudioRM.Application")` falla (no está en la ROT); `Dispatch` lanza otra instancia, que se cierra al soltar la referencia del cliente. `CreateProject(nombre, carpeta, "")` justo después de lanzarla dio `RPC_E_SERVERFAULT`. — prueba `live_ciclo_scooplab.py`, 18-10-2026.
- `StudioRM.exe` importa `mfc90u.dll` (1 587 funciones, por ordinal) y no importa `RegisterActiveObject` ni `CoRegisterClassObject` directamente: el COM lo publica MFC. — `pefile`, 18-10-2026.

- La ayuda trae el código de 7 IDL (StudioCore, Studio, EwCore, EwCommonData, DmFile, DmLegendService, ISTS): 105 interfaces, 1 970 miembros, 22 interfaces de eventos, 80 coclases. Coinciden con las páginas Doxygen y con la typelib de `StudioRM.exe` (65 coclases). — `tools\extraer_idl.py`, `test_com_idl.py`, 18-10-2026.
- `IDmApplication` expone `Left`, `Top`, `Right`, `Bottom` y `WindowHandle`: la ventana se puede ubicar por COM, sin puntero. — `StudioCore.idl`.
- Los scripts de Datamine pasan las respuestas de un comando como argumentos: entre comillas en orden (`condition-string '100.0' '0.0' '55.0'`), clics como `@point=x,y,z,n`, atributos como `@attribute='COLOUR',17.0` y hojas de parámetros como `Clave=Valor;`. — `Html\scripting\commands\sp_quickpitV3.htm`, `sp_dumpdesignV3.htm`, `Holes3D_script.htm`.
- `ScriptHelper.getApplication()` usa `window.external` dentro de Studio RM y, fuera, crea `new ActiveXObject("Datamine.StudioRM.Application")` (otra instancia). — `Html\scripting\SCT\ScriptHelper.sct`, línea 714.
- `InterfaceBroker.exe` publica `IDmInterfaceBroker.Add(IUnknown, out cookie)`, `Get(cookie)` y `Remove(cookie)`, para compartir interfaces entre procesos. — `_inventario\com_api.json`.
- La typelib registrada de DmFile es la de MinePlan (`C:\MineSight\DmFile.dll`), más vieja: le faltan 6 métodos de `IDmTable` (`GetSignature`, `GetLooseSignature`, `GetTightSignature`, `SetColumnName`, `SetColumnDefaultDouble`, `SetColumnDefaultFloat`) que sí tiene la de Datamine. — `test_com_idl.py`.

- `StudioRM.exe` registra sus fábricas COM con ATL `REGCLS_MULTIPLEUSE` siempre (con o sin `-Embedding`); `Application` es singleton por proceso. No llama `RegisterActiveObject`: GetActiveObject nunca sirve, pero `Dispatch` se engancha a la instancia abierta (comprobado: creó un proyecto en la sesión visible del usuario). Lanzado por COM sin instancia abierta, arranca oculto (`-Embedding`) y se cierra al soltarlo salvo `Visible=True`. — `_decomp\com_registro\FICHA.md` (FUN_1401e70f0), prueba del 18-10-2026.
- `ParseCommand` activa el modo script (sin diálogo si los parámetros están completos) y es síncrono; `ExecuteCommand` equivale a teclear el comando (los interactivos se encolan y abren diálogos). `XMLCommand` arma un proceso desde un XML con el formato de `Html\commands\<proceso>.xml`; su segundo argumento no se usa. `CreateProject` solo reconoce `overwrite=yes` en `sParameters`; `RPC_E_SERVERFAULT` es una excepción por llamarlo antes de terminar el arranque. — `_decomp\com_registro\FICHA.md`.
- `xrun` toma el nombre de la macro relativo a la carpeta del proyecto: con ruta absoluta cada `\` corta el comando (ERR 62). Las macros leen 80 caracteres por línea y lo demás se pierde sin aviso; un proceso largo sigue en la línea siguiente tras una coma. — `live_ciclo_scooplab.py`, consola de Studio RM, 18-10-2026.
- STATS ignora sin aviso las claves alfanuméricas (agrupa solo por las numéricas). ACCMLT suma también las claves numéricas que no son clave. — `live_ciclo_scooplab.py`.
- Por COM: `ControlBars.Output.WriteLine` escribe en la ventana Output; `ControlBars.Command.WindowHandle` permite leer la consola (RichEdit, WM_GETTEXT); `ActiveProject.Data.LoadFile(ruta)` carga un `.dm` en la vista 3D; `ParseCommand("zoom-all-extents")` encuadra; `PrintWindow` sobre `WindowHandle` copia la ventana sin capturar la pantalla. `Design.SaveViewAsVectorFormat` no escribe nada desde la vista 3D. — `tools\mostrar_caso.py`, `leer_consola.py`, `captura_ventana.py`, 18-10-2026.
- La página de inicio (`Html\default.htm`, línea 182) pide noticias a `datamine.co.uk` por XMLHTTP sin condición; el navegador embebido lo bloquea ("Acceso denegado") y abre un diálogo HTML (`Internet Explorer_TridentDlgFrame`) que bloquea a los clientes COM. Se cierra con `WM_CLOSE` (`tools\dialogos.py cerrar`). — 18-10-2026.

- Cámara de la pestaña 3D sin puntero: `ParseCommand("view-by-three-points @point=x,y,z,1 @point=… @point=…")` fija la vista normal al plano de los tres puntos (sin clics ni diálogo), y `ActiveProject.Design.ViewDef.SetViewExtents(xc,yc,zc,h,v,hither,yon)` + `redraw-display` fija centro y acercamiento. `Design.ViewDef.SetViewDirection` y `VR.ViewDef` no giran la vista 3D; `ViewSizeH/V` y `Scale` dan E_NOTIMPL al escribir. — `tools\camara.py`, capturas `_salidas\ciclos\capturas\cam_prueba.png`, 18-10-2026.
- `Data.UnloadObjectByName` + `Data.LoadFile` recargan un objeto en la vista: sirve para construir una ruta segmento a segmento (`tools\vivo_ruta.py`). — 18-10-2026.

## Tablas .dm (DmFile)
- `DmFile.DmTable`, `DmSchema` y `DmTableADO` tienen servidor COM de 64 bits (`Common Files\Datamine\Components\DmFile.dll` 1.19.3882, la misma versión que la de `StudioRM\Bin`): se usan desde Python x64 sin abrir Studio RM. Campos y filas empiezan en 1. — `test_dmfile.py`.
- Formato `.dm` de precisión extendida: páginas de 512 palabras de 8 bytes; cabecera con descripción (palabras 4-19), número de entradas de campo (25), última página (26) y último registro (27); 7 palabras por entrada de campo; un campo de texto ocupa una entrada por palabra y guarda 4 caracteres por palabra; 508 palabras útiles por página de datos. DmFile coincide con este lector en 19 499 filas y 189 853 celdas de 7 tablas de tutorial. — `tests/_dm_formato.py`, `test_dmfile.py`.
- `DmTable.DeleteRow` falla con "Clase no registrada"; `GetColumnMin`/`GetColumnMax` en lectura devuelven el valor de la fila actual. Al crear una tabla con `DmTableADO`, las columnas de texto no quedan accesibles (`SetNamedColumn` y `SetColumn` fallan); con `DmTable` sí. Un esquema nuevo es de precisión simple salvo `DoublePrecision = True`. — `test_dmfile.py`, 18-10-2026.

## Sin interfaz, no sirven
- `DatamineStudioRM.ScriptHelper` (scriptlet x64) abre un diálogo propio al crearse fuera de Studio RM y el proceso queda esperando. — prueba del 18-10-2026.
- `Datamine.DSDIE3.Convert()` con importación y exportación sin interfaz lanza `LicenseServicesNT.exe -Embedding` y se queda esperando la licencia (cortado a los 60 s). — prueba del 18-10-2026.

## Ayuda
- 42 CHM decompilados, 5 378 temas: `StudioRM.chm` trae `Process_Help_XML` (284), `Command_Help` (527 comandos 3D), `Macro_Command_Help` (41), `MSO` (31), `Decline_Optimizer` (7), `Uniform_Conditioning` (13). — `scripts\f3_ayuda.py`.
- `hh.exe -decompile` falla sin aviso si la ruta del CHM tiene espacios. — prueba del 18-10-2026.
