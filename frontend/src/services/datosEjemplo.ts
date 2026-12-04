import type { ResultadoAnalisis } from '../types';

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
      { id: 1, type: 'luminaria', x: 120, y: 80 },
      { id: 2, type: 'luminaria', x: 50, y: 90 },
      { id: 3, type: 'enchufe', x: 60, y: 20 },
    ],
    counts: { luminaria: 2, enchufe: 1, interruptor: 0 },
    total: 3,
  };
}
