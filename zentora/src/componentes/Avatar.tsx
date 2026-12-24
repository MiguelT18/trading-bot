// La foto de quien inició sesión o, si no ha puesto ninguna, sus iniciales.
import "./cuenta.css";

const iniciales = (nombre: string) =>
  nombre
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((palabra) => palabra[0].toUpperCase())
    .join("");

export default function Avatar({ nombre, foto }: { nombre: string; foto: string | null }) {
  return (
    <span className="avatar" aria-hidden>
      {/* Es un data: ya recortado: next/image no tiene nada que optimizar. */}
      {foto ? <img src={foto} alt="" /> : iniciales(nombre)}
    </span>
  );
}
