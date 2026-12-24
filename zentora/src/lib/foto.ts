// La foto de perfil se recorta y reduce en el navegador: a Nexa solo llega un JPEG cuadrado y pequeño.

export const LADO = 192; // Píxeles: el doble de lo más grande que se enseña.
export const MAXIMO = 30_000; // Caracteres; el mismo tope que nexa/cuenta/foto.py.

/** El cuadrado centrado más grande que cabe en la imagen. */
export function recorte(ancho: number, alto: number) {
  const lado = Math.min(ancho, alto);
  return { x: (ancho - lado) / 2, y: (alto - lado) / 2, lado };
}

export async function preparar(archivo: File): Promise<string> {
  // `from-image` respeta el giro que guarda la cámara del móvil.
  const imagen = await createImageBitmap(archivo, { imageOrientation: "from-image" }).catch(() => {
    throw new Error("Ese archivo no es una imagen que se pueda abrir.");
  });
  const lienzo = document.createElement("canvas");
  lienzo.width = lienzo.height = LADO;
  const pintor = lienzo.getContext("2d")!;
  pintor.fillStyle = "#fff"; // Un PNG transparente saldría negro en JPEG.
  pintor.fillRect(0, 0, LADO, LADO);
  const { x, y, lado } = recorte(imagen.width, imagen.height);
  pintor.drawImage(imagen, x, y, lado, lado, 0, 0, LADO, LADO);
  imagen.close();
  for (const calidad of [0.85, 0.7, 0.5]) {
    const foto = lienzo.toDataURL("image/jpeg", calidad);
    if (foto.length <= MAXIMO) return foto;
  }
  throw new Error("No se pudo reducir esa imagen. Prueba con otra.");
}
