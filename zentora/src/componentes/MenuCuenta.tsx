"use client";

// El menú de la cuenta en la barra de arriba: quién eres, a dónde ir, el tema y cerrar sesión.
import { ChevronDown, ChevronRight, LogOut, Moon, SlidersHorizontal, UserRound } from "lucide-react";
import type { CSSProperties } from "react";
import { Button, Header, Menu, MenuItem, MenuSection, MenuTrigger, Popover, Separator, Text } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import { ponerTema, useTema } from "@/lib/tema";

const iniciales = (nombre: string) =>
  nombre
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((palabra) => palabra[0].toUpperCase())
    .join("");

// El turno de cada fila en la entrada escalonada.
const fila = (turno: number) => ({ "--fila": turno }) as CSSProperties;

export default function MenuCuenta({ alAbrir }: { alAbrir: (panel: "perfil" | "ajustes") => void }) {
  const cuenta = useCuenta();
  const tema = useTema();
  if (!cuenta) return null;
  const { nombre, usuario } = cuenta.usuario;
  const claro = tema === "claro";

  return (
    <MenuTrigger>
      <Button className="control cuenta" aria-label={`Tu cuenta: ${nombre}`}>
        <span className="avatar" aria-hidden>
          {iniciales(nombre)}
        </span>
        <span className="nombre">{nombre}</span>
        <ChevronDown className="flecha" size={16} aria-hidden />
      </Button>
      <Popover className="flotante menu-cuenta" placement="bottom end">
        <Menu className="lista menu" aria-label="Tu cuenta">
          <MenuSection>
            <Header className="quien" style={fila(0)}>
              <span className="avatar" aria-hidden>
                {iniciales(nombre)}
              </span>
              <strong>{nombre}</strong>
              <span className="suave">{usuario}</span>
            </Header>
            <MenuItem className="opcion perfil" style={fila(1)} textValue="Mi perfil" onAction={() => alAbrir("perfil")}>
              <span className="ficha-icono" aria-hidden>
                <UserRound size={18} />
              </span>
              <Text slot="label">Mi perfil</Text>
              <Text slot="description">Resultados y operaciones</Text>
              <ChevronRight className="ir" size={16} aria-hidden />
            </MenuItem>
            <MenuItem className="opcion ajustar" style={fila(2)} textValue="Ajustes" onAction={() => alAbrir("ajustes")}>
              <span className="ficha-icono" aria-hidden>
                <SlidersHorizontal size={18} />
              </span>
              <Text slot="label">Ajustes</Text>
              <Text slot="description">Riesgo y modelo del chat</Text>
              <ChevronRight className="ir" size={16} aria-hidden />
            </MenuItem>
          </MenuSection>
          <Separator className="separacion" />
          <MenuItem
            className="opcion tema"
            style={fila(3)}
            textValue="Tema oscuro"
            shouldCloseOnSelect={false} // Se ve el cambio sin tener que volver a abrir el menú.
            onAction={() => ponerTema(claro ? "oscuro" : "claro")}
          >
            <span className="ficha-icono" aria-hidden>
              <Moon size={18} />
            </span>
            <Text slot="label">Tema oscuro</Text>
            <Text slot="description">{claro ? "Apagado" : "Encendido"}</Text>
            <span className="riel" data-puesto={!claro || undefined} aria-hidden />
          </MenuItem>
          <Separator className="separacion" />
          <MenuItem className="opcion salir" style={fila(4)} textValue="Cerrar sesión" onAction={cuenta.salir}>
            <LogOut size={18} aria-hidden />
            <Text slot="label">Cerrar sesión</Text>
          </MenuItem>
        </Menu>
      </Popover>
    </MenuTrigger>
  );
}
