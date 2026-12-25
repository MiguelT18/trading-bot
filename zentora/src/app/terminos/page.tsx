// Términos y condiciones de Zentora. Cada afirmación describe lo que la app hace: si cambia, se cambia aquí.
import { ArrowLeft } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Términos y condiciones · Zentora" };

export default function Terminos() {
  return (
    <main className="legal">
      <article>
        <Link href="/" className="volver">
          <ArrowLeft size={18} aria-hidden />
          Volver a Zentora
        </Link>
        <h1>Términos y condiciones</h1>
        <p className="fecha">Actualizados el 24 de diciembre de 2026. Al entrar en Zentora los aceptas.</p>

        <h2>Qué es Zentora</h2>
        <p>
          Un gráfico de mercados y una guía, Nexa, que explica lo que se ve en él y calcula el riesgo de una operación que
          tú propones. No está conectada a tu bróker: no abre ni cierra operaciones.
        </p>

        <h2>No es asesoramiento</h2>
        <ul>
          <li>Nada de lo que muestran Zentora o Nexa es una recomendación de comprar, vender o entrar.</li>
          <li>Las tendencias y las zonas son mediciones automáticas. No se ha demostrado que den ventaja.</li>
          <li>Operar con apalancamiento puede hacerte perder dinero con rapidez. Las decisiones son tuyas.</li>
          <li>
            Las cifras de riesgo son estimaciones. Un hueco o un movimiento brusco puede saltarse el stop y hacerte perder
            más.
          </li>
          <li>Los precios vienen de Deriv y pueden llegar con retraso o con errores.</li>
        </ul>

        <h2>Tu cuenta</h2>
        <p>
          El acceso es por invitación y personal: no compartas tu usuario ni tu contraseña. Quien administra Zentora puede
          retirar el acceso.
        </p>

        <h2>Qué se guarda</h2>
        <ul>
          <li>Si te apuntas a la lista de espera, tu nombre y tu correo, solo para revisar tu solicitud y responderte.</li>
          <li>Tu nombre y tu correo, para identificar la cuenta, y tu foto de perfil si pones una.</li>
          <li>Tus preguntas a Nexa, sus respuestas y las operaciones que decidas apuntar. No se guarda tu saldo.</li>
          <li>En tu navegador: una cookie de sesión, tus dibujos, tus ajustes y los últimos precios vistos.</li>
          <li>
            Si marcas «Recordarme», este equipo guarda una clave para mantener la sesión 30 días. No la marques en un equipo
            compartido.
          </li>
        </ul>

        <h2>Con quién se comparte</h2>
        <ul>
          <li>La cuenta y lo guardado están en Supabase.</li>
          <li>
            Al preguntar a Nexa, tu pregunta y los datos del gráfico se envían a Groq, Google Gemini u OpenRouter. En sus
            planes gratuitos, Google puede usar lo que recibe para mejorar sus productos y una persona puede leerlo; un
            proveedor de OpenRouter puede guardarlo. No escribas datos personales en el chat.
          </li>
          <li>Si dictas, tu navegador convierte la voz en texto; en Chrome, el audio se envía a Google.</li>
        </ul>

        <h2>Borrar tus datos</h2>
        <p>
          Desde «Mi perfil» puedes borrar una operación o todo lo guardado. Para eliminar la cuenta, pídelo a quien
          administra Zentora.
        </p>

        <h2>Cambios</h2>
        <p>Si estos términos cambian, se publica aquí la versión nueva con su fecha.</p>
      </article>
    </main>
  );
}
