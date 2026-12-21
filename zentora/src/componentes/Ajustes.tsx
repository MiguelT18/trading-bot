"use client";

// Ajustes avanzados. De momento solo el modelo del chat (E7.4-b): por defecto «Automático».
export const AUTOMATICO = "";

export default function Ajustes({
  modelos,
  modelo,
  alElegir,
}: {
  modelos: string[];
  modelo: string;
  alElegir: (modelo: string) => void;
}) {
  return (
    <aside aria-label="Ajustes">
      <h2>Ajustes</h2>
      <details>
        <summary>Opciones avanzadas</summary>
        <label>
          Modelo del chat
          <select value={modelo} disabled={modelos.length === 0} onChange={(e) => alElegir(e.target.value)}>
            <option value={AUTOMATICO}>Automático</option>
            {modelos.map((nombre) => (
              <option key={nombre} value={nombre}>
                {nombre}
              </option>
            ))}
          </select>
        </label>
        <p className="suave">
          Automático usa el primero de la lista y, si falla, pasa a los demás. Si eliges uno, va primero y los demás
          quedan de reserva. Todos son gratuitos; el cupo de preguntas es el mismo para cualquiera.
        </p>
      </details>
    </aside>
  );
}
