# 15. Nexa en automático en cuentas de práctica (etapa 11, DEC-062)

> Reglas escritas el 2026-12-20, **antes** de programar. **Sin dinero real en ningún paso.** Lo marcado
> **(supuesto)** lo propone el agente y Miguel puede cambiarlo.

## Qué es
Nexa envía y cancela órdenes sola en dos cuentas de práctica. No hay ninguna estrategia aprobada: lo que opera son
**candidatas**, y el objetivo es medir sus costes y resultados reales y compararlos con sus pruebas.
Zentora sigue sin operar (DEC-043).

## Conexiones
| Cuenta | Para qué | Direcciones permitidas |
|---|---|---|
| Binance Demo, contado | BTC y ETH al contado | `https://demo-api.binance.com` (o la testnet, `https://testnet.binance.vision`) |
| Binance Demo, futuros USDⓈ-M | BTC y ETH perpetuos | `https://demo-fapi.binance.com` |
| Cuenta de papel de IBKR | El resto de mercados | IB Gateway o TWS en este equipo, puertos 4002 y 7497, con `ib_async` |

Las claves de prueba de Binance van en `.env`: `BINANCE_DEMO_API_KEY` y `..._SECRET` (Demo, contado y futuros) y
`BINANCE_TESTNET_API_KEY` y `..._SECRET` (testnet de contado). `IBKR_HOST`, `IBKR_PORT` e `IBKR_CLIENT_ID`, si están,
mandan sobre `config.yaml`. Los precios de Demo se parecen a los reales, pero no lo son. IBKR no usa clave: la sesión la abre Miguel en IB Gateway con el usuario de papel. En el código y
en `config.yaml` no hay ninguna clave.

## Bloqueo de cuentas reales
Nexa **se niega a arrancar** si:
- una dirección de Binance no es exactamente una de la tabla (con `https`);
- el puerto de IBKR no es 4002 ni 7497, o el equipo no es `127.0.0.1`;
- alguna cuenta de IBKR no empieza por `D` (las de papel son `DU…` o `DF…` **(supuesto)**: comprobarlo con la tuya).

No hay ninguna opción para saltarse el bloqueo. Pasar a real exige **otro DEC y la autorización expresa de Miguel**.

## Límites (DEC-061), en cada orden
Sobre el saldo actual de la casa donde va la orden (Binance suma contado y futuros; IBKR, aparte):

| Límite | Valor |
|---|---|
| Riesgo de una posición | 0,5 % (máximo 1 %) |
| Pérdida del día (UTC) | al llegar al 2 % no se abre nada más hasta el día siguiente |
| Riesgo abierto total | 3 % |
| Riesgo abierto en BTC + ETH | 1,5 % |

- **Riesgo de una posición:** cantidad × distancia al stop, más los costes estimados
  (`automatico.coste_estimado`, **(supuesto)**). Una pareja cubierta cuenta una vez, por su pata mayor **(supuesto)**.
- **Candidatas sin stop** (así se probaron): el riesgo se cuenta como si el precio se moviera un
  `automatico.distancia_sin_stop` (10 % **(supuesto)**). Las que apuestan a la dirección dejan además una orden stop a
  esa distancia en la cuenta; las cubiertas (contado contra perpetuo) no, porque el stop rompería la cobertura. Esto se
  aparta de sus pruebas y se anota en cada operación.
- Una orden que **reduce** una posición nunca se bloquea.
- Una posición que Nexa no reconoce bloquea las aperturas y se avisa.

## Botón de parada
`python -m nexa parar` deja una marca, cancela todas las órdenes abiertas y cierra todas las posiciones de las cuentas
de práctica. Con la marca puesta Nexa no abre nada, aunque se reinicie. Solo `python -m nexa reanudar` la quita. En el
contado de Binance «cerrar» es vender todo el BTC y ETH a USDT, también el que la testnet regala.

## Candidatas
| Candidata | Mercados | Cuenta | Pruebas con las que se compara |
|---|---|---|---|
| Financiación (E10.1, no se confirmó) | BTC y ETH, contado y perpetuo | Testnet de Binance | [Financiación](14-financiacion.md) |
| Tendencia de 12 meses (E9.1, no aprobó) | La cesta de E9.1 | IBKR papel | [Tendencia](13-tendencia-multiactivo.md) |

**Programada hoy: solo la financiación.** La tendencia espera a la cuenta de papel: hay que comprobar con ella el
contrato de cada mercado, y su señal usa precios de 2025-2026, que son la reserva sin mirar de E9.1. Las órdenes, los
saldos y el botón de parada de IBKR ya están.

La financiación no usa la mitad del capital por moneda, como en sus pruebas: cada pata se dimensiona para arriesgar un
0,5 % (unos 4,9 % del saldo). Nexa gestiona **todo** el BTC y ETH del contado de la testnet, así que al arrancar vende
lo que sobre de lo que la testnet regala.

Qué candidatas operan lo confirma Miguel **(supuesto)**. Cada una tiene su registro aparte: órdenes, precio pedido y
obtenido, comisiones, deslizamiento, financiación y resultado. Cada semana, un informe las compara con sus pruebas.

Las testnet tienen precios y liquidez propios: sus costes y resultados **no** demuestran lo que pasaría en real.

## Proceso
Nexa corre en un proceso vigilado: si se cae, se vuelve a arrancar y avisa al celular (`NTFY_TOPIC`); al arrancar lee
las posiciones de la cuenta antes de hacer nada.

- Arranque: `python -m nexa vigilar`. Para que vuelva tras reiniciar el equipo, Miguel puede crear la tarea de Windows
  (desde la carpeta del proyecto): `schtasks /create /sc onlogon /tn Nexa /tr "cmd /c cd /d %CD% && python -m nexa vigilar"`.
- Si el equipo está apagado o suspendido, Nexa no opera ni puede avisar.
- Las órdenes son siempre hacia una posición objetivo: tras un reinicio o una respuesta perdida no se repiten.
- Si una pata de la financiación se queda sin la otra (fallo, rechazo o posición desaparecida), Nexa reduce la que
  sobra, avisa y no reintenta esa moneda hasta el día siguiente (UTC).
- `parar` no repite una orden sin ejecutar. A los 5 segundos vuelve a mirar: en Binance cierra lo nuevo; en IBKR solo
  avisa, porque allí una venta de más abriría un corto.

## Aprendizaje: campeón y aspirante (criterio escrito antes; sin programar, E11.7)
Cada mes se entrena un modelo nuevo (aspirante). Sustituye al actual (campeón) **solo si**, en los 3 meses que
ninguno de los dos vio al entrenar, y todo a la vez:
1. su resultado medio por operación, en R y tras costes, es mayor que 0 y mayor que el del campeón;
2. tiene al menos 30 operaciones;
3. su peor caída en R no es mayor que la del campeón;
4. supera al 95 % de las series al azar (99 % desde el aspirante número 21);
5. **Miguel lo aprueba.**

Cada propuesta, aprobada o no, queda registrada. Hoy **no hay ningún modelo que reentrenar**: ninguna candidata usa uno
y el LightGBM de E8.11 no aprobó.

## Registro e informe
`parar` anota las órdenes con las que cierra (`origen: parar`), después de cerrarlas. No pide precios antes de
cerrar: su deslizamiento se mide contra el precio leído al terminar (`referencia: posterior`), que es aproximado. El informe semanal cubre 7 días y
añade las órdenes anteriores que ningún informe guardado haya recogido; cada informe deja anotado cuáles recogió.
