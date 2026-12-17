import { useEffect, useId, useRef, type ReactNode } from 'react';

interface DialogoProps {
  titulo: string;
  children: ReactNode;
  /** Botones del pie; el primero recibe el foco al abrir. */
  acciones: ReactNode;
  alCerrar: () => void;
}

/**
 * LAB6 · T10. Diálogo de confirmación dentro de la página (no usa window.confirm).
 * Escape o clic fuera lo cierra sin cambiar datos: es la salida segura (recuperabilidad, LAB4).
 */
export function Dialogo({ titulo, children, acciones, alCerrar }: DialogoProps) {
  const id = useId();
  const caja = useRef<HTMLDivElement>(null);

  useEffect(() => {
    caja.current?.querySelector<HTMLButtonElement>('.dialogo__acciones button')?.focus();
    const alTeclear = (e: KeyboardEvent) => { if (e.key === 'Escape') alCerrar(); };
    document.addEventListener('keydown', alTeclear);
    return () => document.removeEventListener('keydown', alTeclear);
  }, [alCerrar]);

  return (
    <div className="dialogo__fondo" onMouseDown={(e) => { if (e.target === e.currentTarget) alCerrar(); }}>
      <div ref={caja} className="dialogo tarjeta" role="dialog" aria-modal="true" aria-labelledby={id}>
        <h2 id={id} className="dialogo__titulo">{titulo}</h2>
        <div className="dialogo__cuerpo">{children}</div>
        <div className="dialogo__acciones">{acciones}</div>
      </div>
    </div>
  );
}
