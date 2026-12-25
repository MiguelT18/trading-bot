// Marca con data-fuera lo que no está en pantalla, para que sus animaciones se paren.
import { useEffect, useRef } from "react";

export function useFuera<T extends HTMLElement>() {
  const zona = useRef<T>(null);
  useEffect(() => {
    const vigia = new IntersectionObserver(([e]) => e.target.toggleAttribute("data-fuera", !e.isIntersecting));
    vigia.observe(zona.current!);
    return () => vigia.disconnect();
  }, []);
  return zona;
}
