import type { Simbolo } from '../types';
import { EtiquetaCategoria } from './TablaResultados';

/** Coordenada con un decimal, o "—" si el símbolo no trae ubicación. */
export function formatearCoordenada(valor: number | null | undefined): string {
  return valor === null || valor === undefined ? '—' : valor.toFixed(1);
}

/**
 * P2-05 · Listado de símbolos detectados (RF-05, RF-07): ID, tipo y coordenadas
 * en píxeles del plano original.
 */
export function ListaSimbolos({ simbolos, seleccionado, localizar }: {
  simbolos: Simbolo[];
  seleccionado?: number;
  localizar?: (simbolo: Simbolo) => void;
}) {
  if (simbolos.length === 0) {
    return <p className="lista-simbolos__vacia">No hay símbolos detectados en este plano.</p>;
  }
  return (
    <div className="lista-simbolos">
      <table>
        <caption>
          Símbolos detectados ({simbolos.length})
          {localizar && <small>Selecciona un ID para ubicarlo en el plano.</small>}
        </caption>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Tipo</th>
            <th scope="col" className="numero">X (px)</th>
            <th scope="col" className="numero">Y (px)</th>
          </tr>
        </thead>
        <tbody>
          {simbolos.map((simbolo) => (
            <tr key={simbolo.id} className={seleccionado === simbolo.id ? 'fila-activa' : undefined}>
              <td>
                {localizar && simbolo.x !== null && simbolo.y !== null ? (
                  <button type="button" className="localizar" aria-label={`Localizar símbolo #${simbolo.id}`}
                    onClick={() => localizar(simbolo)}>#{simbolo.id}</button>
                ) : <>#{simbolo.id}</>}
              </td>
              <td><EtiquetaCategoria type={simbolo.type} /></td>
              <td className="numero">{formatearCoordenada(simbolo.x)}</td>
              <td className="numero">{formatearCoordenada(simbolo.y)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
