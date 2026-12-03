import { useParams } from 'react-router-dom';

/**
 * Pantalla 02 · Análisis y revisión.
 * La tabla y el listado son de P2-05 (Boris) y el botón Analizar de P3-05 (Bryan).
 */
export function PaginaAnalisis() {
  const { id } = useParams();
  return (
    <section className="pagina">
      <p className="pagina__migas">Nueva cubicación › Análisis y revisión</p>
      <h1 className="pagina__titulo">Proyecto #{id}</h1>
    </section>
  );
}
