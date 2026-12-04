import type { CSSProperties } from 'react';
import { CATEGORIAS, itemsDeResultado } from '../constants/categorias';
import type { ResultadoAnalisis, TipoSimbolo } from '../types';

/** Letra y nombre de la categoría con su color (mismo color en plano, tabla y lista). */
export function EtiquetaCategoria({ type }: { type: TipoSimbolo }) {
  const { letra, nombre, color } = CATEGORIAS[type];
  return (
    <span className="categoria" style={{ '--color-categoria': color } as CSSProperties}>
      <span className="categoria__letra" aria-hidden="true">{letra}</span>
      {nombre}
    </span>
  );
}

/**
 * P2-05 · Tabla de cantidades por categoría (RF-06, RF-07).
 * Las tres categorías se muestran siempre, también las que tienen 0, y al final el total.
 */
export function TablaResultados({ resultado }: { resultado: ResultadoAnalisis }) {
  return (
    <table className="tabla-resultados">
      <caption>Cantidades por categoría</caption>
      <thead>
        <tr>
          <th scope="col">Categoría</th>
          <th scope="col" className="numero">Cantidad</th>
        </tr>
      </thead>
      <tbody>
        {itemsDeResultado(resultado).map(({ type, count }) => (
          <tr key={type}>
            <th scope="row"><EtiquetaCategoria type={type} /></th>
            <td className="numero">{count}</td>
          </tr>
        ))}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row">Total</th>
          <td className="numero">{resultado.total}</td>
        </tr>
      </tfoot>
    </table>
  );
}
