import { useEffect, useRef, useState, type ChangeEvent, type DragEvent, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Boton, Mensaje } from '../components/comunes';
import { MAX_UPLOAD_MB } from '../constants/archivo';
import { crearProyecto, esErrorApi } from '../services/api';
import { extensionDe, formatearTamano, revisarArchivo } from '../utils/archivo';
import './PaginaCarga.css';

/**
 * Pantalla 01 · Cargar plano (wireframe LAB4). RF-01, RF-02 y RF-03.
 *
 * Flujo: nombre del proyecto → seleccionar o arrastrar un PNG o JPG → Subir.
 * La revisión del navegador solo avisa; quien decide es el backend (ServicioPlanos).
 * Un 201 lleva a /proyectos/:id; un 422 o 413 muestra el `detail` junto al campo.
 */
export function PaginaCarga() {
  const navegar = useNavigate();
  const selectorRef = useRef<HTMLInputElement>(null);

  const [nombre, setNombre] = useState('');
  const [archivo, setArchivo] = useState<File | null>(null);
  const [arrastrando, setArrastrando] = useState(false);
  const [enviando, setEnviando] = useState(false);

  const [errorNombre, setErrorNombre] = useState<string | null>(null);
  const [errorArchivo, setErrorArchivo] = useState<string | null>(null);
  const [errorGeneral, setErrorGeneral] = useState<string | null>(null);

  const aviso = archivo ? revisarArchivo(archivo) : null;

  const [previa, setPrevia] = useState<string | null>(null);
  useEffect(() => {
    if (!archivo || aviso) {
      setPrevia(null);
      return;
    }
    const url = URL.createObjectURL(archivo);
    setPrevia(url);
    return () => URL.revokeObjectURL(url);
  }, [archivo, aviso]);

  function elegirArchivo(nuevo: File | undefined) {
    if (!nuevo) return;
    setArchivo(nuevo);
    setErrorArchivo(null);
    setErrorGeneral(null);
  }

  function alSeleccionar(evento: ChangeEvent<HTMLInputElement>) {
    elegirArchivo(evento.target.files?.[0]);
    evento.target.value = ''; // permite volver a elegir el mismo archivo
  }

  function alSoltar(evento: DragEvent<HTMLDivElement>) {
    evento.preventDefault();
    setArrastrando(false);
    if (!enviando) elegirArchivo(evento.dataTransfer.files?.[0]);
  }

  function limpiar() {
    setNombre('');
    setArchivo(null);
    setErrorNombre(null);
    setErrorArchivo(null);
    setErrorGeneral(null);
  }

  async function alEnviar(evento: FormEvent) {
    evento.preventDefault();
    setErrorGeneral(null);

    const nombreLimpio = nombre.trim();
    const faltaNombre = !nombreLimpio;
    setErrorNombre(faltaNombre ? 'Ingresa un nombre para el proyecto.' : null);
    setErrorArchivo(archivo ? null : 'Selecciona un plano PNG o JPG.');
    if (faltaNombre || !archivo) return;

    setEnviando(true);
    try {
      const creado = await crearProyecto(nombreLimpio, archivo);
      navegar(`/proyectos/${creado.project_id}`, { state: { nombre: nombreLimpio, archivo: archivo.name } });
    } catch (error) {
      if (esErrorApi(error) && (error.status === 413 || error.status === 422)) {
        if (/nombre/i.test(error.detail)) setErrorNombre(error.detail);
        else setErrorArchivo(error.detail);
      } else if (esErrorApi(error)) {
        setErrorGeneral(error.detail);
      } else {
        setErrorGeneral('Ocurrió un error inesperado al subir el plano.');
      }
      setEnviando(false);
    }
  }

  return (
    <section className="pagina">
      <p className="pagina__migas">Paso 1 de 3 · Cargar → Analizar → Revisar</p>
      <h1 className="pagina__titulo">Nueva cubicación</h1>
      <p className="pagina__bajada">
        Sube el plano eléctrico. El sistema detectará luminarias, enchufes e interruptores para que luego los
        revises.
      </p>

      <form className="carga" onSubmit={alEnviar} noValidate>
        <div className="carga__columnas">
          <div className="tarjeta carga__formulario">
            <div className="campo">
              <label className="campo__etiqueta" htmlFor="nombre-proyecto">
                Nombre del proyecto
              </label>
              <input
                id="nombre-proyecto"
                className={`campo__entrada ${errorNombre ? 'campo__entrada--error' : ''}`}
                type="text"
                placeholder="Ej.: Casa Lote 12"
                value={nombre}
                maxLength={120}
                disabled={enviando}
                aria-invalid={Boolean(errorNombre)}
                aria-describedby={errorNombre ? 'error-nombre' : undefined}
                onChange={(e) => {
                  setNombre(e.target.value);
                  setErrorNombre(null);
                }}
              />
              {errorNombre && (
                <p id="error-nombre" className="campo__error" role="alert">
                  {errorNombre}
                </p>
              )}
            </div>

            <div className="campo">
              <span className="campo__etiqueta" id="etiqueta-plano">
                Plano
              </span>
              <div
                className={`zona-arrastre ${arrastrando ? 'zona-arrastre--activa' : ''} ${
                  errorArchivo ? 'zona-arrastre--error' : ''
                }`}
                onDragOver={(e) => {
                  e.preventDefault();
                  if (!enviando) setArrastrando(true);
                }}
                onDragLeave={() => setArrastrando(false)}
                onDrop={alSoltar}
                aria-labelledby="etiqueta-plano"
              >
                <span className="zona-arrastre__icono" aria-hidden="true">
                  ⤒
                </span>
                <p className="zona-arrastre__titulo">Arrastra el plano aquí</p>
                <p className="zona-arrastre__o">o</p>
                <Boton variante="secundario" disabled={enviando} onClick={() => selectorRef.current?.click()}>
                  Seleccionar archivo
                </Boton>
                <p className="zona-arrastre__ayuda">En esta versión se admiten PNG y JPG/JPEG, máximo {MAX_UPLOAD_MB} MiB</p>
                <input
                  ref={selectorRef}
                  type="file"
                  accept=".png,.jpg,.jpeg"
                  hidden
                  data-testid="selector-archivo"
                  onChange={alSeleccionar}
                />
              </div>

              {archivo && (
                <div className={`archivo ${aviso ? 'archivo--aviso' : 'archivo--ok'}`}>
                  <span className="archivo__formato">{extensionDe(archivo.name)}</span>
                  <div className="archivo__datos">
                    <p className="archivo__nombre">{archivo.name}</p>
                    <p className="archivo__detalle">
                      {formatearTamano(archivo.size)} ·{' '}
                      {aviso ? `⚠ ${aviso} El servidor lo rechazará.` : '✓ Listo para subir'}
                    </p>
                  </div>
                  <button
                    type="button"
                    className="archivo__cambiar"
                    disabled={enviando}
                    onClick={() => selectorRef.current?.click()}
                  >
                    Cambiar
                  </button>
                </div>
              )}

              {errorArchivo && (
                <p className="campo__error" role="alert">
                  {errorArchivo}
                </p>
              )}
            </div>

            <div className="campo">
              <span className="campo__etiqueta">Método de análisis</span>
              <div className="metodo">
                <span className="metodo__radio" aria-hidden="true" />
                <div>
                  <p className="metodo__nombre">Reconocimiento de símbolos eléctricos</p>
                  <p className="metodo__detalle">
                    Detecta luminarias, enchufes e interruptores mediante el modelo ML seleccionado.
                  </p>
                </div>
              </div>
            </div>
          </div>

          <aside className="tarjeta carga__lateral">
            <h2 className="carga__subtitulo">Antes de subir</h2>
            {previa && <img className="carga__previa" src={previa} alt="Vista previa del plano seleccionado"
              onError={() => setPrevia(null)} />}
            <ul className="carga__reglas">
              <li>Formato: planta PNG o JPG/JPEG, sin leyendas ni tablas.</li>
              <li>Tamaño máximo: {MAX_UPLOAD_MB} MiB.</li>
              <li>Usa una imagen nítida y revisa las detecciones antes de utilizar las cantidades.</li>
            </ul>
            <Mensaje tipo="info">
              El archivo se guarda como copia temporal para analizarlo. El original nunca se modifica.
            </Mensaje>
          </aside>
        </div>

        {errorGeneral && (
          <Mensaje tipo="error" titulo="No se pudo subir el plano">
            {errorGeneral}
          </Mensaje>
        )}

        <div className="carga__acciones">
          <Boton variante="secundario" onClick={limpiar} disabled={enviando}>
            Cancelar
          </Boton>
          <Boton type="submit" cargando={enviando} textoCargando="Subiendo plano…">
            Subir plano →
          </Boton>
        </div>
      </form>
    </section>
  );
}
