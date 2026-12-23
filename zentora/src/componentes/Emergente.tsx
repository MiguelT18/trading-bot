"use client";

// Lo que abren «Dibujar» y «Capas»: un panel junto al botón en amplia y una hoja inferior en compacta (E7.33).
import { X } from "lucide-react";
import type { ReactNode } from "react";
import { Button, Dialog, Modal, ModalOverlay, Popover } from "react-aria-components";

import { useAmplia } from "@/lib/disposicion";

export default function Emergente({ nombre, children }: { nombre: string; children: ReactNode }) {
  const amplia = useAmplia();
  if (amplia) {
    return (
      <Popover className="flotante capas" placement="top end">
        <Dialog aria-label={nombre} className="emergente">
          {children}
        </Dialog>
      </Popover>
    );
  }
  return (
    <ModalOverlay className="velo" isDismissable>
      <Modal className="hoja">
        <Dialog aria-label={nombre} className="emergente">
          <Button slot="close" className="icono cerrar-hoja" aria-label="Cerrar">
            <X size={18} aria-hidden />
          </Button>
          {children}
        </Dialog>
      </Modal>
    </ModalOverlay>
  );
}
