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
- Sintaxis de procesos: `&` archivos, `*` campos, `@` parámetros. — `Html\commands\*.xml` (323 procesos con archivos, campos, parámetros, rangos y defaults).
- Studio RM graba y reproduce scripts de lo hecho en la interfaz. — `StudioRM_ScriptingTutorial\recording_and_playback_of_scripts.htm`.
- ProgID `Datamine.StudioRM.Application` y 30 clases `Datamine.StudioRM.*` (Project, Commands, Selection, System…) registradas. — `HKCR`.
- La typelib de `StudioRM.exe` (recurso TYPELIB 1, 65 tipos) es **SYS_WIN32**: desde Python x64 se leen los nombres de tipo pero `GetTypeInfo` falla con `TYPE_E_CANTLOADLIBRARY`; los métodos de `DmApplication` etc. quedan por leer. — `scripts\f1_com_api.py`, copia en `_decomp\StudioRM_typelib.tlb`.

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
