// Estado que se recuerda en este navegador: la pestaña, las capas y los ajustes siguen igual al volver.
import { useEffect, useState } from "react";

/** Lo guardado si tiene sentido; si no hay nada o está estropeado, el valor inicial. */
export function leerGuardado<T>(texto: string | null, inicial: T, vale: (guardado: unknown) => boolean): T {
  try {
    const guardado: unknown = JSON.parse(texto ?? "null");
    return guardado !== null && vale(guardado) ? (guardado as T) : inicial;
  } catch {
    return inicial; // Algo que no es JSON.
  }
}

export function useGuardado<T>(clave: string, inicial: T, vale: (guardado: unknown) => boolean) {
  const [valor, setValor] = useState(inicial);

  // Se lee después de montar: el servidor no tiene este almacén y la primera pintura debe coincidir.
  useEffect(() => {
    setValor(leerGuardado(localStorage.getItem(clave), inicial, vale));
  }, [clave]);

  const cambiar = (nuevo: T) => {
    setValor(nuevo);
    localStorage.setItem(clave, JSON.stringify(nuevo));
  };
  return [valor, cambiar] as const;
}

export const siNo = (valor: unknown) => typeof valor === "boolean";
