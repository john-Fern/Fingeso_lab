import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { BotonDescarga } from '../components/BotonDescarga';
import { Boton, Dialogo, Mensaje } from '../components/comunes';
import { VisorPlano } from '../components/VisorPlano';
import { ListaSimbolos } from '../components/ListaSimbolos';
import { EtiquetaCategoria, TablaResultados } from '../components/TablaResultados';
import { CATEGORIAS, ORDEN_CATEGORIAS } from '../constants/categorias';
import { ETIQUETA_ANALIZANDO, ETIQUETA_ESTADO } from '../constants/estados';
import {
  agregarSimbolo, analizar, cambiarExclusion, cancelar, confirmar, esErrorApi, obtenerCatalogo, obtenerResultados,
  reclasificar, USE_MOCK,
} from '../services/api';
import type { ErrorApi, EstadoProyecto, ResultadoAnalisis, Simbolo, TipoSimbolo } from '../types';
import { formatearFecha } from '../utils/fecha';
import './PaginaAnalisis.css';

/**
 * Pantalla 02 · Análisis y revisión (LAB4, Figura 4) y Pantalla 03 · Cubicación revisada.
 * P3-05: botón Analizar, bloqueo de doble envío, errores y reintento.
 * P2-05: tabla de cantidades, listado de símbolos y estado con el vocabulario del wireframe.
 * LAB6 · T06 a T10 (Jon): reclasificar, excluir y restaurar, agregar faltantes en el plano,
 * confirmar con resumen previo y cancelar. Al confirmar, la pantalla queda de solo lectura.
 * LAB6 · T13 y T15 (Boris): descargar la planilla XLSX de la revisada y avisar qué categorías
 * dejó fuera el catálogo.
 */
