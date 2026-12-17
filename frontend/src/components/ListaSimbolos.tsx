import { CATEGORIAS, ORDEN_CATEGORIAS } from '../constants/categorias';
import type { Simbolo, TipoSimbolo } from '../types';
import { EtiquetaCategoria } from './TablaResultados';

/** Coordenada con un decimal, o "—" si el símbolo no trae ubicación. */
export function formatearCoordenada(valor: number | null | undefined): string {
  return valor === null || valor === undefined ? '—' : valor.toFixed(1);
}

/** LAB6 · T06/T07. Acciones de revisión; si no se pasan, la lista es de solo lectura. */
export interface EdicionSimbolos {
  reclasificar: (simbolo: Simbolo, tipo: TipoSimbolo) => void;
  cambiarExclusion: (simbolo: Simbolo, excluida: boolean) => void;
  /** Mientras se guarda un cambio no se aceptan otros (evita el doble envío). */
  ocupado: boolean;
}

/** Marcas de lo que cambió el proyectista: así cada corrección queda identificable (T05). */
function Marcas({ simbolo }: { simbolo: Simbolo }) {
  const reclasificado = simbolo.origin !== 'manual' && simbolo.original_type && simbolo.original_type !== simbolo.type;
  return (
    <>
      {simbolo.origin === 'manual' && <span className="marca marca--manual">Manual</span>}
      {simbolo.excluded && <span className="marca marca--excluida">Excluida</span>}
      {reclasificado && (
        <span className="marca marca--cambio">antes: {CATEGORIAS[simbolo.original_type as TipoSimbolo].nombre}</span>
      )}
    </>
  );
}

/**
 * P2-05 · Listado de símbolos (RF-05, RF-07): ID, tipo y coordenadas en píxeles del plano original.
 * LAB6 (Jon): reclasificar con el selector de tipo (RF-08) y excluir o restaurar (RF-09).
 * Las excluidas siguen en la lista, tachadas, para poder restaurarlas (recuperabilidad, LAB4).
 */
export function ListaSimbolos({ simbolos, seleccionado, localizar, edicion }: {
  simbolos: Simbolo[];
  seleccionado?: number;
  localizar?: (simbolo: Simbolo) => void;
  edicion?: EdicionSimbolos;
}) {
  if (simbolos.length === 0) {
    return <p className="lista-simbolos__vacia">No hay símbolos detectados en este plano.</p>;
  }
  const excluidas = simbolos.filter((s) => s.excluded).length;
  return (
    <div className="lista-simbolos">
      <table>
        <caption>
          Símbolos ({simbolos.length}{excluidas > 0 ? `, ${excluidas} excluidos` : ''})
          {localizar && <small>Selecciona un ID para ubicarlo en el plano.</small>}
          {edicion && <small>Cambia el tipo o excluye los que no correspondan.</small>}
        </caption>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Tipo</th>
            <th scope="col" className="numero">X (px)</th>
            <th scope="col" className="numero">Y (px)</th>
            {edicion && <th scope="col"><span className="solo-lector">Acción</span></th>}
          </tr>
        </thead>
        <tbody>
          {simbolos.map((simbolo) => {
            const clases = [seleccionado === simbolo.id && 'fila-activa', simbolo.excluded && 'fila-excluida']
              .filter(Boolean).join(' ');
            return (
              <tr key={simbolo.id} className={clases || undefined}>
                <td>
                  {localizar && simbolo.x !== null && simbolo.y !== null ? (
                    <button type="button" className="localizar" aria-label={`Localizar símbolo #${simbolo.id}`}
                      onClick={() => localizar(simbolo)}>#{simbolo.id}</button>
                  ) : <>#{simbolo.id}</>}
                </td>
                <td>
                  <div className="lista-simbolos__tipo">
                    {edicion && !simbolo.excluded ? (
                      <select aria-label={`Tipo del símbolo #${simbolo.id}`} value={simbolo.type}
                        disabled={edicion.ocupado}
                        onChange={(e) => edicion.reclasificar(simbolo, e.target.value as TipoSimbolo)}>
                        {ORDEN_CATEGORIAS.map((tipo) => (
                          <option key={tipo} value={tipo}>{CATEGORIAS[tipo].letra} · {CATEGORIAS[tipo].nombre}</option>
                        ))}
                      </select>
                    ) : <EtiquetaCategoria type={simbolo.type} />}
                    <Marcas simbolo={simbolo} />
                  </div>
                </td>
                <td className="numero">{formatearCoordenada(simbolo.x)}</td>
                <td className="numero">{formatearCoordenada(simbolo.y)}</td>
                {edicion && (
                  <td>
                    <button type="button" className="enlace-accion" disabled={edicion.ocupado}
                      aria-label={`${simbolo.excluded ? 'Restaurar' : 'Excluir'} símbolo #${simbolo.id}`}
                      onClick={() => edicion.cambiarExclusion(simbolo, !simbolo.excluded)}>
                      {simbolo.excluded ? 'Restaurar' : 'Excluir'}
                    </button>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
