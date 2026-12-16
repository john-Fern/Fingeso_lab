/**
 * Conector REST con la API (LAB4: Frontend → ApiRest, JSON sobre HTTP).
 *
 * Las páginas no llaman a fetch directamente: usan este cliente.
 * Hay dos implementaciones del mismo contrato `ClienteApi` (como el patrón
 * Strategy del Detector en el backend): la real por HTTP y una simulada que
 * devuelve el JSON de ejemplo. Se elige con VITE_USE_MOCK.
 */

import { EXTENSIONES_PERMITIDAS, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../constants/archivo';
import type { ErrorApi, ProyectoCreado, ResultadoAnalisis } from '../types';
import { resultadoEjemplo } from './datosEjemplo';

export interface ClienteApi {
  crearProyecto(nombre: string, archivo: File): Promise<ProyectoCreado>;
  analizar(id: number): Promise<ResultadoAnalisis>;
  obtenerResultados(id: number): Promise<ResultadoAnalisis>;
}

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
  analizar(id) {
    return pedir<ResultadoAnalisis>(`/api/projects/${id}/analyze`, { method: 'POST' });
  },
  obtenerResultados(id) {
    return pedir<ResultadoAnalisis>(`/api/projects/${id}/results`, { method: 'GET' });
  },
};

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
    return resultadoEjemplo(id);
  },
  async obtenerResultados(id) {
    await esperar(300);
    return resultadoEjemplo(id);
  },
};

const cliente: ClienteApi = USE_MOCK ? clienteSimulado : clienteHttp;

export const urlImagen = (id: number) => `${API_URL}/api/projects/${id}/image`;
export const crearProyecto = (nombre: string, archivo: File) => cliente.crearProyecto(nombre, archivo);
export const analizar = (id: number) => cliente.analizar(id);
export const obtenerResultados = (id: number) => cliente.obtenerResultados(id);
