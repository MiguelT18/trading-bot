"use client";

// El menú de la cuenta en la barra de arriba: perfil, ajustes, tema y cerrar sesión.
import { ChevronDown, LogOut, Moon, SlidersHorizontal, Sun, UserRound } from "lucide-react";
import { Button, Header, Menu, MenuItem, MenuSection, MenuTrigger, Popover, Separator } from "react-aria-components";

import { useCuenta } from "@/componentes/Acceso";
import { ponerTema, useTema } from "@/lib/tema";

export default function MenuCuenta({ alAbrir }: { alAbrir: (panel: "perfil" | "ajustes") => void }) {
  const cuenta = useCuenta();
  const tema = useTema();
  if (!cuenta) return null;
  const { nombre, usuario } = cuenta.usuario;

  return (
    <MenuTrigger>
      <Button className="control cuenta" aria-label={`Tu cuenta: ${nombre}`}>
        <UserRound size={18} aria-hidden />
        <span className="nombre">{nombre}</span>
        <ChevronDown className="flecha" size={16} aria-hidden />
      </Button>
      <Popover className="flotante" placement="bottom end">
        <Menu className="lista menu" aria-label="Tu cuenta">
          <MenuSection>
            <Header className="quien">
              <strong>{nombre}</strong>
              <span className="suave">{usuario}</span>
            </Header>
            <MenuItem className="opcion" onAction={() => alAbrir("perfil")}>
              <UserRound size={16} aria-hidden /> Mi perfil
            </MenuItem>
            <MenuItem className="opcion" onAction={() => alAbrir("ajustes")}>
              <SlidersHorizontal size={16} aria-hidden /> Ajustes
            </MenuItem>
            <MenuItem className="opcion" onAction={() => ponerTema(tema === "claro" ? "oscuro" : "claro")}>
              {tema === "claro" ? <Moon size={16} aria-hidden /> : <Sun size={16} aria-hidden />}
              {tema === "claro" ? "Tema oscuro" : "Tema claro"}
            </MenuItem>
          </MenuSection>
          <Separator className="separacion" />
          <MenuItem className="opcion" onAction={cuenta.salir}>
            <LogOut size={16} aria-hidden /> Cerrar sesión
          </MenuItem>
        </Menu>
      </Popover>
    </MenuTrigger>
  );
}
