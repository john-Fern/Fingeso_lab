import { Link } from 'react-router-dom';
import { Mensaje } from '../components/comunes';

export function PaginaNoEncontrada() {
  return (
    <section className="pagina">
      <Mensaje tipo="vacio" titulo="Página no encontrada" acciones={<Link to="/cargar">Ir a Nueva cubicación</Link>}>
        La dirección no corresponde a ninguna pantalla.
      </Mensaje>
    </section>
  );
}
