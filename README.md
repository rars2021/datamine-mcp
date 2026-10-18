# datamine-mcp

Servidor MCP para operar Datamine Studio RM 1.3.36 desde un LLM. En fase de estudio: inventario y mapa de funciones.

```powershell
.venv\Scripts\python.exe scripts\f0_binarios.py   # binarios
.venv\Scripts\python.exe scripts\f1_com_api.py    # typelibs COM
.venv\Scripts\python.exe scripts\f2_comandos.py   # 323 procesos con firma
.venv\Scripts\python.exe scripts\f3_ayuda.py      # CHM decompilados
.venv\Scripts\python.exe tools\generar_mapa.py    # mapa de funciones
.venv\Scripts\python.exe tools\generar_tablero.py # tablero HTML
```

Guía de trabajo: `CLAUDE.md`. Avance: `ESTADO.md`, `FLUJO.md`. Visión: `docs\VISION.md`.
Decompilado, ayudas e inventario no se suben (uso interno).
