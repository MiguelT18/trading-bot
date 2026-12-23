// La ficha de la operación, pedida una sola vez para el panel, el resumen y la cifra que sigue al arrastrar.
import { useEffect, useRef, useState } from "react";

import { pedir, type Ficha, type Operacion } from "@/lib/api";

const PAUSA_MS = 120; // Entre peticiones mientras se arrastra una línea.
const ESPERA_MS = 15000;

export type EstadoFicha = { ficha?: Ficha; error: string; alDia: boolean };

export function useFicha(mercado: string, operacion: Operacion | undefined): EstadoFicha {
  const consulta = operacion?.entrada && operacion.stop ? String(new URLSearchParams({ mercado, ...operacion })) : "";
  const [respuesta, setRespuesta] = useState<{ consulta: string; ficha?: Ficha; error: string }>();
  const ultima = useRef(consulta);
  const ocupado = useRef(false);

  useEffect(() => {
    ultima.current = consulta;
    if (!consulta) setRespuesta(undefined);
    // Una petición cada vez y siempre con lo último: al arrastrar, la cifra avanza sin amontonar peticiones.
    if (!consulta || ocupado.current) return;
    ocupado.current = true;
    (async () => {
      let hecha = "";
      while (ultima.current && ultima.current !== hecha) {
        hecha = ultima.current;
        try {
          const ficha = await pedir<Ficha>(`/api/ficha?${hecha}`, AbortSignal.timeout(ESPERA_MS));
          if (ultima.current) setRespuesta({ consulta: hecha, ficha, error: "" });
        } catch (fallo) {
          if (ultima.current) setRespuesta({ consulta: hecha, error: (fallo as Error).message });
        }
        await new Promise((seguir) => setTimeout(seguir, PAUSA_MS));
      }
      ocupado.current = false;
    })();
  }, [consulta]);

  if (!consulta) return { error: "", alDia: true };
  return { ficha: respuesta?.ficha, error: respuesta?.error ?? "", alDia: respuesta?.consulta === consulta };
}