export function PaginaAnalisis() {
  const { id } = useParams();
  const projectId = Number(id);
  if (!Number.isSafeInteger(projectId) || projectId <= 0 || projectId > 2_147_483_647) {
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

type Dialogos = 'confirmar' | 'cancelar' | 'reanalizar';

function AnalisisProyecto({ projectId }: { projectId: number }) {
  const [resultado, setResultado] = useState<ResultadoAnalisis | null>(null);
  const [estado, setEstado] = useState<EstadoProyecto | null>(null);
  const [motivoFallo, setMotivoFallo] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [analizando, setAnalizando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [noExiste, setNoExiste] = useState(false);
  const [disponible, setDisponible] = useState(false);
  const [seleccion, setSeleccion] = useState<Simbolo | null>(null);
  // LAB6 · revisión
  const [guardando, setGuardando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [errorRevision, setErrorRevision] = useState<string | null>(null);
  const [tipoAgregar, setTipoAgregar] = useState<TipoSimbolo | null>(null);
  const [dialogo, setDialogo] = useState<Dialogos | null>(null);
  // LAB6 · T15: categorías que el catálogo deja fuera de los análisis (solo para avisar).
  const [fueraDelCatalogo, setFueraDelCatalogo] = useState<TipoSimbolo[]>([]);
  const peticionActiva = useRef(false);

  useEffect(() => {
    let activo = true;
    obtenerCatalogo()
      .then((catalogo) => {
        if (activo) setFueraDelCatalogo(ORDEN_CATEGORIAS.filter((t) => !catalogo.enabled.includes(t)));
      })
      .catch(() => { /* el aviso es opcional: sin catálogo la pantalla funciona igual */ });
    return () => { activo = false; };
  }, []);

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

  async function analizarAhora(descartar: boolean) {
    if (peticionActiva.current) return;
    peticionActiva.current = true;
    setDialogo(null);
    setAnalizando(true);
    setError(null);
    setErrorRevision(null);
    setAviso(null);
    setTipoAgregar(null);
    setMotivoFallo(null);
    setSeleccion(null);
    const anterior = resultado;
    setResultado(null);
    try {
      const data = await analizar(projectId, descartar);
      setResultado(data);
      setEstado(data.status);
    } catch (cause) {
      if (esErrorApi(cause) && cause.status === 409) {
        // T06: la API no reanaliza en silencio una cubicación corregida o cerrada.
        setResultado(anterior);
        setErrorRevision(cause.detail);
      } else if (esErrorApi(cause) && ERRORES_DE_ANALISIS.has(cause.status)) {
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

  function alAnalizar() {
    // T06: si hay correcciones, primero se pide confirmación explícita para descartarlas.
    if ((resultado?.corrections ?? 0) > 0) setDialogo('reanalizar');
    else void analizarAhora(false);
  }

  /** Ejecuta una operación de revisión. Una sola a la vez: evita el doble envío (Whittaker). */
  const revisar = useCallback(async (operacion: () => Promise<ResultadoAnalisis>, exito?: string) => {
    if (peticionActiva.current) return;
    peticionActiva.current = true;
    setGuardando(true);
    setErrorRevision(null);
    setAviso(null);
    try {
      const data = await operacion();
      setResultado(data);
      setEstado(data.status);
      if (exito) setAviso(exito);
    } catch (cause) {
      setErrorRevision(esErrorApi(cause) ? cause.detail : 'No se pudo guardar el cambio.');
      if (esErrorApi(cause) && cause.status === 409) {
        // Otra pestaña o un análisis cambió la cubicación: se muestra la versión vigente.
        try {
          const vigente = await obtenerResultados(projectId);
          setResultado(vigente);
          setEstado(vigente.status);
        } catch { /* se mantiene el mensaje de error */ }
      }
    } finally {
      peticionActiva.current = false;
      setGuardando(false);
    }
  }, [projectId]);

  const version = resultado?.version ?? 1;
  const editable = resultado?.status === 'analyzed' && !analizando;
  const cerrada = estado === 'reviewed' || estado === 'cancelled';

  const edicion = editable ? {
    ocupado: guardando,
    reclasificar: (s: Simbolo, tipo: TipoSimbolo) => revisar(() => reclasificar(projectId, s.id, tipo, version),
      `Símbolo #${s.id} cambiado a ${CATEGORIAS[tipo].nombre.toLowerCase()}.`),
    cambiarExclusion: (s: Simbolo, excluida: boolean) => revisar(() => cambiarExclusion(projectId, s.id, excluida, version),
      excluida ? `Símbolo #${s.id} excluido. Puedes restaurarlo.` : `Símbolo #${s.id} restaurado.`),
  } : undefined;

  const modoAgregar = editable && tipoAgregar && disponible ? {
    tipo: tipoAgregar,
    // No se selecciona el nuevo símbolo: eso cambiaría el zoom mientras se siguen agregando.
    alElegir: ({ x, y }: { x: number; y: number }) => revisar(() => agregarSimbolo(projectId, tipoAgregar, x, y, version),
      `${CATEGORIAS[tipoAgregar].nombre} agregado. Haz clic de nuevo para agregar otro.`),
  } : null;

  const claseEstado = analizando ? 'analizando' : estado;
  const etiquetaEstado = analizando ? ETIQUETA_ANALIZANDO : estado ? ETIQUETA_ESTADO[estado] : null;
  const correcciones = resultado?.corrections ?? 0;

  return (
    <section className="pagina analisis">
      <p className="pagina__migas">Nueva cubicación › {cerrada ? 'Cubicación revisada' : 'Análisis y revisión'}</p>
      <div className="analisis__cabecera">
        <h1 className="pagina__titulo">Proyecto #{projectId}</h1>
        {etiquetaEstado && (
          <span className={`estado estado--${claseEstado}`} aria-live="polite">{etiquetaEstado}</span>
        )}
        <div className="analisis__acciones">
          {!cerrada && (
            <Boton onClick={alAnalizar} disabled={cargando || noExiste || guardando || (!USE_MOCK && !disponible)}
              cargando={analizando} textoCargando="Analizando plano…">
              {resultado?.status === 'analyzed' ? 'Volver a analizar' : 'Analizar plano'}
            </Boton>
          )}
          <Link to="/cargar">Cargar otro plano</Link>
        </div>
      </div>
      {cargando && <Mensaje>Consultando proyecto…</Mensaje>}
      {analizando && <Mensaje>El análisis está en curso. Espera a que termine.</Mensaje>}
      {error && <Mensaje tipo="error" titulo="No se pudo completar la operación">{error}</Mensaje>}
      {errorRevision && <Mensaje tipo="error" titulo="No se guardó el cambio">{errorRevision}</Mensaje>}
      {aviso && !errorRevision && <Mensaje tipo="exito">{aviso}</Mensaje>}
      {!analizando && (USE_MOCK || disponible) && estado === 'uploaded' && (
        <Mensaje>Plano cargado. Presiona Analizar para detectar sus componentes.</Mensaje>
      )}
      {!analizando && estado === 'failed' && (
        <Mensaje tipo="error" titulo="Fallida">
          {motivoFallo ?? 'El último análisis falló.'} Puedes reintentar o cargar otro plano.
        </Mensaje>
      )}
      {estado === 'reviewed' && resultado && (
        <Mensaje tipo="exito" titulo="Cubicación revisada" acciones={<>
          <BotonDescarga projectId={projectId} />
          <Link to="/historial" className="mensaje__enlace">Ver historial</Link>
        </>}>
          Las cantidades quedaron guardadas y ya no se pueden editar (confirmada el{' '}
          {formatearFecha(resultado.reviewed_at)}). La copia temporal del plano se eliminó.
        </Mensaje>
      )}
      {!cerrada && fueraDelCatalogo.length > 0 && (
        <Mensaje titulo="Catálogo con categorías deshabilitadas">
          Los análisis no registran {fueraDelCatalogo.map((t) => CATEGORIAS[t].nombre.toLowerCase()).join(' ni ')}.
          {' '}<Link to="/catalogo">Cambiar el catálogo</Link>
        </Mensaje>
      )}
      {estado === 'cancelled' && (
        <Mensaje tipo="vacio" titulo="Cubicación cancelada">
          Esta cubicación se descartó y no se puede modificar. Carga el plano de nuevo para empezar otra.
        </Mensaje>
      )}
      <div className={resultado && !USE_MOCK && !cerrada ? 'analisis__columnas' : ''}>
        {!USE_MOCK && !noExiste && estado && !cerrada && (
          <VisorPlano projectId={projectId} simbolos={resultado?.symbols ?? []}
            seleccionado={seleccion} alCambiarDisponibilidad={setDisponible} agregar={modoAgregar} />
        )}
        {resultado && resultado.status !== 'uploaded' && resultado.status !== 'failed' && (
          <aside className={`analisis__resultados${cerrada ? ' analisis__resultados--cerrada' : ''}`}
            aria-label="Resultados del análisis">
            {editable && (
              <div className="tarjeta analisis__panel revision" aria-label="Revisión">
                <h2>Revisión</h2>
                <p className="revision__resumen">
                  {correcciones === 0 ? 'Sin correcciones todavía.' : `${correcciones} ${correcciones === 1 ? 'corrección' : 'correcciones'}.`}
                </p>
                <div className="revision__agregar" role="group" aria-label="Agregar faltante">
                  <span>Agregar faltante:</span>
                  {ORDEN_CATEGORIAS.map((tipo) => (
                    <button key={tipo} type="button" className="revision__tipo" aria-pressed={tipoAgregar === tipo}
                      disabled={!disponible || guardando} aria-label={`Agregar ${CATEGORIAS[tipo].nombre.toLowerCase()}`}
                      onClick={() => setTipoAgregar(tipoAgregar === tipo ? null : tipo)}>
                      <EtiquetaCategoria type={tipo} />
                    </button>
                  ))}
                </div>
                {tipoAgregar && (
                  <p className="revision__ayuda">Haz clic en el plano. <button type="button" className="enlace-accion"
                    onClick={() => setTipoAgregar(null)}>Terminar de agregar</button></p>
                )}
                <div className="revision__acciones">
                  <Boton onClick={() => { setTipoAgregar(null); setDialogo('confirmar'); }} disabled={guardando}>
                    Confirmar revisión
                  </Boton>
                  <Boton variante="secundario" onClick={() => setDialogo('cancelar')} disabled={guardando}>
                    Cancelar cubicación
                  </Boton>
                </div>
              </div>
            )}
            {resultado.total === 0 && !cerrada && (
              <Mensaje tipo="vacio" titulo="Sin símbolos">
                No se detectaron componentes eléctricos. Las cantidades quedan en 0.
              </Mensaje>
            )}
            <div className="tarjeta analisis__panel">
              <TablaResultados resultado={resultado} />
            </div>
            {resultado.symbols.length > 0 && (
              <div className="tarjeta analisis__panel">
                <ListaSimbolos simbolos={resultado.symbols} seleccionado={seleccion?.id}
                  localizar={disponible && !cerrada ? simbolo => setSeleccion({ ...simbolo }) : undefined}
                  edicion={edicion} />
              </div>
            )}
            {!cerrada && (
              <p className="analisis__aviso">
                Revisa las cantidades. El modelo puede omitir o confundir símbolos.
              </p>
            )}
          </aside>
        )}
      </div>

      {dialogo === 'confirmar' && resultado && (
        <Dialogo titulo="¿Confirmar la cubicación?" alCerrar={() => setDialogo(null)} acciones={<>
          <Boton cargando={guardando} textoCargando="Confirmando…" onClick={async () => {
            await revisar(() => confirmar(projectId, version));
            setDialogo(null);
          }}>Confirmar</Boton>
          <Boton variante="secundario" onClick={() => setDialogo(null)}>Volver a revisar</Boton>
        </>}>
          <p>Estas son las cantidades que se guardarán. Después ya no podrás editarlas.</p>
          <TablaResultados resultado={resultado} />
          {correcciones > 0 && <p className="dialogo__nota">Incluye {correcciones} {correcciones === 1 ? 'corrección' : 'correcciones'} tuyas.</p>}
        </Dialogo>
      )}
      {dialogo === 'cancelar' && (
        <Dialogo titulo="¿Cancelar la cubicación?" alCerrar={() => setDialogo(null)} acciones={<>
          <Boton variante="peligro" cargando={guardando} textoCargando="Cancelando…" onClick={async () => {
            await revisar(() => cancelar(projectId, version));
            setDialogo(null);
          }}>Sí, cancelar</Boton>
          <Boton variante="secundario" onClick={() => setDialogo(null)}>No, seguir revisando</Boton>
        </>}>
          <p>Se descartará esta cubicación y se eliminará la copia temporal del plano. No se puede deshacer.</p>
        </Dialogo>
      )}
      {dialogo === 'reanalizar' && (
        <Dialogo titulo="¿Descartar tus correcciones?" alCerrar={() => setDialogo(null)} acciones={<>
          <Boton variante="peligro" onClick={() => analizarAhora(true)}>Descartar y analizar</Boton>
          <Boton variante="secundario" onClick={() => setDialogo(null)}>Mantener correcciones</Boton>
        </>}>
          <p>
            Tienes {correcciones} {correcciones === 1 ? 'corrección' : 'correcciones'}. Volver a analizar reemplaza
            todas las detecciones por las del modelo y se pierden.
          </p>
        </Dialogo>
      )}
    </section>
  );
}
