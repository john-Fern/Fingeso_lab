# Frontend · CubicaPlanos

SPA en React + TypeScript + Vite (componente Frontend del LAB4).

## Ejecutar

```bash
cd frontend
cp .env.example .env      # VITE_API_URL y VITE_USE_MOCK
npm install
npm run dev               # http://localhost:5173
```

Con `VITE_USE_MOCK=true` la app funciona sin backend y responde con el JSON de ejemplo
(`src/services/datosEjemplo.ts`). Para la demo debe quedar en `false`.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `src/types/` | Tipos del contrato REST (`Simbolo`, `ResultadoAnalisis`, `ErrorApi`, …) |
| `src/services/api.ts` | Conector REST: `crearProyecto`, `analizar`, `obtenerResultados` |
| `src/components/comunes/` | Botón con estado cargando, mensaje (info, error, vacío, éxito) y encabezado |
| `src/components/TablaResultados.tsx` | Cantidades por categoría: las tres siempre visibles, también con 0, y el total (P2-05) |
| `src/components/ListaSimbolos.tsx` | Símbolos con ID, tipo y coordenadas; "—" si x o y vienen nulas (P2-05) |
| `src/constants/` | Categorías (letra y color L, E, I), nombres de los estados del wireframe y reglas del archivo |
| `src/pages/` | Una página por pantalla del wireframe |

## Rutas

| Ruta | Página | Pantalla del wireframe |
| --- | --- | --- |
| `/cargar` | `PaginaCarga` | 01 · Cargar plano |
| `/proyectos/:id` | `PaginaAnalisis` | 02 · Análisis y revisión |

En la Pantalla 02, `GET /results` responde 409 mientras el plano no se ha analizado o si el último
análisis falló; la página lo muestra como estado «Pendiente de análisis» o «Fallida» (con el motivo),
no como error.
