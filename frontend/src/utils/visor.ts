export type Punto = { x: number; y: number };
export type Medidas = { ancho: number; alto: number };

// RF-03. Una sola transformación para la imagen y los centros en píxeles originales.
export function encuadre(area: Medidas, imagen: Medidas, zoom: number, centro: Punto | null) {
  const escala = zoom * Math.min(
    Math.max(1, area.ancho - 32) / imagen.ancho,
    Math.max(1, area.alto - 32) / imagen.alto,
  );
  const x = centro?.x ?? imagen.ancho / 2;
  const y = centro?.y ?? imagen.alto / 2;
  const left = area.ancho / 2 - x * escala;
  const top = area.alto / 2 - y * escala;
  return {
    escala,
    estilo: { left, top, width: imagen.ancho * escala, height: imagen.alto * escala },
    aOriginal: (px: number, py: number) => ({
      x: Math.max(0, Math.min(imagen.ancho, (px - left) / escala)),
      y: Math.max(0, Math.min(imagen.alto, (py - top) / escala)),
    }),
  };
}
