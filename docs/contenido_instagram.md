# Contenido de Instagram del CanSat (propuesta, versión beta)

Autor: Aarón Salas · Coautor: Claude (Anthropic)

**Idea central:** no se vende una placa, se cuenta una misión. *Cabe en una lata, cae del cielo y avisa por radio lo que siente. Tiene un solo intento.*

Reglas: una idea por reel; el objeto en pantalla antes del segundo 1; cada término técnico va con una comparación; se dice siempre que es un satélite de práctica (no orbita) y que es una beta. Nada de «funciona» o «probado» hasta medirlo.

## Reel 1 (principal, 30 s): «Un satélite del tamaño de una lata»

| Tiempo | Imagen | Voz | Texto en pantalla |
|---|---|---|---|
| 0–3 | El CanSat cae junto a una lata de refresco y ambos se posan | «Una de estas dos es un satélite.» | ¿Cuál es el satélite? |
| 3–7 | La lata sale; el CanSat gira | «Bueno, uno de práctica: no llega al espacio, pero hace el mismo trabajo.» | CanSat: satélite de práctica |
| 7–14 | Se separa pieza por pieza (explosionada) | «Batería: el corazón. Computadora: el cerebro. Sensores: la piel. Antena: la voz.» | Corazón · Cerebro · Piel · Voz |
| 14–20 | Se cierra de golpe y cae; ondas reales de la simulación | «Mientras cae, le cuenta a la gente en tierra qué siente: temperatura, presión y dónde está.» | Habla mientras cae |
| 20–26 | Gira la puerta, sale el paracaídas, frena | «Y antes de tocar el suelo tiene que abrir esto. Si no abre… se acabó.» | Un solo intento |
| 26–30 | Desciende; logo y BETA | «Lo estamos construyendo ahora. ¿Abrirá?» | Síguenos para ver la prueba |

## Serie (15–25 s cada uno)

1. **«¿Qué lleva adentro?»** Gancho: «Abrimos un satélite.» Las piezas como partes del cuerpo. Cierre: «¿Qué le pondrías tú?»
2. **«Cómo habla sin internet»** Gancho: «Esto no tiene wifi, ni chip, ni señal de celular.» Las ondas salen de la antena en todas direcciones: «como gritar en un estadio: te oyen aunque gires». Cierre: «¿Hasta dónde llegará? Lo vamos a medir.»
3. **«El segundo más importante»** Gancho: «Si esto falla, todo se rompe.» Cámara lenta: motor, puerta, tela, tirón. Cierre: «Antes de la prueba: ¿abre o no abre?» (encuesta)
4. **«De la pantalla a la mano»** Gancho: «Hace un mes esto era un dibujo.» El render se funde con la pieza impresa real. Requiere tener las piezas.
5. **«La prueba»** Grabación real, salga bien o mal. Es el pago de toda la serie: conviene prometerlo solo con fecha.

Orden: 1 principal → qué lleva → cómo habla → paracaídas → de pantalla a mano → la prueba. Un post fijo (explosionada compacta) y una historia con encuesta acompañan cada reel.

## Animación del paracaídas

1. **Puerta:** giro de 178° con claves, según `mecanica/compuerta.py`.
2. **Tela:** simulación de tela en Blender. Se parte del paracaídas abierto y se pliega con una simulación; el despliegue usa viento más presión creciente. Se guarda en caché para renderizar en Colab.
3. **Cordones:** curvas ligadas al borde de la tela y a la argolla; se tensan antes de que la tela se abra.
4. **Secuencia:** puerta (0,5 s) → sale la tela (0,4 s) → cordones tensos (0,2 s) → inflado con rebote (0,6 s) → descenso con balanceo. En cámara lenta, x3.
5. **Plan B:** si la tela se enreda, formas clave (plegado → medusa → abierto) con ondulación simulada encima.

Velocidad de descenso calculada: unos 9,4 m/s con 30 cm de diámetro, 265 g, Cd 0,75 y aire de 1,1 kg/m³. Es rápido: la animación no debe mostrar una bajada suave de pluma.

Pendiente del diseño: la puerta destapa el paracaídas, pero nada lo empuja. Hay que decidir si se añade el resorte pequeño antes de animarlo.

## Ondas de radio

El campo y el patrón salen de `simulacion/` (método de momentos), no son un efecto inventado. En el video se frena unas mil millones de veces y se dice.
