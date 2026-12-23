// Las cuentas del panel: rendimiento, días en ganancia y en pérdida y reparto por mercado, sobre lo apuntado.
import type { Guardada } from "./cuenta";

export type Cerrada = { id: string; momento: Date; dia: string; mercado: string; r: number; usd: number };
export type Grupo = { nombre: string; operaciones: number; r: number; usd: number };

export const PERIODOS = [
  { valor: "30", texto: "30 días" },
  { valor: "90", texto: "90 días" },
  { valor: "todo", texto: "Todo" },
] as const;
export type Periodo = (typeof PERIODOS)[number]["valor"];

const dos = (n: number) => String(n).padStart(2, "0");
/** El día en la hora del equipo de quien mira: es el día que recuerda haber operado. */
export const claveDia = (fecha: Date) => `${fecha.getFullYear()}-${dos(fecha.getMonth() + 1)}-${dos(fecha.getDate())}`;

/** Las cerradas, de la más antigua a la más reciente. El día es el del cierre; el importe, R por lo arriesgado. */
export function cerradas(operaciones: Guardada[]): Cerrada[] {
  return operaciones
    .filter((o) => o.resultado_r !== null)
    .map((o) => {
      const momento = new Date(o.cerrada ?? o.creada);
      const r = Number(o.resultado_r);
      return { id: o.id, momento, dia: claveDia(momento), mercado: o.mercado, r, usd: r * Number(o.perdida_usd) };
    })
    .sort((a, b) => a.momento.getTime() - b.momento.getTime());
}

export function delPeriodo(lista: Cerrada[], periodo: Periodo, ahora = new Date()): Cerrada[] {
  if (periodo === "todo") return lista;
  const desde = new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate() - Number(periodo) + 1);
  return lista.filter((o) => o.momento >= desde);
}

const suma = (valores: number[]) => valores.reduce((total, v) => total + v, 0);

export function agrupar(lista: Cerrada[], clave: (o: Cerrada) => string): Grupo[] {
  const grupos = new Map<string, Grupo>();
  for (const o of lista) {
    const nombre = clave(o);
    const grupo = grupos.get(nombre) ?? { nombre, operaciones: 0, r: 0, usd: 0 };
    grupo.operaciones += 1;
    grupo.r += o.r;
    grupo.usd += o.usd;
    grupos.set(nombre, grupo);
  }
  return [...grupos.values()];
}

export function resumir(lista: Cerrada[]) {
  const ganadas = lista.filter((o) => o.r > 0).map((o) => o.r);
  const perdidas = lista.filter((o) => o.r < 0).map((o) => -o.r);
  const dias = agrupar(lista, (o) => o.dia);
  let acumulado = 0;
  let maximo = 0;
  let caida = 0; // La mayor bajada desde un máximo de la curva, en R.
  const curva = lista.map((o, i) => {
    acumulado += o.r;
    maximo = Math.max(maximo, acumulado);
    caida = Math.max(caida, maximo - acumulado);
    return { numero: i + 1, dia: o.dia, mercado: o.mercado, r: o.r, acumulado };
  });
  const ordenados = [...dias].sort((a, b) => a.r - b.r);
  return {
    operaciones: lista.length,
    total_r: suma(lista.map((o) => o.r)),
    total_usd: suma(lista.map((o) => o.usd)),
    aciertos_pct: lista.length ? (100 * ganadas.length) / lista.length : null,
    media_r: lista.length ? suma(lista.map((o) => o.r)) / lista.length : null,
    ganancia_media_r: ganadas.length ? suma(ganadas) / ganadas.length : null,
    perdida_media_r: perdidas.length ? suma(perdidas) / perdidas.length : null,
    /** Lo ganado por cada 1 perdido. Sin pérdidas no se puede calcular. */
    factor: perdidas.length ? suma(ganadas) / suma(perdidas) : null,
    caida_r: caida,
    curva,
    dias,
    dias_verdes: dias.filter((d) => d.r > 0).length,
    dias_rojos: dias.filter((d) => d.r < 0).length,
    mejor_dia: ordenados.at(-1)?.r! > 0 ? ordenados.at(-1)! : null,
    peor_dia: ordenados[0]?.r! < 0 ? ordenados[0] : null,
  };
}

export type CeldaDia = { clave: string; numero: number; grupo: Grupo | null } | null;

/** El mes en semanas de lunes a domingo; null son los huecos de otros meses. */
export function calendario(dias: Grupo[], año: number, mes: number): CeldaDia[][] {
  const porDia = new Map(dias.map((d) => [d.nombre, d]));
  const huecos = (new Date(año, mes, 1).getDay() + 6) % 7;
  const celdas: CeldaDia[] = Array<CeldaDia>(huecos).fill(null);
  for (let numero = 1; numero <= new Date(año, mes + 1, 0).getDate(); numero++) {
    const clave = claveDia(new Date(año, mes, numero));
    celdas.push({ clave, numero, grupo: porDia.get(clave) ?? null });
  }
  while (celdas.length % 7) celdas.push(null);
  return Array.from({ length: celdas.length / 7 }, (_, i) => celdas.slice(i * 7, i * 7 + 7));
}
