# Caso Scooplab → Datamine · F0: datos con fuente

Ciclo de acarreo del scoop en la Mina Socorro (U.P. Uchucchacua). Cada dato con su fuente, verificada el 18-10-2026 sobre el texto del PDF.
**Los trazos de `red.json` y `casos\*.json` (coordenadas, radios, sobreanchos, longitudes de ruta) son de diseño, no topografía de la mina.**

Fuentes: **T** = Deudor Yalico, J. (2019), tesis UNDAC, `C:\Datos-Rars\scooplab\g5-servicios-auxiliares\TESIS BUENAVENTURA.pdf` (PDF = impresa + 12; págs. 89-92 son anexo sin número impreso) · **X** = `Caso_Practico_Scoop_Uchucchacua v3.xlsx` (celda) · **S** = Scooplab `datos\*.json` · **F** = ficha del fabricante.

## Acarreo (tesis)

| Dato | Valor | Fuente |
|---|---|---|
| Equipo | Scooptram 3.5 yd³, diésel, control remoto | T PDF 72 (impr. 60), Tabla 21 |
| Capacidad por cuchara | 4.17 TCS (esponj. 63.62 %, 3.00 TCS/m³, llenado 85 %, 1 yd³ = 0.765 m³) | T PDF 72, Tabla 21 |
| Ciclo promedio por cuchara | **3 min** (medido, no desglosado) | T PDF 72 y 73, Tabla 22 |
| Rendimiento | **83.4 TCS/h** · 60 cucharas · 250 TCS/guardia en 3 h | T PDF 72, Tabla 22 (PDF 73) |
| Disponibilidad mecánica / utilización efectiva | **80 % / 75 %** | T PDF 73 (impr. 61), Tabla 22 |
| Ruta | tajo 6675-2, ventanas 1 a 13 al echadero principal "en la parte intermedia del tajeo" (sin distancia) | T PDF 72 |
| Potencia del scoop | 182 HP | T PDF 76 (impr. 64), Tabla 24 |
| Ventanas de extracción al ore pass | 3.0 × 3.0 m, distancia 10 m | T PDF 92 (anexo) |
| Rampa Fernando / Rampa 626 | 4.0 × 4.0 m, gradiente −13 % | T PDF 90 (anexo) |
| Rampas positivas a tajos | **3.0 × 3.0 y 2.7 × 2.7 m**, +15 % | T PDF 90 y 91 (anexo) |
| Ventanas negativas a la veta | −17 % | T PDF 91 (anexo) |
| Personas, jumbo, camión (tajo 6675-2) | 6 por guardia · 53 HP · 197.5 HP | T PDF 76, Tabla 24 |

## Ciclo calculado (Excel)

| Dato | Valor | Fuente |
|---|---|---|
| Distancia ida / vuelta | 80 m / 80 m ("ventana al echadero, tajo 6675-2") | X B28, B31 — **supuesto**: la tesis no da distancia |
| Velocidad cargado / vacío | 8 / 12 km/h | X B29, B32 — **supuesto** |
| Carga / descarga / demoras | 0.6 / 0.3 / 0.5 min | X B27, B30, B33 — **supuesto** |
| Ciclo calculado | 2.40 min | X B34 = 0.6 + 0.6 + 0.3 + 0.4 + 0.5 |
| Sección de rampa positiva | 3.0 × 3.7 m | X B13-B14 — **difiere de la tesis** (3.0 × 3.0 / 2.7 × 2.7, PDF 90); Scooplab usa la del Excel |

## Equipos y regla de velocidad (Scooplab)

| Dato | Valor | Fuente |
|---|---|---|
| n = 2 Sandvik Toro LH307 (seleccionado, X B5) | 20 000 kg, 7 000 kg útil, 160 kW, 3.1 m³ | F TS3-LH307-B-04B (2024), S `equipos.json` |
| n = 1 Atlas Copco Scooptram ST3.5 | 17 100 kg, 6 000 kg útil, 136 kW, 2.68 m³ | F 9851 2254 01g (2010); **identificación inferida**: la tesis no nombra el modelo, solo "3.5 yd³" y 182 HP (= 136 kW) |
| Velocidad en pendiente | v = min(v_plano, 0.49·P / (m·g·(0.03 + i))), g = 9.81 | S `engine\red.py`; η = 0.49 ajustado a la tabla de la ficha ST3.5 (12.5 % → 6.9 km/h cargado); rodadura 3 % **supuesto** de esas tablas |
| Bajada | manda v_plano (sin límite por frenado) | S `engine\red.py` — **supuesto** |
| Curvas | la longitud de la ruta cambia dos tangentes por el arco: r·δ − 2r·tan(δ/2), en planta | S `engine\red.py` — **diseño** |

## Rutas de los casos (diseño)

| Caso | Archivo | Pendientes | Fuente de las pendientes |
|---|---|---|---|
| rampa_fernando | `red.json` | Fernando −13 %, rampa positiva +15 % | T PDF 90 |
| subida | `casos\subida.json` | rampa +13 % (profundización) | T PDF 90 (13 %); sentido de **diseño** |
| ventana_negativa | `casos\ventana_negativa.json` | rampa −15 %, ventana −17 % | T PDF 91 |
| ciclo_minado | `casos\ciclo_minado.json` | 0 % | **diseño** |

## Ciclo de minado del tajo 6675-2 (F5, `casos\ciclo_minado.json`)

Con fuente en la tesis: 6 personas, jumbo 53 HP, camión 197.5 HP (PDF 76). Sin fuente en la tesis (de Scooplab): 34 taladros cargados + 2 de alivio, 3.5 m, 45 / 102 mm, densidad 2.7 t/m³, esponjamiento 0.5, manga a 6 m. Marcados **supuesto** en el propio JSON: min por taladro (2.5) y por alivio (8), 3 kg/taladro, eficiencia 0.9, carguío 60, ventilación 30, desatado 30, sostenimiento 60, servicios 45 min, shotcrete 5 cm y rebote 15 %.
