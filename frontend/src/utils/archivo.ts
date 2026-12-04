import { EXTENSIONES_PERMITIDAS, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../constants/archivo';

/** Muestra el tamaño en B, KB o MB con coma decimal (formato chileno). */
export function formatearTamano(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toLocaleString('es-CL', { maximumFractionDigits: 1 })} KB`;
  return `${(kb / 1024).toLocaleString('es-CL', { maximumFractionDigits: 1 })} MB`;
}

/**
 * Revisión previa en el navegador: solo avisa antes de subir.
 * Usa el mismo orden que el backend (vacío, tamaño, extensión).
 * Devuelve el aviso o null si el archivo parece válido.
 */
export function revisarArchivo(archivo: File): string | null {
  if (archivo.size === 0) return 'El archivo está vacío.';
  if (archivo.size > MAX_UPLOAD_BYTES) {
    return `El archivo pesa ${formatearTamano(archivo.size)} y supera el máximo de ${MAX_UPLOAD_MB} MiB.`;
  }
  const nombre = archivo.name.toLowerCase();
  if (!EXTENSIONES_PERMITIDAS.some((ext) => nombre.endsWith(ext))) {
    return 'Formato no soportado. En esta versión se admiten PNG y JPG/JPEG.';
  }
  return null;
}

export function extensionDe(nombre: string): string {
  const punto = nombre.lastIndexOf('.');
  return punto >= 0 ? nombre.slice(punto + 1).toUpperCase() : '—';
}
