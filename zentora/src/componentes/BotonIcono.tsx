// Un botón que solo tiene icono: lleva nombre para el lector de pantalla y lo muestra al pasar o al enfocar.
import type { ReactNode } from "react";
import { Button, Tooltip, TooltipTrigger, type ButtonProps } from "react-aria-components";

export default function BotonIcono({
  nombre,
  children,
  ...props
}: Omit<ButtonProps, "children"> & { nombre: string; children: ReactNode; "data-ver-grafico"?: string; "data-tope"?: true }) {
  return (
    <TooltipTrigger delay={400} closeDelay={0}>
      <Button className="icono" {...props} aria-label={nombre}>
        {children}
      </Button>
      <Tooltip className="rotulo">{nombre}</Tooltip>
    </TooltipTrigger>
  );
}
