import { CATEGORIAS, ORDEN_CATEGORIAS } from '../constants/categorias';
import type {
  EstadoCatalogo, EstadoProyecto, ResultadoAnalisis, ResumenHistorial, Simbolo, TipoSimbolo,
} from '../types';

/**
 * JSON de ejemplo del contrato. Coincide con plano_conocido.dxf (P3-02):
 * 2 luminarias en (120, 80) y (50, 90), 1 enchufe en (60, 20) y 0 interruptores.
 * Solo lo usa el modo simulado (VITE_USE_MOCK=true).
 */
export function resultadoEjemplo(projectId: number): ResultadoAnalisis {
  return {
    project_id: projectId,
    status: 'analyzed',
    symbols: [
      { id: 1, type: 'luminaria', x: 120, y: 80, origin: 'auto', excluded: false, original_type: 'luminaria' },
      { id: 2, type: 'luminaria', x: 50, y: 90, origin: 'auto', excluded: false, original_type: 'luminaria' },
      { id: 3, type: 'enchufe', x: 60, y: 20, origin: 'auto', excluded: false, original_type: 'enchufe' },
    ],
    counts: { luminaria: 2, enchufe: 1, interruptor: 0 },
    total: 3,
    version: 2,
    reviewed_at: null,
    corrections: 0,
  };
}

/**
 * LAB6. Revisión simulada para el modo de demostración (GitHub Pages), sin backend.
 * Recalcula cantidades con la misma regla de la API: solo cuentan las no excluidas.
 */
const memoria = new Map<number, ResultadoAnalisis>();

function recalcular(r: ResultadoAnalisis): ResultadoAnalisis {
  const counts = Object.fromEntries(ORDEN_CATEGORIAS.map((t) => [t, 0])) as Record<TipoSimbolo, number>;
  for (const s of r.symbols) if (!s.excluded) counts[s.type] += 1;
  const corrections = r.symbols.filter((s) => s.origin === 'manual' || s.excluded || s.type !== s.original_type).length;
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const nuevo = { ...r, counts, total, corrections, version: (r.version ?? 1) + 1 };
  memoria.set(r.project_id, nuevo);
  return nuevo;
}

export const simularRevision = {
  reiniciar(r: ResultadoAnalisis) {
    memoria.set(r.project_id, r);
    return r;
  },
  actual: (id: number) => memoria.get(id),
  aplicar(id: number, cambio: (s: Simbolo) => Simbolo) {
    const r = memoria.get(id) ?? resultadoEjemplo(id);
    return recalcular({ ...r, symbols: r.symbols.map(cambio) });
  },
  agregar(id: number, tipo: TipoSimbolo, x: number, y: number) {
    const r = memoria.get(id) ?? resultadoEjemplo(id);
    const nuevoId = Math.max(0, ...r.symbols.map((s) => s.id)) + 1;
    const simbolo: Simbolo = { id: nuevoId, type: tipo, x, y, origin: 'manual', excluded: false, original_type: null };
    return { ...recalcular({ ...r, symbols: [...r.symbols, simbolo] }), created_id: nuevoId };
  },
  terminar(id: number, estado: EstadoProyecto) {
    const r = memoria.get(id) ?? resultadoEjemplo(id);
    return recalcular({ ...r, status: estado, reviewed_at: estado === 'reviewed' ? new Date().toISOString() : null });
  },
  /** LAB6 · T14. Las revisadas de esta sesión simulada, la más reciente primero. */
  historial(filtro: string): ResumenHistorial[] {
    const texto = filtro.trim().toLowerCase();
    return [...memoria.values()]
      .filter((r) => r.status === 'reviewed')
      .map((r) => ({
        project_id: r.project_id, name: `Proyecto #${r.project_id}`, file_name: 'plano_conocido.png',
        reviewed_at: r.reviewed_at ?? null, counts: r.counts, total: r.total, corrections: r.corrections ?? 0,
      }))
      .filter((r) => !texto || r.name.toLowerCase().includes(texto))
      .sort((a, b) => (b.reviewed_at ?? '').localeCompare(a.reviewed_at ?? ''));
  },
};

/** LAB6 · T15. Catálogo simulado: empieza con las tres categorías habilitadas. */
let catalogo: TipoSimbolo[] = [...ORDEN_CATEGORIAS];

export const simularCatalogo = {
  actual(): EstadoCatalogo {
    return {
      categories: ORDEN_CATEGORIAS.map((key) => ({ key, name: CATEGORIAS[key].nombre, enabled: catalogo.includes(key) })),
      enabled: [...catalogo],
    };
  },
  guardar(habilitadas: TipoSimbolo[]): EstadoCatalogo {
    catalogo = ORDEN_CATEGORIAS.filter((t) => habilitadas.includes(t));
    return simularCatalogo.actual();
  },
  /** Igual que la API: el análisis solo registra las categorías habilitadas. */
  aplicar(r: ResultadoAnalisis): ResultadoAnalisis {
    const symbols = r.symbols.filter((s) => catalogo.includes(s.type));
    const counts = Object.fromEntries(
      ORDEN_CATEGORIAS.map((t) => [t, symbols.filter((s) => s.type === t).length]),
    ) as Record<TipoSimbolo, number>;
    return { ...r, symbols, counts, total: symbols.length };
  },
};
