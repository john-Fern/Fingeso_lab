import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { BotonDescarga } from '../components/BotonDescarga';
import { Boton, Mensaje } from '../components/comunes';
import { EtiquetaCategoria } from '../components/TablaResultados';
import { ORDEN_CATEGORIAS } from '../constants/categorias';
import { esErrorApi, obtenerHistorial } from '../services/api';
import type { ResumenHistorial } from '../types';
import { formatearFecha } from '../utils/fecha';
import './PaginaHistorial.css';

/**
 * Pantalla 04 · Historial (LAB6 · T14, Persona 2). Casos de uso «Consultar historial» y
 * «Reexportar cubicación» del informe de cambios.
 *
 * Lista las cubicaciones confirmadas con su fecha y cantidades guardadas, permite buscarlas
 * por nombre, abrirlas en solo lectura y volver a descargar la planilla. No necesita el plano
 * ni ejecuta el modelo: todo sale de los ítems confirmados (RNF-04).
 */
export function PaginaHistorial() {
  const [texto, setTexto] = useState('');
  const [filtro, setFiltro] = useState('');
  const [items, setItems] = useState<ResumenHistorial[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  const consultar = useCallback((buscar: string) => {
    let activo = true;
    setCargando(true);
    setError(null);
    obtenerHistorial(buscar)
      .then((datos) => { if (activo) setItems(datos); })
      .catch((causa: unknown) => {
        if (activo) setError(esErrorApi(causa) ? causa.detail : 'No se pudo consultar el historial.');
      })
      .finally(() => { if (activo) setCargando(false); });
    return () => { activo = false; };
  }, []);

  useEffect(() => consultar(filtro), [consultar, filtro]);

  function buscar(evento: FormEvent) {
    evento.preventDefault();
    setFiltro(texto.trim());
  }

  function limpiar() {
    setTexto('');
    setFiltro('');
  }

  return (
    <section className="pagina historial">
      <p className="pagina__migas">Historial</p>
      <h1 className="pagina__titulo">Historial de cubicaciones</h1>
      <p className="pagina__bajada">
        Cubicaciones confirmadas. Puedes abrirlas en solo lectura y volver a descargar su planilla, sin el plano ni un
        nuevo análisis.
      </p>

      <form className="historial__buscar" role="search" onSubmit={buscar}>
        <label className="solo-lector" htmlFor="buscar-historial">Buscar por nombre del proyecto</label>
        <input id="buscar-historial" className="campo__entrada" type="search" value={texto} maxLength={100}
          placeholder="Buscar por nombre del proyecto" onChange={(e) => setTexto(e.target.value)} />
        <Boton type="submit" variante="secundario">Buscar</Boton>
        {filtro && <button type="button" className="enlace-accion" onClick={limpiar}>Ver todas</button>}
      </form>

      {cargando && <Mensaje>Consultando el historial…</Mensaje>}
      {error && (
        <Mensaje tipo="error" titulo="No se pudo cargar el historial"
          acciones={<Boton variante="secundario" onClick={() => consultar(filtro)}>Reintentar</Boton>}>
          {error}
        </Mensaje>
      )}
      {!cargando && !error && items && items.length === 0 && (
        <Mensaje tipo="vacio" titulo={filtro ? 'Sin coincidencias' : 'Todavía no hay cubicaciones confirmadas'}
          acciones={filtro ? undefined : <Link to="/cargar">Ir a Nueva cubicación</Link>}>
          {filtro
            ? `Ninguna cubicación confirmada tiene «${filtro}» en su nombre.`
            : 'Cuando confirmes una revisión, aparecerá aquí.'}
        </Mensaje>
      )}

      {!error && items && items.length > 0 && (
        <div className="tarjeta historial__panel">
          <table className="historial__tabla">
            <caption>
              {items.length} {items.length === 1 ? 'cubicación confirmada' : 'cubicaciones confirmadas'}
              {filtro && <> con «{filtro}»</>}
            </caption>
            <thead>
              <tr>
                <th scope="col">Proyecto</th>
                <th scope="col">Revisada</th>
                {ORDEN_CATEGORIAS.map((tipo) => (
                  <th key={tipo} scope="col" className="numero"><EtiquetaCategoria type={tipo} /></th>
                ))}
                <th scope="col" className="numero">Total</th>
                <th scope="col"><span className="solo-lector">Acciones</span></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.project_id} data-proyecto={item.project_id}>
                  <th scope="row">
                    <Link to={`/proyectos/${item.project_id}`}>{item.name}</Link>
                    <small>#{item.project_id} · {item.file_name}
                      {item.corrections > 0 && ` · ${item.corrections} ${item.corrections === 1 ? 'corrección' : 'correcciones'}`}
                    </small>
                  </th>
                  <td>{formatearFecha(item.reviewed_at)}</td>
                  {ORDEN_CATEGORIAS.map((tipo) => <td key={tipo} className="numero">{item.counts[tipo] ?? 0}</td>)}
                  <td className="numero"><strong>{item.total}</strong></td>
                  <td>
                    <BotonDescarga projectId={item.project_id} texto="Descargar XLSX" variante="secundario"
                      etiqueta={`Descargar planilla de ${item.name}`} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
