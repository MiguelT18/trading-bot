// Dónde se pone una ayuda flotante: donde quepa entera, sin salirse de la pantalla (E7.32).
type Caja = { top: number; bottom: number; left: number; width: number };
type Tamano = { ancho: number; alto: number };

export function situar(boton: Caja, texto: Tamano, ventana: Tamano, margen = 8, separacion = 4) {
  const dentro = (valor: number, maximo: number) => Math.max(margen, Math.min(valor, maximo - margen));
  const debajo = boton.bottom + separacion;
  const encima = boton.top - separacion - texto.alto;
  const cabeDebajo = debajo + texto.alto <= ventana.alto - margen;
  // Si no cabe en ningún lado, el que tenga más sitio; `dentro` la mantiene a la vista.
  const abajo = cabeDebajo || (encima < margen && ventana.alto - boton.bottom >= boton.top);
  return {
    x: dentro(boton.left + boton.width / 2 - texto.ancho / 2, ventana.ancho - texto.ancho),
    y: dentro(abajo ? debajo : encima, ventana.alto - texto.alto),
  };
}
