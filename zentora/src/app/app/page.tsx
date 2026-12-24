// La app: el gráfico y Nexa, solo con la sesión abierta.
import Acceso from "@/componentes/Acceso";
import Grafico from "@/componentes/Grafico";

export default function Pagina() {
  return (
    <Acceso>
      <Grafico />
    </Acceso>
  );
}
