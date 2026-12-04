import { Navigate, Route, Routes } from 'react-router-dom';
import { Encabezado } from './components/comunes';
import { PaginaAnalisis } from './pages/PaginaAnalisis';
import { PaginaCarga } from './pages/PaginaCarga';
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
          <Route path="*" element={<PaginaNoEncontrada />} />
        </Routes>
      </main>
    </>
  );
}
