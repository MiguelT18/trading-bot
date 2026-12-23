"use client";

// El botón «Aspecto»: el trader decide cómo se dibuja el precio (E7.35).
import { ChartArea, ChartCandlestick, ChartColumn, ChartLine, Check } from "lucide-react";
import { useState } from "react";
import { Button, DialogTrigger, ToggleButton, ToggleButtonGroup } from "react-aria-components";

import Emergente from "@/componentes/Emergente";
import { ASPECTOS, esAspecto, type Aspecto } from "@/lib/aspectos";

const ICONOS = { velas: ChartCandlestick, rellenas: ChartCandlestick, barras: ChartColumn, linea: ChartLine, area: ChartArea };

export default function BotonAspecto({ valor, alElegir }: { valor: Aspecto; alElegir: (aspecto: Aspecto) => void }) {
  const [abierto, setAbierto] = useState(false);
  const Icono = ICONOS[valor];
  const nombre = ASPECTOS.find(([clave]) => clave === valor)![1];

  return (
    <DialogTrigger isOpen={abierto} onOpenChange={setAbierto}>
      <Button className="control suelto" aria-label={`Aspecto del gráfico: ${nombre}`}>
        <Icono size={16} aria-hidden />
        <span className="texto-aspecto">Aspecto</span>
      </Button>
      <Emergente nombre="Aspecto del gráfico">
        <section>
          <h2 className="seccion-titulo">Aspecto del gráfico</h2>
          <ToggleButtonGroup
            className="rejilla tres"
            aria-label="Aspecto del gráfico"
            selectionMode="single"
            selectedKeys={[valor]}
            onSelectionChange={(claves) => {
              const [clave] = claves; // Tocar el ya elegido solo cierra.
              if (esAspecto(clave)) alElegir(clave);
              setAbierto(false);
            }}
          >
            {ASPECTOS.map(([clave, texto]) => {
              const Dibujo = ICONOS[clave];
              return (
                <ToggleButton key={clave} id={clave} className="tarjeta eleccion">
                  {clave === valor && <Check className="marca" size={14} aria-hidden />}
                  <Dibujo size={22} aria-hidden fill={clave === "rellenas" ? "currentColor" : "none"} />
                  {texto}
                </ToggleButton>
              );
            })}
          </ToggleButtonGroup>
        </section>
      </Emergente>
    </DialogTrigger>
  );
}
