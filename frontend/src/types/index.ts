/**
 * Tipos del contrato REST entre el frontend y la API (conector REST con JSON del LAB4).
 * Los nombres de las claves JSON son los que responde FastAPI; si el backend
 * cambia una clave, se ajusta solo aquí.
 */

/** Categorías del catálogo de la versión LAB5 (Luminaria, Enchufe, Interruptor). */
export type TipoSimbolo = 'luminaria' | 'enchufe' | 'interruptor';

/**
 * Estados de la cubicación expuestos por la API: PENDIENTE_ANALISIS, PENDIENTE_REVISION,
 * FALLIDA y, desde LAB6, REVISADA y CANCELADA.
 */
export type EstadoProyecto = 'uploaded' | 'analyzed' | 'failed' | 'reviewed' | 'cancelled';

/** Origen de la detección (OrigenDeteccion del LAB3): el modelo o el proyectista. */
export type OrigenSimbolo = 'auto' | 'manual';

/** Detección registrada (RF-05). x e y pueden venir nulas si el bloque no tiene ubicación. */
export interface Simbolo {
  id: number;
  type: TipoSimbolo;
  x: number | null;
  y: number | null;
  /** LAB6 · T05. Opcionales para aceptar respuestas antiguas sin estos campos. */
  origin?: OrigenSimbolo;
  /** Excluida por el proyectista: se ve en la lista pero no se cuenta (RF-09). */
  excluded?: boolean;
  /** Categoría que entregó el modelo; null en las manuales. Si difiere de type, se reclasificó. */
  original_type?: TipoSimbolo | null;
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
  /** LAB6. Versión que se envía en cada corrección para no pisar cambios de otra pestaña. */
  version?: number;
  /** Fecha ISO de la confirmación, o null si aún no se confirma. */
  reviewed_at?: string | null;
  /** Cuántas detecciones cambió el proyectista (reclasificadas, excluidas o agregadas). */
  corrections?: number;
  /** Solo en POST /symbols: ID del símbolo recién agregado. */
  created_id?: number;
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
