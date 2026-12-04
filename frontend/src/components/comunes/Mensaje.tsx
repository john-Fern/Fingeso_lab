import type { ReactNode } from 'react';

export type TipoMensaje = 'info' | 'error' | 'vacio' | 'exito';

interface MensajeProps {
  tipo?: TipoMensaje;
  titulo?: string;
  children?: ReactNode;
  /** Acciones de recuperación, por ejemplo Reintentar o Cargar otro plano. */
  acciones?: ReactNode;
}

const ICONOS: Record<TipoMensaje, string> = { info: 'ⓘ', error: '!', vacio: '○', exito: '✓' };

/** Mensaje común de información, error, vacío o éxito. */
export function Mensaje({ tipo = 'info', titulo, children, acciones }: MensajeProps) {
  return (
    <div className={`mensaje mensaje--${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>
      <span className="mensaje__icono" aria-hidden="true">
        {ICONOS[tipo]}
      </span>
      <div className="mensaje__cuerpo">
        {titulo && <p className="mensaje__titulo">{titulo}</p>}
        {children && <div className="mensaje__texto">{children}</div>}
        {acciones && <div className="mensaje__acciones">{acciones}</div>}
      </div>
    </div>
  );
}
