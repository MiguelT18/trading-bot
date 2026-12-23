"use client";

// El perfil en su ventana, que se abre desde el menú de la cuenta.
import { X } from "lucide-react";
import { Button, Dialog, Modal, ModalOverlay } from "react-aria-components";

import Perfil from "@/componentes/Perfil";

export default function VentanaPerfil({ abierta, alCambiar }: { abierta: boolean; alCambiar: (abierta: boolean) => void }) {
  return (
    <ModalOverlay className="velo" isOpen={abierta} onOpenChange={alCambiar} isDismissable>
      <Modal className="hoja ventana">
        <Dialog aria-label="Tu perfil">
          <div className="cerrar">
            <Button slot="close" className="icono" aria-label="Cerrar el perfil" autoFocus>
              <X size={18} aria-hidden />
            </Button>
          </div>
          <Perfil visible />
        </Dialog>
      </Modal>
    </ModalOverlay>
  );
}
