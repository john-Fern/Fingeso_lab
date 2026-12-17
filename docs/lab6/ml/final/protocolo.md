# T18 · Protocolo cerrado antes de inferir

Base de ML 6bbecc8, integración e272f75. Código de inferencia en tools/ml6/fusion.py e inference.py. Sin entrenamiento ni ajuste tras abrir la reserva. Se utilizarán los [cuatro PNG originales de 300 dpi](../adaptadores.md), con su inventario verificado. Modelos y SHA-256 de los pesos locales:

- Publicado P · `48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe`
- Combinado C (best, época 17) · `03f749c294605e5a681c66c2ed1e1540a515b600bf7ecef905007938392515b0`
- Anterior A (last del candidato de ocho épocas) · `bc09ad0f924ca3793fdee55f261634001d75dbabc4f4e02bb08b64e5d834c6f8`

| Perfil | Luminaria | Enchufe | Interruptor | Cortes L/E/I |
|---|---|---|---|---|
| Publicado | P 640 | P 640 | P 640 | 0,35 / 0,35 / 0,25 |
| Combinado tomas 768 | C 512 + 1280 | C 768 | C 640 | 0,35 / 0,50 / 0,60 |
| Especialistas L+I | C 512 + 1280 | A 768 | C 640 | 0,35 / 0,50 / 0,60 |

CPU, cuatro hilos, entrada de red 640, propuestas a 0,01, máximo 300 por segmento, IoU 0,45. Solape 128 y región exclusiva. Coordenadas del raster original. Filtrar clase, procedencia y confianza antes de NMS global entre categorías a 0,45. Una ejecución de calentamiento con 01_sencillo y mediana de tres recorridos calientes, desde lectura hasta filtrado. Sin anotar dentro del tiempo. Comprobar igualdad entre repeticiones.

## Referencia manual previa

- SHA-256 de `.runtime/inferencia/fuentes.json` · `57e2d8526fd8add95d53cb167b080ca7b89e49585520f37b9ab7000f46baf02a`
- SHA-256 de `.runtime/entrega6/referencia.json` · `984d7d462376bba0dfcfee84dd7d806d58cea4b8db204e0d2636c436d8025b48`

Sin etiquetas de reserva previas. Una lectura de las plantas y una segunda inspección de cada centro sobre recortes del PNG, sin red, asistidas por las leyendas de Casa E e Isabel. Pendiente validación por segundo anotador humano. No se incluyen planos ni etiquetas privadas en Git. Una toma múltiple o un mando múltiple cuentan una vez por símbolo. Se excluyen cajas, cotas, terminales, circuitos, tableros y pulsadores de telerruptor. Se cuenta como FP toda propuesta no emparejada, incluidas predicciones sobre elementos dudosos.

| Proyecto y recorte | L / E / I | Radio en px y observaciones |
|---|---|---|
| Casa Tipo E enchufes | 1 / 14 / 1 | 24. Incluye el punto y mando del baño. |
| Casa Tipo E alumbrado | 8 / 0 / 5 | 24. Incluye los dos apliques. Misma familia gráfica que C y exposición histórica posible. Control de transferencia separado. |
| Isabel la Católica norte | 101 / 0 / 12 | 48 para 92 fluorescentes, 22 para 9 plafones y 12 mandos. Escaneo. Se excluye una marca pequeña ambigua junto al borde inferior y los pulsadores con punto central. |
| Fernando Durán bloque A | 0 / 44 / 0 | 20 alrededor del semicírculo. Incluye matriz de 5 × 4. La p. 9 indica planta de enchufes, sin leyenda completa visible. Identificación por forma repetida y cableado. Mayor incertidumbre. |

Se usará correspondencia máxima uno a uno por clase dentro del radio euclídeo inclusivo de cada centro. Sumar TP, FP y FN antes de calcular precisión, recall y F1 micro. Macro promedia las clases con soporte real en cada grupo. Las clases ausentes conservan sus FP en el micro. Denominador cero queda vacío. Comparación primaria en los dos colegios juntos (157), desglosada por colegio. Casa E (29) siempre separada. Priorizar F1 micro escolar, revisar macro y falsas alarmas. Ante diferencias menores de 0,02 de F1 favorecer una red. Si el resultado es insuficiente para uso automático, mantener revisión obligatoria y evitar la sustitución directa.
