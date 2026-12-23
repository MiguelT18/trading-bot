// Dónde cae una hora en el eje, también entre velas o fuera de ellas.
import type { IChartApiBase, Time } from "lightweight-charts";

import { indiceDeHora } from "@/lib/trazos";

// La librería solo sitúa posiciones enteras: entre dos velas se interpola.
export function xDeHora(grafico: IChartApiBase<Time>, horas: readonly number[], hora: number) {
  const indice = indiceDeHora(horas, hora);
  const suelo = Math.floor(indice);
  const izquierda = grafico.timeScale().logicalToCoordinate(suelo as never);
  const derecha = grafico.timeScale().logicalToCoordinate((suelo + 1) as never);
  return izquierda === null || derecha === null ? null : izquierda + (indice - suelo) * (derecha - izquierda);
}
