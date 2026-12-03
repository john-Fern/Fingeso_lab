import { NavLink } from 'react-router-dom';
import { USE_MOCK } from '../../services/api';

/**
 * Encabezado común (AppHeader del wireframe). Historial y Catálogo aparecen
 * desactivados porque quedan fuera del alcance del LAB5.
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
        <span className="encabezado__enlace encabezado__enlace--inactivo" title="Fuera del alcance del LAB5">
          Historial
        </span>
        <span className="encabezado__enlace encabezado__enlace--inactivo" title="Fuera del alcance del LAB5">
          Catálogo de componentes
        </span>
      </nav>
      {USE_MOCK && <span className="encabezado__modo">Modo simulado</span>}
    </header>
  );
}
