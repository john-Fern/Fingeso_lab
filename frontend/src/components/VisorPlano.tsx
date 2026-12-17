import { useEffect, useRef, useState } from 'react';
import { CATEGORIAS, ORDEN_CATEGORIAS } from '../constants/categorias';
import { urlImagen } from '../services/api';
import type { Simbolo, TipoSimbolo } from '../types';
import { encuadre, puntoEnPlano, type Medidas, type Punto } from '../utils/visor';
import { Boton, Mensaje } from './comunes';
import { EtiquetaCategoria } from './TablaResultados';
import './VisorPlano.css';

/** LAB6 · T08. Modo «Agregar faltante»: el clic en el plano entrega el punto en píxeles originales. */
export interface ModoAgregar {
  tipo: TipoSimbolo;
  alElegir: (punto: Punto) => void;
}

interface Props {
  projectId: number;
  simbolos: Simbolo[];
  seleccionado: Simbolo | null;
  alCambiarDisponibilidad: (disponible: boolean) => void;
  agregar?: ModoAgregar | null;
}

export function VisorPlano({ projectId, simbolos, seleccionado, alCambiarDisponibilidad, agregar }: Props) {
  const visor = useRef<HTMLDivElement>(null);
  const inicio = useRef<Punto | null>(null);
  const arrastro = useRef(false);
  const [area, setArea] = useState<Medidas>({ ancho: 0, alto: 0 });
  const [imagen, setImagen] = useState<Medidas | null>(null);
  const [error, setError] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [centro, setCentro] = useState<Punto | null>(null);
  const [mostrar, setMostrar] = useState(true);

  useEffect(() => {
    const observador = new ResizeObserver(([entrada]) => {
      setArea({ ancho: entrada.contentRect.width, alto: entrada.contentRect.height });
    });
    observador.observe(visor.current!);
    return () => observador.disconnect();
  }, []);

  useEffect(() => {
    if (seleccionado && seleccionado.x !== null && seleccionado.y !== null) {
      setMostrar(true);
      setCentro({ x: seleccionado.x, y: seleccionado.y });
      setZoom(actual => Math.max(2, actual));
      visor.current?.scrollIntoView({ block: 'nearest' });
    }
  }, [seleccionado]);

  const vista = imagen && encuadre(area, imagen, zoom, centro);
  function ampliar(nivel: number) {
    if (nivel === 1) setCentro(null);
    setZoom(nivel);
  }
  function desplazar(dx: number, dy: number) {
    if (!vista || zoom === 1) return;
    setCentro(vista.aOriginal(area.ancho / 2 - dx, area.alto / 2 - dy));
  }

  /** T08. Convierte el clic a píxeles del plano original con la misma transformación de los marcadores. */
  function elegirPunto(clientX: number, clientY: number) {
    if (!agregar || !vista || !imagen || !visor.current) return;
    const caja = visor.current.getBoundingClientRect();
    const punto = puntoEnPlano(vista, imagen, clientX - caja.left - visor.current.clientLeft,
      clientY - caja.top - visor.current.clientTop);
    if (punto) agregar.alElegir(punto); // fuera del plano: se ignora
  }

  return (
    <section className="tarjeta visor" aria-label="Visor del plano">
      <div className="visor__barra">
        <h2>Plano {imagen && <small>{imagen.ancho} × {imagen.alto} px</small>}</h2>
        <div className="visor__zoom">
          <Boton variante="secundario" aria-label="Alejar" onClick={() => ampliar(zoom / 2)} disabled={zoom === 1}>−</Boton>
          <output>{zoom}×</output>
          <Boton variante="secundario" aria-label="Acercar" disabled={!imagen || zoom >= 16} onClick={() => ampliar(zoom * 2)}>+</Boton>
          <Boton variante="secundario" disabled={!imagen} onClick={() => ampliar(1)}>Ajustar</Boton>
        </div>
      </div>
      <div ref={visor} className="visor__area" data-ampliado={zoom > 1} data-agregando={Boolean(agregar)}
        tabIndex={0} role="group" aria-label="Plano. Al ampliar, arrastra o usa las flechas para desplazarte."
        onKeyDown={e => {
          if (zoom === 1 || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) return;
          e.preventDefault();
          desplazar(e.key === 'ArrowLeft' ? 48 : e.key === 'ArrowRight' ? -48 : 0,
            e.key === 'ArrowUp' ? 48 : e.key === 'ArrowDown' ? -48 : 0);
        }}
        onPointerDown={e => {
          arrastro.current = false;
          if (zoom === 1 || !e.isPrimary || e.button !== 0) return;
          inicio.current = { x: e.clientX, y: e.clientY };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={e => {
          if (!inicio.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
          const dx = e.clientX - inicio.current.x, dy = e.clientY - inicio.current.y;
          if (Math.abs(dx) + Math.abs(dy) > 0) arrastro.current = true;
          desplazar(dx, dy);
          inicio.current = { x: e.clientX, y: e.clientY };
        }}
        onLostPointerCapture={() => { inicio.current = null; }}
        onClick={e => {
          // Un arrastre para desplazar el plano no cuenta como clic para agregar.
          if (arrastro.current) { arrastro.current = false; return; }
          elegirPunto(e.clientX, e.clientY);
        }}>
        {error ? (
          <Mensaje tipo="error" titulo="Plano no disponible">
            Comprueba la conexión o carga el archivo nuevamente.
            <Boton variante="secundario" onClick={() => setError(false)}>Reintentar</Boton>
          </Mensaje>
        ) : (
          <>
            {!imagen && <p role="status">Cargando plano…</p>}
            <div className="visor__plano" style={vista?.estilo ?? { visibility: 'hidden' }}>
              <img crossOrigin="anonymous" src={urlImagen(projectId)} alt="Plano eléctrico original" draggable={false}
                onLoad={({ currentTarget }) => {
                  setImagen({ ancho: currentTarget.naturalWidth, alto: currentTarget.naturalHeight });
                  alCambiarDisponibilidad(true);
                }}
                onError={() => { setError(true); setImagen(null); alCambiarDisponibilidad(false); }} />
              {imagen && vista && mostrar && simbolos.length > 0 && (
                <svg viewBox={`0 0 ${imagen.ancho} ${imagen.alto}`} aria-hidden="true" fill="none">
                  {simbolos.map(({ id, type, x, y, origin, excluded }) => x !== null && y !== null && (
                    <g key={id} data-id={id} data-origen={origin ?? 'auto'} data-excluida={excluded ? 'true' : undefined}
                      opacity={excluded ? 0.55 : 1}
                      transform={`translate(${x} ${y}) scale(${1 / vista.escala})`}>
                      {/* Manual = cuadrado; excluida = gris y punteada. El color sigue siendo la categoría. */}
                      {origin === 'manual' ? (
                        <>
                          <rect x="-10" y="-10" width="20" height="20" rx="3" stroke="white" strokeWidth="5" />
                          <rect x="-10" y="-10" width="20" height="20" rx="3" stroke={CATEGORIAS[type].color} strokeWidth="3" />
                        </>
                      ) : (
                        <>
                          <circle r="11" stroke="white" strokeWidth="5" />
                          <circle r="11" stroke={excluded ? '#6b7280' : CATEGORIAS[type].color} strokeWidth="3"
                            strokeDasharray={excluded ? '4 3' : undefined} />
                        </>
                      )}
                      {id === seleccionado?.id && (
                        <>
                          <circle r="17" stroke="currentColor" strokeWidth="2" />
                          <text y="-24" textAnchor="middle" fill="currentColor" stroke="white" strokeWidth="4"
                            paintOrder="stroke" fontSize="15" fontWeight="700">#{id}</text>
                        </>
                      )}
                    </g>
                  ))}
                </svg>
              )}
            </div>
          </>
        )}
      </div>
      {imagen && <div className="visor__pie">
        {agregar ? (
          <p className="visor__ayuda" role="status">
            Haz clic en el plano donde está el símbolo de tipo <EtiquetaCategoria type={agregar.tipo} /> que falta.
          </p>
        ) : simbolos.length > 0 ? (
          <>
            {ORDEN_CATEGORIAS.map(tipo => <EtiquetaCategoria key={tipo} type={tipo} />)}
            <label><input type="checkbox" checked={mostrar} onChange={e => setMostrar(e.target.checked)} /> Marcadores</label>
          </>
        ) : <p>Acerca el plano y arrastra para desplazarte.</p>}
      </div>}
    </section>
  );
}
