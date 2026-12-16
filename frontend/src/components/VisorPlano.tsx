import { useEffect, useRef, useState } from 'react';
import { CATEGORIAS, ORDEN_CATEGORIAS } from '../constants/categorias';
import { urlImagen } from '../services/api';
import type { Simbolo } from '../types';
import { encuadre, type Medidas, type Punto } from '../utils/visor';
import { Boton, Mensaje } from './comunes';
import { EtiquetaCategoria } from './TablaResultados';
import './VisorPlano.css';

interface Props {
  projectId: number;
  simbolos: Simbolo[];
  seleccionado: Simbolo | null;
  alCambiarDisponibilidad: (disponible: boolean) => void;
}

export function VisorPlano({ projectId, simbolos, seleccionado, alCambiarDisponibilidad }: Props) {
  const visor = useRef<HTMLDivElement>(null);
  const inicio = useRef<Punto | null>(null);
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
      <div ref={visor} className="visor__area" data-ampliado={zoom > 1}
        tabIndex={0} role="group" aria-label="Plano. Al ampliar, arrastra o usa las flechas para desplazarte."
        onKeyDown={e => {
          if (zoom === 1 || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) return;
          e.preventDefault();
          desplazar(e.key === 'ArrowLeft' ? 48 : e.key === 'ArrowRight' ? -48 : 0,
            e.key === 'ArrowUp' ? 48 : e.key === 'ArrowDown' ? -48 : 0);
        }}
        onPointerDown={e => {
          if (zoom === 1 || !e.isPrimary || e.button !== 0) return;
          inicio.current = { x: e.clientX, y: e.clientY };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={e => {
          if (!inicio.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
          desplazar(e.clientX - inicio.current.x, e.clientY - inicio.current.y);
          inicio.current = { x: e.clientX, y: e.clientY };
        }}
        onLostPointerCapture={() => { inicio.current = null; }}>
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
                  {simbolos.map(({ id, type, x, y }) => x !== null && y !== null && (
                    <g key={id} data-id={id} transform={`translate(${x} ${y}) scale(${1 / vista.escala})`}>
                      <circle r="11" stroke="white" strokeWidth="5" />
                      <circle r="11" stroke={CATEGORIAS[type].color} strokeWidth="3" />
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
        {simbolos.length > 0 ? (
          <>
            {ORDEN_CATEGORIAS.map(tipo => <EtiquetaCategoria key={tipo} type={tipo} />)}
            <label><input type="checkbox" checked={mostrar} onChange={e => setMostrar(e.target.checked)} /> Marcadores</label>
          </>
        ) : <p>Acerca el plano y arrastra para desplazarte.</p>}
      </div>}
    </section>
  );
}
