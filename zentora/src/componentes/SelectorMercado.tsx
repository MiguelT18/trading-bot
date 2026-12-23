"use client";

// El mercado se elige en una ventana con buscador: cada uno con su precio y cuánto ha cambiado hoy.
import { ArrowDownRight, ArrowUpRight, ChevronDown, Minus, X } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Autocomplete,
  Button,
  Dialog,
  DialogTrigger,
  Header,
  Heading,
  Input,
  ListBox,
  ListBoxItem,
  ListBoxSection,
  Modal,
  ModalOverlay,
  SearchField,
  ToggleButton,
  ToggleButtonGroup,
  useFilter,
} from "react-aria-components";

import { pedir, type Mercado } from "@/lib/api";
import { useAmplia } from "@/lib/disposicion";
import { precio, variacion } from "@/lib/formato";
import {
  fichaMercado,
  GRUPOS,
  guardarPrecios,
  MAXIMO_PEDIDOS,
  nombreCorto,
  PESTANAS,
  pestanaDe,
  preciosGuardados,
  type PrecioMercado,
} from "@/lib/mercados";

const RELLENAR_MS = 300; // Mientras Nexa los está trayendo.
const REFRESCO_MS = 1000; // Con la lista abierta: Nexa ya tiene el precio en vivo.
const FLECHAS = { sube: ArrowUpRight, baja: ArrowDownRight, igual: Minus };
const DICHO = { sube: "sube", baja: "baja", igual: "sin cambios" };

/**
 * Los precios de `nombres` (uno por línea): se piden al cargar la app, para que la lista salga llena, y se refrescan
 * mientras está abierta. Espera un momento: al escribir en el buscador no se pide por cada letra.
 */
function usePrecios(abierta: boolean, nombres: string) {
  const [precios, setPrecios] = useState<Record<string, PrecioMercado>>({});
  const [fallo, setFallo] = useState<string>();
  // Se leen después de montar: la primera pintura no tiene el almacén del navegador.
  useEffect(() => setPrecios((antes) => ({ ...preciosGuardados(), ...antes })), []);
  useEffect(() => {
    let espera: ReturnType<typeof setTimeout>;
    const control = new AbortController();
    const consulta = new URLSearchParams(nombres.split("\n").map((n) => ["mercado", n]));
    const cargar = async () => {
      let pendientes = false;
      try {
        const { precios: nuevos } = await pedir<{ precios: PrecioMercado[] }>(`/api/precios?${consulta}`, control.signal);
        if (control.signal.aborted) return;
        // Uno aún sin pedir no borra lo que ya se veía (por ejemplo, tras reiniciar Nexa).
        setPrecios((antes) => {
          const juntos = {
            ...antes,
            ...Object.fromEntries(nuevos.filter((p) => !p.pendiente).map((p) => [p.mercado, p])),
          };
          guardarPrecios(juntos);
          return juntos;
        });
        setFallo(undefined);
        pendientes = nuevos.some((p) => p.pendiente);
      } catch (error) {
        if (control.signal.aborted) return;
        // «No existe»: la API en marcha es anterior a los precios.
        setFallo(
          (error as Error).message === "No existe."
            ? "Para ver los precios, reinicia Nexa (python -m nexa servir)."
            : "Sin precios ahora: Nexa no responde. Reintentando…",
        );
      }
      // Cerrada, solo se insiste hasta tenerlos una vez.
      if (pendientes) espera = setTimeout(cargar, RELLENAR_MS);
      else if (abierta) espera = setTimeout(cargar, REFRESCO_MS);
    };
    if (nombres) espera = setTimeout(cargar, RELLENAR_MS);
    return () => {
      control.abort();
      clearTimeout(espera);
    };
  }, [abierta, nombres]);
  return { precios, fallo };
}

function Cotizacion({ dato, decimales }: { dato: PrecioMercado | undefined; decimales: number }) {
  if (!dato) return <span className="mercado-precio suave">Cargando…</span>;
  if (dato.precio === null || dato.anterior === null)
    return <span className="mercado-precio suave">Sin precio</span>;
  const { sentido, texto } = variacion(dato.precio, dato.anterior);
  const Flecha = FLECHAS[sentido];
  return (
    <span className="mercado-precio">
      <span>{precio(dato.precio, decimales)}</span>
      {/* La flecha y el signo dicen lo mismo que el color: no hace falta distinguirlo. */}
      <span className={`cambio ${sentido}`}>
        <Flecha size={14} aria-label={DICHO[sentido]} />
        {texto}
      </span>
    </span>
  );
}

