# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Miguel, propietario del proyecto, y más adelante los traders que él acepte, **con y sin experiencia**. Usan Zentora como
**pantalla principal de análisis**, en ordenador, tableta y móvil, para mirar el mercado y, antes de operar en su propia
plataforma, saber cuánto arriesgan y cuánto les cuesta.

## Product Purpose

Zentora es un gráfico de velas de mercados reales con un chat al lado, donde Nexa, el agente de IA, guía al trader:
explica lo que se ve, lo dibuja y calcula el riesgo y el coste de la operación que propone el usuario. Criterio de paso
(propuesto): antes de cada operación, el usuario sabe cuánto arriesga y cuánto le cuesta sin calcularlo a mano.

## Positioning

**Guía, no predice.** Los números los calcula el programa, nunca el modelo de lenguaje, y si Nexa no tiene un dato, lo
dice. No afirma tener ventaja: ninguna prueba la ha dado.

## Operating Context

El usuario elige mercado y temporalidad, mira velas en vivo, coloca entrada, stop y objetivo arrastrando líneas, lee la
ficha de riesgo y pregunta a Nexa. La operación se ejecuta fuera de Zentora.

## Capabilities and Constraints

- Lo que hay y lo que falta, en [Diseño de Zentora](docs/11-diseno-zentora.md) y [Estado](docs/estado.md).
- Zentora no abre, cambia ni cierra operaciones (DEC-043), y no da señales de entrada (DEC-042).
- Acceso solo con invitación, con usuario y contraseña y sin registro público (DEC-034).
- El chat usa niveles gratuitos con cupo: puede no contestar, y el resto de la app sigue funcionando.
- Rumbo a largo plazo (DEC-064): guía, registro del trader, propuestas y, solo si ganan en datos no vistos, automático.

## Brand Commitments

- **Zentora** es la app y **Nexa** el agente de IA (DEC-047).
- Voz en español sencillo.
- No hay logo, colores ni referencias obligatorias: el aspecto actual de la app es provisional.

## Evidence on Hand

- Velas en vivo de la API pública de Deriv y costes por mercado en `config.yaml`.
- Resultados de investigación sin ventaja en [Visión general](docs/01-vision-general.md#qué-se-ha-medido).
- No hay testimonios, usuarios externos, cifras de rentabilidad ni casos de éxito: no inventarlos.

## Product Principles

1. El riesgo y el coste se entienden antes de operar.
2. Nunca aparentar certeza: ni predicciones, ni probabilidades sin demostrar, ni datos inventados.
3. Sirve a quien empieza sin frenar a quien ya sabe: los términos se explican donde aparecen, sin estorbar.
4. Lo que Nexa dice se puede ver en el gráfico.
5. Se avisa de lo que es un supuesto o puede fallar (huecos, parámetros sin validar, privacidad del chat).
