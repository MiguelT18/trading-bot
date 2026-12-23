// Estado que se recuerda en este navegador: la pestaña, las capas y los ajustes siguen igual al volver.
import { useEffect, useState } from "react";

export function useGuardado<T>(clave: string, inicial: T, vale: (guardado: unknown) => boolean) {
  const [valor, setValor] = useState(inicial);

  // Se lee después de montar: el servidor no tiene este almacén y la primera pintura debe coincidir.
  useEffect(() => {
    try {
      const guardado: unknown = JSON.parse(localStorage.getItem(clave) ?? "null");
      if (guardado !== null && vale(guardado)) setValor(guardado as T);
    } catch {
      // Algo que no es JSON: se queda el valor inicial.
    }
  }, [clave]);

  const cambiar = (nuevo: T) => {
    setValor(nuevo);
    localStorage.setItem(clave, JSON.stringify(nuevo));
  };
  return [valor, cambiar] as const;
}

export const siNo = (valor: unknown) => typeof valor === "boolean";
