/**
 * Conector REST con la API (LAB4: Frontend → ApiRest, JSON sobre HTTP).
 *
 * Las páginas no llaman a fetch directamente: usan este cliente.
 * Hay dos implementaciones del mismo contrato `ClienteApi` (como el patrón
 * Strategy del Detector en el backend): la real por HTTP y una simulada que
 * devuelve el JSON de ejemplo. Se elige con VITE_USE_MOCK.
 */

import { EXTENSIONES_PERMITIDAS, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../constants/archivo';
import type {
  ArchivoDescargado, ErrorApi, EstadoCatalogo, ProyectoCreado, ResultadoAnalisis, ResumenHistorial, TipoSimbolo,
} from '../types';
import { nombreDesdeContentDisposition } from '../utils/descarga';
import { resultadoEjemplo, simularCatalogo, simularRevision } from './datosEjemplo';

export interface ClienteApi {
  crearProyecto(nombre: string, archivo: File): Promise<ProyectoCreado>;
  /** `descartar` confirma que se pierden las correcciones manuales (409 si hay y no se confirma). */
  analizar(id: number, descartar?: boolean): Promise<ResultadoAnalisis>;
  obtenerResultados(id: number): Promise<ResultadoAnalisis>;
  /** LAB6 · T06 a T11. Todas reciben la versión que se está viendo y devuelven la cubicación completa. */
  reclasificar(id: number, simbolo: number, tipo: TipoSimbolo, version: number): Promise<ResultadoAnalisis>;
  cambiarExclusion(id: number, simbolo: number, excluida: boolean, version: number): Promise<ResultadoAnalisis>;
  agregarSimbolo(id: number, tipo: TipoSimbolo, x: number, y: number, version: number): Promise<ResultadoAnalisis>;
  confirmar(id: number, version: number): Promise<ResultadoAnalisis>;
  cancelar(id: number, version: number): Promise<ResultadoAnalisis>;
  /** LAB6 · T12 a T15 (Persona 2): planilla, historial y catálogo. */
  descargarPlanilla(id: number): Promise<ArchivoDescargado>;
  obtenerHistorial(filtro: string): Promise<ResumenHistorial[]>;
  obtenerCatalogo(): Promise<EstadoCatalogo>;
  guardarCatalogo(habilitadas: TipoSimbolo[]): Promise<EstadoCatalogo>;
}

const ERROR_CONEXION: ErrorApi = {
  status: 0,
  detail: 'No se pudo conectar con el servidor. Revisa que la API esté en ejecución.',
};

export const API_URL = (import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8006').replace(/\/$/, '');
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';

/** Permite reconocer un ErrorApi en un catch. */
export function esErrorApi(error: unknown): error is ErrorApi {
  return (
    typeof error === 'object' &&
    error !== null &&
    'status' in error &&
    'detail' in error &&
    typeof (error as ErrorApi).detail === 'string'
  );
}

/** FastAPI responde {"detail": "..."}; en errores de validación propios, detail es una lista. */
async function leerDetalle(respuesta: Response): Promise<string> {
  try {
    const cuerpo = await respuesta.json();
    if (typeof cuerpo?.detail === 'string') return cuerpo.detail;
    if (Array.isArray(cuerpo?.detail) && cuerpo.detail[0]?.msg) return String(cuerpo.detail[0].msg);
  } catch {
    // La respuesta no era JSON.
  }
  return `Error ${respuesta.status} del servidor.`;
}

async function pedir<T>(ruta: string, opciones: RequestInit): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, opciones);
  } catch {
    const error: ErrorApi = {
      status: 0,
      detail: 'No se pudo conectar con el servidor. Revisa que la API esté en ejecución.',
    };
    throw error;
  }
  if (!respuesta.ok) {
    const error: ErrorApi = { status: respuesta.status, detail: await leerDetalle(respuesta) };
    throw error;
  }
  return (await respuesta.json()) as T;
}

const clienteHttp: ClienteApi = {
  crearProyecto(nombre, archivo) {
    const formulario = new FormData();
    formulario.append('name', nombre);
    formulario.append('file', archivo);
    // Sin Content-Type: el navegador arma el multipart con su boundary.
    return pedir<ProyectoCreado>('/api/projects', { method: 'POST', body: formulario });
  },
  analizar(id, descartar = false) {
    const consulta = descartar ? '?discard_changes=true' : '';
    return pedir<ResultadoAnalisis>(`/api/projects/${id}/analyze${consulta}`, { method: 'POST' });
  },
  obtenerResultados(id) {
    return pedir<ResultadoAnalisis>(`/api/projects/${id}/results`, { method: 'GET' });
  },
  reclasificar(id, simbolo, tipo, version) {
    return enviarJson('PATCH', `/api/projects/${id}/symbols/${simbolo}`, { type: tipo, version });
  },
  cambiarExclusion(id, simbolo, excluida, version) {
    return enviarJson('PATCH', `/api/projects/${id}/symbols/${simbolo}`, { excluded: excluida, version });
  },
  agregarSimbolo(id, tipo, x, y, version) {
    return enviarJson('POST', `/api/projects/${id}/symbols`, { type: tipo, x, y, version });
  },
  confirmar(id, version) {
    return enviarJson('POST', `/api/projects/${id}/confirm`, { version });
  },
  cancelar(id, version) {
    return enviarJson('POST', `/api/projects/${id}/cancel`, { version });
  },
  async descargarPlanilla(id) {
    let respuesta: Response;
    try {
      respuesta = await fetch(`${API_URL}/api/projects/${id}/export`, { method: 'GET' });
    } catch {
      throw ERROR_CONEXION;
    }
    if (!respuesta.ok) {
      const error: ErrorApi = { status: respuesta.status, detail: await leerDetalle(respuesta) };
      throw error;
    }
    const nombre = nombreDesdeContentDisposition(respuesta.headers.get('Content-Disposition'), `cubicacion-${id}.xlsx`);
    return { blob: await respuesta.blob(), nombre };
  },
  async obtenerHistorial(filtro) {
    const consulta = filtro.trim() ? `?q=${encodeURIComponent(filtro.trim())}` : '';
    const datos = await pedir<{ items: ResumenHistorial[] }>(`/api/history${consulta}`, { method: 'GET' });
    return datos.items;
  },
  obtenerCatalogo() {
    return pedir<EstadoCatalogo>('/api/catalog', { method: 'GET' });
  },
  guardarCatalogo(habilitadas) {
    return pedir<EstadoCatalogo>('/api/catalog', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: habilitadas }),
    });
  },
};

