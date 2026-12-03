/**
 * Tipos del contrato REST entre el frontend y la API (conector REST con JSON del LAB4).
 * Los nombres de las claves JSON son los que responde FastAPI; si el backend
 * cambia una clave, se ajusta solo aquí.
 */

/** Categorías del catálogo de la versión LAB5 (Luminaria, Enchufe, Interruptor). */
export type TipoSimbolo = 'luminaria' | 'enchufe' | 'interruptor';

/** Estados de la cubicación expuestos por la API (PENDIENTE_ANALISIS, PENDIENTE_REVISION, FALLIDA). */
export type EstadoProyecto = 'uploaded' | 'analyzed' | 'failed';

/** Detección registrada (RF-05). x e y pueden venir nulas si el bloque no tiene ubicación. */
export interface Simbolo {
  id: number;
  type: TipoSimbolo;
  x: number | null;
  y: number | null;
}

/** Fila de la tabla de cantidades por categoría (RF-06). */
export interface ItemResultado {
  type: TipoSimbolo;
  count: number;
}

/** Respuesta de POST /analyze y GET /results (armar_respuesta del backend). */
export interface ResultadoAnalisis {
  project_id: number;
  status: EstadoProyecto;
  symbols: Simbolo[];
  /** Siempre trae las tres claves, aunque valgan 0 (count_components). */
  counts: Record<TipoSimbolo, number>;
  total: number;
}

/** Respuesta 201 de POST /api/projects. */
export interface ProyectoCreado {
  project_id: number;
  status: EstadoProyecto;
}

/** Error normalizado: status HTTP (0 si no hubo respuesta) y el `detail` de FastAPI. */
export interface ErrorApi {
  status: number;
  detail: string;
}
