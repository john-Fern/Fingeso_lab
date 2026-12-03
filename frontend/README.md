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
| `src/constants/` | Categorías (letra y color L, E, I) y reglas del archivo |
| `src/pages/` | Una página por pantalla del wireframe |

## Rutas

| Ruta | Página | Pantalla del wireframe |
| --- | --- | --- |
| `/cargar` | `PaginaCarga` | 01 · Cargar plano |
| `/proyectos/:id` | `PaginaAnalisis` | 02 · Análisis y revisión |
