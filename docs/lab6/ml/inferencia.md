# Inferencia sin reentrenamiento · Protocolo previo

Rama feature/lab6-ml a partir de 2cb65e1. La base publicada, last.pt y best.pt se comparan sin modificar sus bytes. Los dos candidatos tienen archivos distintos pero idénticos tensores de inferencia una vez cargados. Se ejecutarán ambos como control.

## Particiones y criterio de selección

- Validación de desarrollo, sin escenas del conjunto de entrenamiento. Casa C P1 iluminación y enchufes, y sector de la escuela Campo Lindo 115779. Tres PNG a 300 dpi con 49 referencias manuales, 32 luminarias, 9 enchufes y 8 interruptores. La escuela representa una simbología distinta a la residencial. El primer piso se usó en la selección histórica y el entrenamiento sintético utilizó la leyenda de Casa C. No estimar generalización con esta validación.
- No abrir predicciones ni usar imágenes de Paine, Peralillo o Araucanía en el barrido. Se preservan sus resultados históricos y el segundo piso de Casa C. Reservar sin inferencia Casa E y el nuevo plano MOP 115966. La primera es de la misma familia gráfica que Casa C.
- Comparar F1 macro de las tres categorías con el mismo peso. Desempatar por F1 micro, menos FP, menor distancia de la geometría de producción y luego menor suma de umbrales. Conservar los empates de pesos equivalentes. La decisión final queda en manos de Bryan. Informar los controles sintéticos por separado.
- Confianzas 0,25 / 0,30 / 0,35 / 0,40 / 0,45 / 0,50 / 0,60 / 0,70, tanto uniformes como combinadas. Umbral por clase antes de NMS global. Emparejamiento uno a uno en píxeles originales con tolerancias históricas. Los TP, FP y FN se suman por categoría antes de calcular índices. F1 micro usa los totales globales.
- Variar por separado la escala de la imagen (2/3, 1 y 1,25), segmentos (512, 640, 768 px), solapamiento nominal (0, 128, 256 px), región exclusiva y NMS global. Mantener entrada de red 640, propuestas desde 0,01, IoU 0,45 y tope de 300 por segmento. Medir CPU con modelo caliente, sin render PDF, interfaz ni anotación. Reutilizar propuestas al cambiar filtros y distinguir el tiempo reconstruido del medido extremo a extremo.
