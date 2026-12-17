import type { EstadoProyecto } from '../types';

/**
 * Nombre de cada estado con el vocabulario del wireframe (LAB4, Pantalla 02 y sección 4.3).
 * uploaded = PENDIENTE_ANALISIS, analyzed = PENDIENTE_REVISION, failed = FALLIDA,
 * reviewed = REVISADA y cancelled = CANCELADA (LAB6).
 */
export const ETIQUETA_ESTADO: Record<EstadoProyecto, string> = {
  uploaded: 'Pendiente de análisis',
  analyzed: 'Pendiente de revisión',
  failed: 'Fallida',
  reviewed: 'Revisada',
  cancelled: 'Cancelada',
};

/** Estado de la pantalla mientras la API procesa el plano. */
export const ETIQUETA_ANALIZANDO = 'Analizando';
