import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Boton, Mensaje } from '../components/comunes';
import { ListaSimbolos } from '../components/ListaSimbolos';
import { TablaResultados } from '../components/TablaResultados';
import { ETIQUETA_ANALIZANDO, ETIQUETA_ESTADO } from '../constants/estados';
import { analizar, esErrorApi, obtenerResultados } from '../services/api';
import type { ErrorApi, EstadoProyecto, ResultadoAnalisis } from '../types';
import './PaginaAnalisis.css';

/**
 * Pantalla 02 · Análisis y revisión (LAB4, Figura 4).
 * P3-05: botón Analizar, bloqueo de doble envío, errores y reintento.
 * P2-05: tabla de cantidades, listado de símbolos y estado con el vocabulario del wireframe.
 */
export function PaginaAnalisis() {
  const { id } = useParams();
  const projectId = Number(id);
  if (!Number.isSafeInteger(projectId) || projectId <= 0) {
    return <Mensaje tipo="error" titulo="Proyecto inválido"><Link to="/cargar">Cargar otro plano</Link></Mensaje>;
  }
  return <AnalisisProyecto key={projectId} projectId={projectId} />;
}

/** GET /results responde 409 cuando no hay resultados: falta analizar o el último análisis falló. */
function estadoSinResultados(error: ErrorApi): EstadoProyecto {
  return error.detail.includes('falló') ? 'failed' : 'uploaded';
}

/** Errores de POST /analyze que dejan la cubicación como fallida (plano ilegible, modelo o inferencia). */
const ERRORES_DE_ANALISIS = new Set([422, 500, 503]);

function AnalisisProyecto({ projectId }: { projectId: number }) {
  const [resultado, setResultado] = useState<ResultadoAnalisis | null>(null);
  const [estado, setEstado] = useState<EstadoProyecto | null>(null);
  const [motivoFallo, setMotivoFallo] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [analizando, setAnalizando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [noExiste, setNoExiste] = useState(false);
  const peticionActiva = useRef(false);

  useEffect(() => {
    let activo = true;
    obtenerResultados(projectId)
      .then((data) => {
        if (!activo) return;
        setResultado(data);
        setEstado(data.status);
      })
      .catch((cause: unknown) => {
        if (!activo) return;
        if (esErrorApi(cause) && cause.status === 409) {
          const sinResultados = estadoSinResultados(cause);
          setEstado(sinResultados);
          if (sinResultados === 'failed') setMotivoFallo(cause.detail);
          return;
        }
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
    setMotivoFallo(null);
    setResultado(null);
    try {
      const data = await analizar(projectId);
      setResultado(data);
      setEstado(data.status);
    } catch (cause) {
      if (esErrorApi(cause) && ERRORES_DE_ANALISIS.has(cause.status)) {
        setEstado('failed');
        setMotivoFallo(cause.detail);
      } else {
        setError(esErrorApi(cause) ? cause.detail : 'Ocurrió un error inesperado al analizar.');
        setNoExiste(esErrorApi(cause) && cause.status === 404);
      }
    } finally {
      peticionActiva.current = false;
      setAnalizando(false);
    }
  }

  const claseEstado = analizando ? 'analizando' : estado;
  const etiquetaEstado = analizando ? ETIQUETA_ANALIZANDO : estado ? ETIQUETA_ESTADO[estado] : null;

  return (
    <section className="pagina analisis">
      <p className="pagina__migas">Nueva cubicación › Análisis y revisión</p>
      <div className="analisis__cabecera">
        <h1 className="pagina__titulo">Proyecto #{projectId}</h1>
        {etiquetaEstado && (
          <span className={`estado estado--${claseEstado}`} aria-live="polite">{etiquetaEstado}</span>
        )}
      </div>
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
      {!analizando && estado === 'uploaded' && (
        <Mensaje>Plano cargado. Presiona Analizar para detectar sus componentes.</Mensaje>
      )}
      {!analizando && estado === 'failed' && (
        <Mensaje tipo="error" titulo="Fallida">
          {motivoFallo ?? 'El último análisis falló.'} Puedes reintentar o cargar otro plano.
        </Mensaje>
      )}
      {resultado?.status === 'analyzed' && (
        <div className="analisis__resultados">
          {resultado.total === 0 && (
            <Mensaje tipo="vacio" titulo="Sin símbolos">
              No se detectaron componentes eléctricos. Las cantidades quedan en 0.
            </Mensaje>
          )}
          <div className="analisis__paneles">
            <div className="tarjeta analisis__panel">
              <TablaResultados resultado={resultado} />
            </div>
            <div className="tarjeta analisis__panel">
              <ListaSimbolos simbolos={resultado.symbols} />
            </div>
          </div>
          <p className="analisis__aviso">
            Revisa el resultado antes de utilizarlo: algunos símbolos pueden quedar sin detectar.
          </p>
        </div>
      )}
    </section>
  );
}
