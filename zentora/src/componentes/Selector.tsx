"use client";

// Selector propio: teclado completo, búsqueda si la lista es larga y, en compacta, una hoja inferior.
import { Check, ChevronDown } from "lucide-react";
import {
  Autocomplete,
  Button,
  Dialog,
  DialogTrigger,
  Input,
  ListBox,
  ListBoxItem,
  Modal,
  ModalOverlay,
  Popover,
  SearchField,
  Select,
  SelectValue,
  useFilter,
} from "react-aria-components";
import type { ReactNode } from "react";

import { useAmplia } from "@/lib/disposicion";

const CON_BUSQUEDA = 8; // Con más opciones que estas, se puede escribir para filtrar.

export type Opcion = { valor: string; texto: string };

export default function Selector({
  etiqueta,
  valor,
  opciones,
  alElegir,
}: {
  etiqueta: string;
  valor: string | undefined;
  opciones: Opcion[];
  alElegir: (valor: string) => void;
}) {
  const amplia = useAmplia();
  const { contains } = useFilter({ sensitivity: "base" });

  const elementos = opciones.map((opcion) => (
    <ListBoxItem key={opcion.valor} id={opcion.valor} textValue={opcion.texto} className="opcion">
      <span>{opcion.texto}</span>
      <Check className="marca-opcion" size={16} aria-hidden />
    </ListBoxItem>
  ));
  const elegido = opciones.find((o) => o.valor === valor)?.texto ?? etiqueta;
  // Sin foco automático al buscar en compacta: el teclado del móvil taparía la lista.
  const conBusqueda = (lista: ReactNode) =>
    opciones.length > CON_BUSQUEDA ? (
      <Autocomplete filter={contains}>
        <SearchField className="buscador" aria-label={`Buscar en ${etiqueta.toLowerCase()}`} autoFocus={amplia}>
          <Input placeholder="Buscar…" autoComplete="off" />
        </SearchField>
        {lista}
      </Autocomplete>
    ) : (
      lista
    );

  if (!amplia) {
    // En compacta, una hoja inferior. No vale el Select: sin abrirlo no sabe qué texto tiene lo elegido.
    return (
      <DialogTrigger>
        <Button className="control" aria-label={`${etiqueta}: ${elegido}`} isDisabled={opciones.length === 0}>
          <span className="valor">{elegido}</span>
          <ChevronDown className="flecha" size={16} aria-hidden />
        </Button>
        <ModalOverlay className="velo" isDismissable>
          <Modal className="hoja">
            <Dialog aria-label={etiqueta}>
              {({ close }) => (
                <>
                  <p className="hoja-titulo">{etiqueta}</p>
                  {conBusqueda(
                    <ListBox
                      className="lista"
                      aria-label={etiqueta}
                      selectionMode="single"
                      autoFocus
                      selectedKeys={valor === undefined ? [] : [valor]}
                      onSelectionChange={(claves) => {
                        // Tocar lo ya elegido deja el conjunto vacío: solo se cierra.
                        const [clave] = claves;
                        if (clave !== undefined) alElegir(String(clave));
                        close();
                      }}
                    >
                      {elementos}
                    </ListBox>,
                  )}
                </>
              )}
            </Dialog>
          </Modal>
        </ModalOverlay>
      </DialogTrigger>
    );
  }

  return (
    <Select
      aria-label={etiqueta}
      placeholder={etiqueta}
      value={valor ?? null}
      onChange={(nuevo) => nuevo !== null && alElegir(String(nuevo))}
      isDisabled={opciones.length === 0}
    >
      <Button className="control">
        <SelectValue className="valor" />
        <ChevronDown className="flecha" size={16} aria-hidden />
      </Button>
      <Popover className="flotante">
        {conBusqueda(
          <ListBox className="lista" aria-label={etiqueta} renderEmptyState={() => <p className="suave">Nada coincide.</p>}>
            {elementos}
          </ListBox>,
        )}
      </Popover>
    </Select>
  );
}
