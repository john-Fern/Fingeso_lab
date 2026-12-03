import type { ButtonHTMLAttributes } from 'react';

interface BotonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: 'primario' | 'secundario' | 'peligro';
  /** Mientras es true el botón queda desactivado y muestra `textoCargando`. */
  cargando?: boolean;
  textoCargando?: string;
}

/** Botón común: el mismo estilo y el mismo estado "cargando" en las tres funcionalidades. */
export function Boton({
  variante = 'primario',
  cargando = false,
  textoCargando = 'Procesando…',
  disabled,
  children,
  className = '',
  type = 'button',
  ...resto
}: BotonProps) {
  return (
    <button
      type={type}
      className={`boton boton--${variante} ${className}`.trim()}
      disabled={disabled || cargando}
      aria-busy={cargando}
      {...resto}
    >
      {cargando && <span className="boton__spinner" aria-hidden="true" />}
      {cargando ? textoCargando : children}
    </button>
  );
}
