import { useEffect, useState } from 'react';
import { Boton, Mensaje } from '../components/comunes';
import { EtiquetaCategoria } from '../components/TablaResultados';
import { ORDEN_CATEGORIAS } from '../constants/categorias';
import { esErrorApi, guardarCatalogo, obtenerCatalogo } from '../services/api';
import type { TipoSimbolo } from '../types';
import { cambiosCatalogo, seleccionValida } from '../utils/catalogo';
import './PaginaHistorial.css';

/**
 * Pantalla 05 · Catálogo de componentes (LAB6 · T15, Persona 2). RF-13 «Configurar tipos de
 * componentes», caso de uso del administrador en el LAB2.
 *
 * Elige qué categorías registran los próximos análisis. Guardar exige al menos una; Cancelar
 * vuelve a lo guardado sin enviar nada (recuperabilidad del wireframe). Las cubicaciones ya
 * confirmadas no cambian.
 */
export function PaginaCatalogo() {
  const [guardadas, setGuardadas] = useState<TipoSimbolo[] | null>(null);
  const [seleccion, setSeleccion] = useState<TipoSimbolo[]>([]);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    obtenerCatalogo()
      .then((datos) => {
        if (!activo) return;
        setGuardadas(datos.enabled);
        setSeleccion(datos.enabled);
      })
      .catch((causa: unknown) => {
        if (activo) setError(esErrorApi(causa) ? causa.detail : 'No se pudo consultar el catálogo.');
      })
      .finally(() => { if (activo) setCargando(false); });
    return () => { activo = false; };
  }, []);

  const hayCambios = guardadas !== null && cambiosCatalogo(guardadas, seleccion);
  const valida = seleccionValida(seleccion);

  function alternar(tipo: TipoSimbolo) {
    setAviso(null);
    setSeleccion((actual) => (actual.includes(tipo) ? actual.filter((t) => t !== tipo) : [...actual, tipo]));
  }

  async function guardar() {
    if (!valida || guardando) return;
    setGuardando(true);
    setError(null);
    setAviso(null);
    try {
      const datos = await guardarCatalogo(ORDEN_CATEGORIAS.filter((t) => seleccion.includes(t)));
      setGuardadas(datos.enabled);
      setSeleccion(datos.enabled);
      setAviso('Catálogo guardado. Se aplicará desde el próximo análisis.');
    } catch (causa) {
      setError(esErrorApi(causa) ? causa.detail : 'No se pudo guardar el catálogo.');
    } finally {
      setGuardando(false);
    }
  }

  function cancelar() {
    if (guardadas) setSeleccion(guardadas);
    setAviso(null);
    setError(null);
  }

  return (
    <section className="pagina catalogo">
      <p className="pagina__migas">Catálogo de componentes</p>
      <h1 className="pagina__titulo">Catálogo de componentes</h1>
      <p className="pagina__bajada">
        Elige qué tipos de componentes se registran al analizar un plano. Las cubicaciones ya confirmadas no cambian.
      </p>

      {cargando && <Mensaje>Consultando el catálogo…</Mensaje>}
      {error && <Mensaje tipo="error" titulo="No se pudo completar la operación">{error}</Mensaje>}
      {aviso && <Mensaje tipo="exito">{aviso}</Mensaje>}

      {guardadas && (
        <div className="tarjeta catalogo__panel">
          <fieldset className="catalogo__opciones" disabled={guardando}>
            <legend className="campo__etiqueta">Categorías habilitadas para el análisis</legend>
            {ORDEN_CATEGORIAS.map((tipo) => (
              <label key={tipo} className="catalogo__opcion">
                <input type="checkbox" checked={seleccion.includes(tipo)} onChange={() => alternar(tipo)} />
                <EtiquetaCategoria type={tipo} />
                {!guardadas.includes(tipo) && <span className="marca marca--excluida">deshabilitada</span>}
              </label>
            ))}
          </fieldset>
          {!valida && (
            <p className="campo__error" role="alert">Habilita al menos una categoría para poder analizar planos.</p>
          )}
          <p className="catalogo__nota">
            El modelo sigue reconociendo las tres clases. Deshabilitar una solo evita que sus símbolos se registren y
            se cuenten en los análisis siguientes; no enseña ni quita clases al modelo.
          </p>
          <div className="catalogo__acciones">
            <Boton onClick={guardar} disabled={!hayCambios || !valida} cargando={guardando} textoCargando="Guardando…">
              Guardar cambios
            </Boton>
            <Boton variante="secundario" onClick={cancelar} disabled={!hayCambios || guardando}>Cancelar</Boton>
          </div>
        </div>
      )}
    </section>
  );
}
