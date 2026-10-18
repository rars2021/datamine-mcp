"""Atajo: regenera el mapa del MCP (mapa/generar.py, esquema mapa-mcp/1). Se mantiene para los agentes y el loop.

Uso: .venv\\Scripts\\python.exe tools\\generar_tablero.py [--out ruta.html]
"""
import os
import runpy
import sys

sys.argv[0] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mapa", "generar.py")
runpy.run_path(sys.argv[0], run_name="__main__")
