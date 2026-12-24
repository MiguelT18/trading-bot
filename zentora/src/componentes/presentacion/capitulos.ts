// Los capítulos del vídeo (public/vsl/zentora.mp4) y lo que se lee junto a cada uno. Si se regenera el vídeo, cambian
// los segundos.
export type Capitulo = {
  id: string;
  corto: string;
  desde: number;
  muestra: number; // El fotograma que se enseña, parado, al leer el capítulo.
  titulo: string;
  texto: string;
  puntos: string[];
};

export const DURACION = 67.36;

export const CAPITULOS: Capitulo[] = [
  {
    id: "mercados",
    corto: "Mercados",
    desde: 6.36,
    muestra: 8.5,
    titulo: "Tus mercados en la misma pantalla",
    texto: "Elige uno y míralo en vivo, de velas de un minuto a velas de un día.",
    puntos: [
      "12 mercados reales: divisas, metales, índices, Bitcoin y Ethereum",
      "45 índices sintéticos de Deriv",
      "Cada uno con su precio y cuánto ha cambiado hoy",
    ],
  },
  {
    id: "grafico",
    corto: "Gráfico",
    desde: 17.16,
    muestra: 19,
    titulo: "Zonas y tendencia, ya marcadas",
    texto: "Zentora señala lo que ya ocurrió, para que sepas dónde estás mirando.",
    puntos: [
      "Las zonas de liquidez más cercanas. No son puntos de entrada",
      "La tendencia de 1 hora y de 15 minutos",
      "Tus propias líneas y zonas, dibujadas encima",
    ],
  },
  {
    id: "nexa",
    corto: "Nexa",
    desde: 25.64,
    muestra: 29.5,
    titulo: "Pregunta a Nexa y mira cómo lo dibuja",
    texto: "Nexa es la guía de Zentora. Responde en español sencillo y señala en el gráfico cada cosa que dice.",
    puntos: [
      "Va paso a paso, y puedes volver atrás",
      "Las cifras las calcula Zentora, no el modelo de lenguaje",
      "Puedes escribirle o dictarle",
    ],
  },
  {
    id: "riesgo",
    corto: "Riesgo",
    desde: 34.76,
    muestra: 38,
    titulo: "Sabes lo que arriesgas antes de entrar",
    texto: "Arrastra tu entrada, tu stop y tu objetivo sobre el gráfico.",
    puntos: [
      "Cuánto pierdes y cuánto ganas, en dólares",
      "El spread y el swap de cada noche",
      "Con tu saldo, el lote que respeta tu límite",
    ],
  },
  {
    id: "movil",
    corto: "Móvil",
    desde: 44.56,
    muestra: 47,
    titulo: "El mismo análisis en tu teléfono",
    texto: "El gráfico ocupa la pantalla y el resto sube desde abajo cuando lo pides.",
    puntos: ["Los mismos mercados", "El chat y la ficha a un toque"],
  },
  {
    id: "limites",
    corto: "Límites",
    desde: 50.4,
    muestra: 55,
    titulo: "Lo que Zentora no hace",
    texto: "Mejor saberlo antes de pedir una cuenta.",
    puntos: [
      "No predice ni te dice cuándo entrar",
      "No abre ni cierra operaciones",
      "No ha demostrado dar ventaja en ninguna prueba",
    ],
  },
];
