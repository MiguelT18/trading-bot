// La puerta de la portada: cuándo se bloquea el desplazamiento y qué lo desbloquea (E7.46).
export const ESPERA_MS = 8000; // Sin avanzar este tiempo, el vídeo no puede retener a nadie.

export type Motivo = "fin" | "saltar" | "fallo" | "lento" | "enlace";

/** Con menos alto que esto, la portada no cabe entera y bloquearla dejaría el botón fuera de alcance. */
export const ALTO_MINIMO = 320;

type Entrada = { reducido: boolean; visto: boolean; ancla: string; usando?: boolean; alto?: number };

/** No se bloquea con menos movimiento, si ya se vio, al entrar a una sección, si quien visita ya se desplazó o está
 * en un campo (la app tardó en cargar) ni en una ventana demasiado baja. */
export const bloquea = ({ reducido, visto, ancla, usando = false, alto = ALTO_MINIMO }: Entrada) =>
  !reducido && !visto && !ancla && !usando && alto >= ALTO_MINIMO;

/** Solo cuenta como visto si se vio: un fallo o un atasco no dejan de bloquear la próxima vez. */
export const cuentaComoVisto = (motivo: Motivo) => motivo === "fin" || motivo === "saltar";

// Hasta que la app carga en el navegador pasan unos segundos: este guion, puesto en la cabecera, bloquea desde el
// principio con las mismas reglas, y suelta solo si la app no llega a tomar el relevo.
export const VISTO = "zentora-video-visto";
export const PREVIA =
  `try{if(location.pathname==="/"&&!location.hash&&innerHeight>=${ALTO_MINIMO}&&!matchMedia("(prefers-reduced-motion: reduce)").matches` +
  `&&!sessionStorage.getItem("${VISTO}")){document.documentElement.dataset.previa="";` +
  `setTimeout(function(){delete document.documentElement.dataset.previa},${ESPERA_MS * 2})}}catch(e){}`;

/** «Saltar» se activa cuando se ha visto más de la mitad. */
export const puedeSaltar = (segundo: number, duracion: number) => duracion > 0 && segundo > duracion / 2;

export function crearPuerta(alAbrir: (motivo: Motivo) => void, espera = ESPERA_MS) {
  let abierta = false;
  let reloj: ReturnType<typeof setTimeout> | undefined;
  const quieto = () => clearTimeout(reloj);
  return {
    /** El usuario paró el vídeo o la pestaña está oculta: no cuenta como atasco. */
    quieto,
    /** El vídeo avanza o debería avanzar: si deja de hacerlo, se abre. */
    esperar() {
      quieto();
      if (!abierta) reloj = setTimeout(() => this.abrir("lento"), espera);
    },
    abrir(motivo: Motivo) {
      if (abierta) return;
      abierta = true;
      quieto();
      alAbrir(motivo);
    },
  };
}
