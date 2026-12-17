import { Navigate, Route, Routes } from 'react-router-dom';
import { Encabezado } from './components/comunes';
import { PaginaAnalisis } from './pages/PaginaAnalisis';
import { PaginaCarga } from './pages/PaginaCarga';
import { PaginaCatalogo } from './pages/PaginaCatalogo';
import { PaginaHistorial } from './pages/PaginaHistorial';
import { PaginaNoEncontrada } from './pages/PaginaNoEncontrada';

export default function App() {
  return (
    <>
      <Encabezado />
      <main className="contenido">
        <Routes>
          <Route path="/" element={<Navigate to="/cargar" replace />} />
          <Route path="/cargar" element={<PaginaCarga />} />
          <Route path="/proyectos/:id" element={<PaginaAnalisis />} />
          <Route path="/historial" element={<PaginaHistorial />} />
          <Route path="/catalogo" element={<PaginaCatalogo />} />
          <Route path="*" element={<PaginaNoEncontrada />} />
        </Routes>
      </main>
    </>
  );
}
