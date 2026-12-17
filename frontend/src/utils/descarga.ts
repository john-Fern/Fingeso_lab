/**
 * LAB6 · T13. Utilidades de la descarga de la planilla XLSX.
 *
 * `nombreDesdeContentDisposition` es una función pura (se prueba en Node con
 * tests/exportacion.test.mjs). `guardarArchivo` usa el DOM para que el navegador guarde el blob.
 */

/** Nombre seguro: sin carpetas ni caracteres que Windows no admite. */
function limpiar(nombre: string): string {
  const base = nombre.split(/[\\/]/).pop() ?? '';
  return base.replace(/[<>:"|?*\u0000-\u001f]/g, '').trim();
}

/**
 * Lee el nombre del archivo del encabezado Content-Disposition. Acepta `filename="…"`,
 * `filename=…` y `filename*=UTF-8''…` (este último tiene prioridad, como indica la RFC 6266).
 * Si no hay un nombre utilizable, devuelve `respaldo`.
 */
export function nombreDesdeContentDisposition(valor: string | null | undefined, respaldo: string): string {
  if (!valor) return respaldo;
  const extendido = /filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)/.exec(valor);
  if (extendido) {
    try {
      const nombre = limpiar(decodeURIComponent(extendido[1].trim().replace(/^"|"$/g, '')));
      if (nombre) return nombre;
    } catch {
      // Codificación inválida: se intenta con filename.
    }
  }
  const simple = /filename\s*=\s*("([^"]*)"|[^;]+)/.exec(valor);
  const nombre = simple ? limpiar((simple[2] ?? simple[1]).trim()) : '';
  return nombre || respaldo;
}

/** Entrega el archivo al navegador como una descarga normal. */
export function guardarArchivo(blob: Blob, nombre: string): void {
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement('a');
  enlace.href = url;
  enlace.download = nombre;
  enlace.rel = 'noopener';
  document.body.append(enlace);
  enlace.click();
  enlace.remove();
  // Se libera después de que el navegador tomó el archivo.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
