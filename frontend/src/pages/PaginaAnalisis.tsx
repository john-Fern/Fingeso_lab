import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Boton, Mensaje } from '../components/comunes';
import { CATEGORIAS, itemsDeResultado } from '../constants/categorias';
import { analizar, esErrorApi, obtenerResultados } from '../services/api';
import type { ResultadoAnalisis } from '../types';
import './PaginaAnalisis.css';

/** P3-05. Resumen mínimo disponible; no sustituye la revisión/edición P2-05. */
export function PaginaAnalisis() {
  const { id } = useParams();
  const projectId = Number(id);
  if (!Number.isSafeInteger(projectId) || projectId <= 0) {
    return <Mensaje tipo="error" titulo="Proyecto inválido"><Link to="/cargar">Cargar otro plano</Link></Mensaje>;
  }
  return <AnalisisProyecto key={projectId} projectId={projectId} />;
}

function AnalisisProyecto({ projectId }: { projectId: number }) {
  const [resultado, setResultado] = useState<ResultadoAnalisis | null>(null);
  const [cargando, setCargando] = useState(true);
  const [analizando, setAnalizando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [noExiste, setNoExiste] = useState(false);
  const peticionActiva = useRef(false);

  useEffect(() => {
    let activo = true;
    obtenerResultados(projectId)
      .then((data) => { if (activo) setResultado(data); })
      .catch((cause: unknown) => {
        if (!activo) return;
        setError(esErrorApi(cause) ? cause.detail : 'No se pudo consultar el proyecto.');
        setNoExiste(esErrorApi(cause) && cause.status === 404);
      })
      .finally(() => { if (activo) setCargando(false); });
    return () => { activo = false; };
  }, [projectId]);

  async function alAnalizar() {
    if (peticionActiva.current) return;
    peticionActiva.current = true;
    setAnalizando(true);
    setError(null);
    setResultado(null);
    try {
      setResultado(await analizar(projectId));
    } catch (cause) {
      setError(esErrorApi(cause) ? cause.detail : 'Ocurrió un error inesperado al analizar.');
      setNoExiste(esErrorApi(cause) && cause.status === 404);
    } finally {
      peticionActiva.current = false;
      setAnalizando(false);
    }
  }

  return (
    <section className="pagina analisis">
      <p className="pagina__migas">Nueva cubicación › Análisis y revisión</p>
      <h1 className="pagina__titulo">Proyecto #{projectId}</h1>
      <p className="pagina__bajada">Analiza el plano y revisa las cantidades detectadas.</p>
      <div className="analisis__acciones">
        <Boton onClick={alAnalizar} disabled={cargando || noExiste}
          cargando={analizando} textoCargando="Analizando plano…">
          {resultado?.status === 'analyzed' ? 'Volver a analizar' : 'Analizar plano'}
        </Boton>
        <Link to="/cargar">Cargar otro plano</Link>
      </div>
      {cargando && <Mensaje>Consultando proyecto…</Mensaje>}
      {analizando && <Mensaje>El análisis está en curso. Espera a que termine.</Mensaje>}
      {error && <Mensaje tipo="error" titulo="No se pudo completar la operación">{error}</Mensaje>}
      {resultado?.status === 'uploaded' && <Mensaje>Plano cargado. Presiona Analizar para detectar sus componentes.</Mensaje>}
      {resultado?.status === 'failed' && <Mensaje tipo="error">El último análisis falló. Puedes reintentar o cargar otro plano.</Mensaje>}
      {resultado?.status === 'analyzed' && (
        <div className="tarjeta analisis__resultados">
          <Mensaje tipo={resultado.total === 0 ? 'vacio' : 'exito'} titulo="Análisis completado">
            {resultado.total === 0 ? 'No se detectaron componentes eléctricos.' : `Total detectado: ${resultado.total}`}
          </Mensaje>
          <table>
            <caption>Cantidades detectadas</caption>
            <thead><tr><th scope="col">Categoría</th><th scope="col">Cantidad</th></tr></thead>
            <tbody>{itemsDeResultado(resultado).map(({ type, count }) => (
              <tr key={type}><th scope="row">{CATEGORIAS[type].nombre}</th><td>{count}</td></tr>
            ))}</tbody>
          </table>
          <p>Revisa el resultado antes de utilizarlo: algunos símbolos pueden quedar sin detectar.</p>
          <details>
            <summary>Ver componentes detectados ({resultado.symbols.length})</summary>
            <div className="analisis__lista">
              <table>
                <caption>Coordenadas en píxeles del plano original</caption>
                <thead><tr><th>ID</th><th>Categoría</th><th>X</th><th>Y</th></tr></thead>
                <tbody>{resultado.symbols.map((s) => (
                  <tr key={s.id}><td>{s.id}</td><td>{CATEGORIAS[s.type].nombre}</td>
                    <td>{s.x?.toFixed(1) ?? '—'}</td><td>{s.y?.toFixed(1) ?? '—'}</td></tr>
                ))}</tbody>
              </table>
            </div>
          </details>
        </div>
      )}
    </section>
  );
}
