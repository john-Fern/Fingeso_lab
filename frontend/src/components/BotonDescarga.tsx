import { useRef, useState } from 'react';
import { Boton } from './comunes';
import { descargarPlanilla, esErrorApi } from '../services/api';
import { guardarArchivo } from '../utils/descarga';

interface BotonDescargaProps {
  projectId: number;
  /** Texto del botón; en el historial se usa uno más corto. */
  texto?: string;
  variante?: 'primario' | 'secundario';
  /** Nombre accesible cuando hay varios botones iguales (una fila por proyecto). */
  etiqueta?: string;
}

/**
 * LAB6 · T13 y T14 (Persona 2). Descarga la planilla XLSX de una cubicación revisada (RF-12).
 * La usan la Pantalla 03 (cubicación revisada) y la Pantalla 04 (historial, reexportar).
 * Si falla, muestra el motivo junto al botón y se puede reintentar: descargar no cambia nada.
 */
export function BotonDescarga({ projectId, texto = 'Descargar planilla (XLSX)', variante = 'primario', etiqueta }: BotonDescargaProps) {
  const [descargando, setDescargando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const activa = useRef(false);

  async function descargar() {
    if (activa.current) return; // evita dos descargas por doble clic
    activa.current = true;
    setDescargando(true);
    setError(null);
    try {
      const { blob, nombre } = await descargarPlanilla(projectId);
      guardarArchivo(blob, nombre);
    } catch (causa) {
      setError(esErrorApi(causa) ? causa.detail : 'No se pudo descargar la planilla.');
    } finally {
      activa.current = false;
      setDescargando(false);
    }
  }

  return (
    <span className="descarga">
      <Boton variante={variante} onClick={descargar} cargando={descargando} textoCargando="Preparando planilla…"
        aria-label={etiqueta}>
        {texto}
      </Boton>
      {error && <span className="descarga__error" role="alert">{error}</span>}
    </span>
  );
}
