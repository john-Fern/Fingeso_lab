import { NavLink } from 'react-router-dom';
import { USE_MOCK } from '../../services/api';

/**
 * Encabezado común (AppHeader del wireframe). Desde LAB6 · T14 y T15 se activan Historial
 * (Pantalla 04) y Catálogo de componentes (Pantalla 05), que en el LAB5 quedaron fuera de alcance.
 */
export function Encabezado() {
  return (
    <header className="encabezado">
      <NavLink to="/cargar" className="encabezado__marca">
        <span className="encabezado__logo" aria-hidden="true">
          ⚡
        </span>
        CubicaPlanos
      </NavLink>
      <nav className="encabezado__nav" aria-label="Navegación principal">
        <NavLink to="/cargar" className="encabezado__enlace">
          Nueva cubicación
        </NavLink>
        <NavLink to="/historial" className="encabezado__enlace">
          Historial
        </NavLink>
        <NavLink to="/catalogo" className="encabezado__enlace">
          Catálogo de componentes
        </NavLink>
      </nav>
      {USE_MOCK && <span className="encabezado__modo">Modo simulado</span>}
    </header>
  );
}
