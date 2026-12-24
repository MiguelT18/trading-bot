"use client";

// La temporalidad: un desplegable hacia arriba con favoritas en escritorio y una hoja de botones grandes en móvil (E7.34).
import { ChevronUp, Star } from "lucide-react";
import { useState } from "react";
import {
  Button,
  Dialog,
  DialogTrigger,
  Modal,
  ModalOverlay,
  Popover,
  ToggleButton,
  ToggleButtonGroup,
} from "react-aria-components";

import { useAmplia } from "@/lib/disposicion";
import { useGuardado } from "@/lib/guardado";
import { agrupar, alternar, FAVORITAS_INICIALES, ordenadas, sonFavoritas } from "@/lib/temporalidades";

export default function Temporalidad({
  valor,
  opciones = [],
  alElegir,
}: {
  valor: string | undefined;
  opciones: string[] | undefined;
  alElegir: (temporalidad: string) => void;
}) {
  const amplia = useAmplia();
  const [abierto, setAbierto] = useState(false);
  const [favoritas, setFavoritas] = useGuardado("zentora-favoritas", FAVORITAS_INICIALES, sonFavoritas);
  const aMano = ordenadas(favoritas, opciones);
  const elegir = (temporalidad: string) => {
    setAbierto(false);
    alElegir(temporalidad);
  };

  const grupos = agrupar(opciones).map(({ nombre, valores }) => (
    <section key={nombre}>
      <h2 className="seccion-titulo">{nombre}</h2>
      <ul>
        {valores.map((t) => (
          <li key={t}>
            <Button className="temporalidad" aria-current={t === valor || undefined} autoFocus={t === valor} onPress={() => elegir(t)}>
              {t}
            </Button>
            {amplia && (
              // Marcar una favorita no cambia de temporalidad ni cierra el menú.
              <ToggleButton
                className="estrella"
                aria-label={`Favorita: ${t}`}
                isSelected={favoritas.includes(t)}
                onChange={() => setFavoritas(alternar(favoritas, t))}
              >
                <Star size={16} aria-hidden />
              </ToggleButton>
            )}
          </li>
        ))}
      </ul>
    </section>
  ));

  return (
    <>
      <DialogTrigger isOpen={abierto} onOpenChange={setAbierto}>
        <Button className="control" aria-label={`Temporalidad: ${valor ?? "sin elegir"}`} isDisabled={opciones.length === 0}>
          <span className="valor">{valor ?? "—"}</span>
          <ChevronUp className="flecha" size={16} aria-hidden />
        </Button>
        {amplia ? (
          <Popover className="flotante" placement="top start">
            <Dialog aria-label="Temporalidad" className="emergente temporalidades">
              {grupos}
            </Dialog>
          </Popover>
        ) : (
          <ModalOverlay className="velo" isDismissable>
            <Modal className="hoja">
              <Dialog aria-label="Temporalidad" className="emergente temporalidades grandes">
                {grupos}
              </Dialog>
            </Modal>
          </ModalOverlay>
        )}
      </DialogTrigger>
      {amplia && aMano.length > 0 && (
        <ToggleButtonGroup
          className="segmentos"
          aria-label="Temporalidades favoritas"
          selectionMode="single"
          selectedKeys={valor === undefined ? [] : [valor]}
          onSelectionChange={(claves) => {
            const [clave] = claves; // Tocar la ya elegida la deja como está.
            if (clave !== undefined) alElegir(String(clave));
          }}
        >
          {aMano.map((t) => (
            <ToggleButton key={t} id={t}>
              {t}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
      )}
    </>
  );
}
