import type { ItemResultado, ResultadoAnalisis, TipoSimbolo } from '../types';

/**
 * Letra, nombre y color de cada categoría, iguales en plano, tabla y lista
 * (principio de uniformidad del LAB4: L, E, I con el mismo color en todas las pantallas).
 */
export const CATEGORIAS: Record<TipoSimbolo, { letra: string; nombre: string; color: string }> = {
  luminaria: { letra: 'L', nombre: 'Luminaria', color: '#F59E0B' },
  enchufe: { letra: 'E', nombre: 'Enchufe', color: '#3B82F6' },
  interruptor: { letra: 'I', nombre: 'Interruptor', color: '#10B981' },
};

/** Orden fijo de las filas en la tabla de cantidades. */
export const ORDEN_CATEGORIAS: TipoSimbolo[] = ['luminaria', 'enchufe', 'interruptor'];

/** Convierte `counts` en filas, incluyendo las categorías con 0. */
export function itemsDeResultado(resultado: ResultadoAnalisis): ItemResultado[] {
  return ORDEN_CATEGORIAS.map((type) => ({ type, count: resultado.counts[type] ?? 0 }));
}