function enviarJson(metodo: 'POST' | 'PATCH', ruta: string, cuerpo: object): Promise<ResultadoAnalisis> {
  return pedir<ResultadoAnalisis>(ruta, {
    method: metodo,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cuerpo),
  });
}

const esperar = (ms: number) => new Promise((resolver) => setTimeout(resolver, ms));

/** Modo simulado: responde como la API, con las mismas reglas de error, pero sin backend. */
const clienteSimulado: ClienteApi = {
  async crearProyecto(_nombre, archivo) {
    await esperar(600);
    const nombreArchivo = archivo.name.toLowerCase();
    if (archivo.size === 0) throw { status: 422, detail: 'El archivo está vacío.' } satisfies ErrorApi;
    if (archivo.size > MAX_UPLOAD_BYTES) {
      throw { status: 413, detail: `El archivo supera el máximo de ${MAX_UPLOAD_MB} MiB.` } satisfies ErrorApi;
    }
    if (!EXTENSIONES_PERMITIDAS.some((ext) => nombreArchivo.endsWith(ext))) {
      throw { status: 422, detail: 'Formato no soportado. En esta versión se admiten PNG y JPG/JPEG.' } satisfies ErrorApi;
    }
    return { project_id: 1, status: 'uploaded' };
  },
  async analizar(id) {
    await esperar(800);
    return simularRevision.reiniciar(simularCatalogo.aplicar(resultadoEjemplo(id)));
  },
  async obtenerResultados(id) {
    await esperar(300);
    return simularRevision.actual(id) ?? resultadoEjemplo(id);
  },
  async reclasificar(id, simbolo, tipo) {
    await esperar(200);
    return simularRevision.aplicar(id, (s) => (s.id === simbolo ? { ...s, type: tipo } : s));
  },
  async cambiarExclusion(id, simbolo, excluida) {
    await esperar(200);
    return simularRevision.aplicar(id, (s) => (s.id === simbolo ? { ...s, excluded: excluida } : s));
  },
  async agregarSimbolo(id, tipo, x, y) {
    await esperar(200);
    return simularRevision.agregar(id, tipo, x, y);
  },
  async confirmar(id) {
    await esperar(300);
    return simularRevision.terminar(id, 'reviewed');
  },
  async cancelar(id) {
    await esperar(300);
    return simularRevision.terminar(id, 'cancelled');
  },
  async descargarPlanilla() {
    await esperar(200);
    throw {
      status: 501,
      detail: 'La planilla la genera la API. En el modo simulado no se descarga un archivo.',
    } satisfies ErrorApi;
  },
  async obtenerHistorial(filtro) {
    await esperar(300);
    return simularRevision.historial(filtro);
  },
  async obtenerCatalogo() {
    await esperar(200);
    return simularCatalogo.actual();
  },
  async guardarCatalogo(habilitadas) {
    await esperar(300);
    if (habilitadas.length === 0) {
      throw { status: 422, detail: 'Habilita al menos una categoría para poder analizar planos.' } satisfies ErrorApi;
    }
    return simularCatalogo.guardar(habilitadas);
  },
};

const cliente: ClienteApi = USE_MOCK ? clienteSimulado : clienteHttp;

export const urlImagen = (id: number) => `${API_URL}/api/projects/${id}/image`;
export const crearProyecto = (nombre: string, archivo: File) => cliente.crearProyecto(nombre, archivo);
export const analizar = (id: number, descartar = false) => cliente.analizar(id, descartar);
export const obtenerResultados = (id: number) => cliente.obtenerResultados(id);
export const reclasificar = (id: number, simbolo: number, tipo: TipoSimbolo, version: number) =>
  cliente.reclasificar(id, simbolo, tipo, version);
export const cambiarExclusion = (id: number, simbolo: number, excluida: boolean, version: number) =>
  cliente.cambiarExclusion(id, simbolo, excluida, version);
export const agregarSimbolo = (id: number, tipo: TipoSimbolo, x: number, y: number, version: number) =>
  cliente.agregarSimbolo(id, tipo, x, y, version);
export const confirmar = (id: number, version: number) => cliente.confirmar(id, version);
export const cancelar = (id: number, version: number) => cliente.cancelar(id, version);
export const descargarPlanilla = (id: number) => cliente.descargarPlanilla(id);
export const obtenerHistorial = (filtro = '') => cliente.obtenerHistorial(filtro);
export const obtenerCatalogo = () => cliente.obtenerCatalogo();
export const guardarCatalogo = (habilitadas: TipoSimbolo[]) => cliente.guardarCatalogo(habilitadas);
