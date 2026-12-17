/**
 * LAB6 · T15. Reglas de la Pantalla 05 sin React, para probarlas en Node (tests/exportacion.test.mjs).
 * Son las mismas del backend (ServicioCatalogo.validar_seleccion): al menos una categoría conocida.
 */
const CLAVES = ['luminaria', 'enchufe', 'interruptor'];

/** Válida si trae al menos una categoría y todas son del catálogo. */
export function seleccionValida(seleccion: readonly string[]): boolean {
  return seleccion.length > 0 && seleccion.every((clave) => CLAVES.includes(clave));
}

/** true si la selección en pantalla difiere de lo guardado (sin importar el orden ni repeticiones). */
export function cambiosCatalogo(guardadas: readonly string[], seleccion: readonly string[]): boolean {
  const a = new Set(guardadas);
  const b = new Set(seleccion);
  return a.size !== b.size || [...a].some((clave) => !b.has(clave));
}
