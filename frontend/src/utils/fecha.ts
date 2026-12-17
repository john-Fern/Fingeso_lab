/**
 * Fecha ISO de la API en formato local de Chile, por ejemplo «17-12-2026, 3:30 p. m.». Vacío si no
 * hay fecha. La usan la Pantalla 03 (fecha de confirmación) y la Pantalla 04 (historial).
 */
export function formatearFecha(iso: string | null | undefined): string {
  if (!iso) return '';
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return '';
  return fecha.toLocaleString('es-CL', { dateStyle: 'medium', timeStyle: 'short' });
}
