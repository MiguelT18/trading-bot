// El borde de neón: dos luces que recorren el contorno; en el vídeo, además, el contorno que se enciende entero.
import css from "./inicio.module.css";

const COLORES = ["var(--acento)", "var(--jade)"];

export default function Neon({ video = false }: { video?: boolean }) {
  return (
    <svg className={video ? css.neonVideo : css.neonTarjeta} aria-hidden="true" focusable="false">
      {video && (
        <>
          <defs>
            <linearGradient id="neon-mezcla" x1="0" y1="0" x2="1" y2="1">
              {[0, 0.3, 0.55, 0.8, 1].map((en, i) => (
                <stop key={en} offset={en} style={{ stopColor: COLORES[i % 2] }} />
              ))}
            </linearGradient>
          </defs>
          <rect className={css.llenoAncho} width="100%" height="100%" rx="18" stroke="url(#neon-mezcla)" />
          <rect className={css.llenoFino} width="100%" height="100%" rx="18" stroke="url(#neon-mezcla)" />
          <rect className={css.tubo} width="100%" height="100%" rx="18" />
          <rect className={css.tuboMezcla} width="100%" height="100%" rx="18" stroke="url(#neon-mezcla)" />
        </>
      )}
      {["", css.segunda].map((luz) =>
        [css.ancha, css.halo, css.media, css.alma].map((capa) => (
          <rect
            key={luz + capa}
            className={`${css.luz} ${capa} ${luz}`}
            width="100%"
            height="100%"
            rx={video ? 18 : 27}
            pathLength={100}
          />
        )),
      )}
    </svg>
  );
}