export default function SelectorMercado({
  valor,
  mercados = [],
  alElegir,
}: {
  valor: string | undefined;
  mercados: Mercado[] | undefined;
  alElegir: (nombre: string) => void;
}) {
  const amplia = useAmplia();
  const { contains } = useFilter({ sensitivity: "base" });
  const [abierta, setAbierta] = useState(false);
  const [busqueda, setBusqueda] = useState("");
  const [elegida, setElegida] = useState<string>(); // La pestaña; sin tocar, la del mercado del gráfico.
  const pestana = elegida ?? pestanaDe(mercados.find((m) => m.nombre === valor));
  const haySinteticos = mercados.some((m) => m.grupo);
  // Al buscar se mira en todos; si no, solo en la pestaña.
  const vistos = mercados.filter((m) => {
    const { descripcion, grupo } = fichaMercado(m.nombre);
    return busqueda ? contains(`${m.nombre} ${descripcion} ${grupo}`, busqueda) : pestanaDe(m) === pestana;
  });
  const pedidos = vistos.slice(0, MAXIMO_PEDIDOS).map((m) => m.nombre);
  const { precios, fallo } = usePrecios(abierta, pedidos.join("\n"));
  const grupos = GRUPOS.map((grupo) => ({
    grupo,
    suyos: vistos.filter((m) => fichaMercado(m.nombre).grupo === grupo),
  })).filter((g) => g.suyos.length > 0);
  const abrir = (si: boolean) => {
    setAbierta(si);
    if (!si) {
      setBusqueda("");
      setElegida(undefined);
    }
  };

  return (
    <DialogTrigger isOpen={abierta} onOpenChange={abrir}>
      <Button className="control elegir-mercado" aria-label={`Mercado: ${valor ?? "sin elegir"}`} isDisabled={mercados.length === 0}>
        <span className="valor">{valor === undefined ? "Mercado" : amplia ? valor : nombreCorto(valor)}</span>
        <ChevronDown size={16} aria-hidden />
      </Button>
      <ModalOverlay className="velo" isDismissable>
        <Modal className="hoja mercados">
          <Dialog className="contenido-mercados">
            {({ close }) => (
              <>
                <div className="cabecera">
                  <Heading slot="title">Mercados</Heading>
                  <Button className="icono" aria-label="Cerrar" onPress={close}>
                    <X size={18} aria-hidden />
                  </Button>
                </div>
                <Autocomplete inputValue={busqueda} onInputChange={setBusqueda}>
                  {/* Sin foco automático en compacta: el teclado del móvil taparía la lista. */}
                  <SearchField className="buscador" aria-label="Buscar mercado" autoFocus={amplia}>
                    <Input placeholder="Buscar por nombre o tipo…" autoComplete="off" />
                  </SearchField>
                  {haySinteticos && !busqueda && (
                    <ToggleButtonGroup
                      className="pestanas-mercado"
                      aria-label="Tipo de mercado"
                      selectionMode="single"
                      disallowEmptySelection
                      selectedKeys={[pestana]}
                      onSelectionChange={(claves) => setElegida(String([...claves][0]))}
                    >
                      {PESTANAS.map(([id, texto]) => (
                        <ToggleButton key={id} id={id}>
                          {texto}
                        </ToggleButton>
                      ))}
                    </ToggleButtonGroup>
                  )}
                  <p className="aviso-precios" role="status">
                    {fallo ?? "Cambio desde el cierre del día anterior."}
                  </p>
                  <ListBox
                    className="lista"
                    aria-label="Mercados"
                    selectionMode="single"
                    selectedKeys={valor === undefined ? [] : [valor]}
                    renderEmptyState={() => <p className="suave">Nada coincide.</p>}
                    onSelectionChange={(claves) => {
                      // Tocar lo ya elegido deja el conjunto vacío: solo se cierra.
                      const [clave] = claves;
                      if (clave !== undefined) alElegir(String(clave));
                      abrir(false);
                    }}
                  >
                    {grupos.map(({ grupo, suyos }) => (
                      <ListBoxSection key={grupo} id={grupo}>
                        <Header className="grupo-titulo">{grupo}</Header>
                        {suyos.map(({ nombre, decimales }) => {
                          const { descripcion } = fichaMercado(nombre);
                          return (
                            <ListBoxItem
                              key={nombre}
                              id={nombre}
                              textValue={`${nombre} ${descripcion} ${grupo}`}
                              className="opcion mercado"
                            >
                              <span className="mercado-nombre">
                                <strong>{nombre}</strong>
                                <small>{descripcion}</small>
                              </span>
                              {(precios[nombre] || pedidos.includes(nombre)) && (
                                <Cotizacion dato={precios[nombre]} decimales={decimales} />
                              )}
                            </ListBoxItem>
                          );
                        })}
                      </ListBoxSection>
                    ))}
                  </ListBox>
                </Autocomplete>
              </>
            )}
          </Dialog>
        </Modal>
      </ModalOverlay>
    </DialogTrigger>
  );
}
