/**
 * Reglas del archivo que el navegador usa solo para avisar antes de subir.
 * La validación que manda es la del backend (ServicioPlanos).
 */
export const EXTENSIONES_PERMITIDAS = ['.png', '.jpg', '.jpeg'];

/** Límite L en MiB; debe coincidir con MAX_UPLOAD_MB del backend. */
export const MAX_UPLOAD_MB = 10;
export const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;
