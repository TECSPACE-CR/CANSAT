# Contenido de Instagram del CanSat (propuesta, versión beta)

Autor: Aarón Salas · Coautor: Claude (Anthropic)

**Idea central:** no se vende una placa, se cuenta una misión. *Cabe en una lata, cae del cielo y avisa por radio lo que siente. Tiene un solo intento.*

Reglas: una idea por reel; el objeto en pantalla antes del segundo 1; cada término técnico va con una comparación; se dice siempre que es un satélite de práctica (no orbita) y que es una beta. Nada de «funciona» o «probado» hasta medirlo.

## Públicos

| Público | Qué le mueve | Mensaje | Tipo de video | Qué se le pide |
|---|---|---|---|---|
| **Universitarios** (primero) | Hacer algo real, que no sea otra tarea | «Aquí lo que estudiás se rompe, se arregla y vuela» | Reel de 35–40 s, un problema real y cómo se resolvió | Escribir o sumarse |
| Profesores | Aprendizaje y resultados con rigor | «Un proyecto que junta varias carreras» | Video de 60–90 s, método y evidencias; mejor LinkedIn, correo o una charla | Asesorar, abrir su curso o laboratorio |
| Colegio, por graduarse | Imaginarse en una carrera | «No hace falta saber: hace falta curiosidad» | Reel de 20–30 s, asombro y comparaciones | Seguir, venir a una feria |
| Primer ingreso | Pertenecer, miedo a no saber lo suficiente | «Nadie llegó sabiendo» | Reel de 20–30 s con caras del equipo | Venir a la primera reunión |

## Universitarios, video principal: «Una misión de principio a fin» (80 s, 9:16)

Cada parte del CanSat aparece cuando le toca trabajar. En tierra siempre hay una laptop que recibe los datos.

| # | Tiempo | Imagen | Voz | Texto |
|---|---|---|---|---|
| 1 | 0–5 | El dron suelta el CanSat; corte a negro | «En cinco segundos, esto tiene que abrir un paracaídas. O se estrella.» | 5 segundos |
| 2 | 5–12 | Retrocede: CanSat en la mano, junto a una lata | «Es un CanSat: un satélite de práctica del tamaño de una lata. Esta es su misión.» | CanSat |
| 3 | 12–23 | Potencia. Rayos X: la corriente sale de la batería y se divide en dos | «Todo empieza con la energía. Una batería, dos voltajes: 3,3 para pensar y 5 para mover. Y un sensor vigila cuánto se gasta.» | 3,3 V · 5 V · consumo |
| 4 | 23–29 | El dron sube; el suelo se aleja; la laptop espera | «El dron lo sube. En tierra, una antena espera.» | Estación en tierra |
| 5 | 29–40 | Se suelta y gira; ejes de inclinación sobre el cuerpo y el horizonte artificial en la laptop | «Se suelta. ¿Cómo sabe hacia dónde está inclinado? Un chip de 3 milímetros mide cada giro, como el de tu teléfono.» | Inclinación |
| 6 | 40–48 | Macro del BME280; el aire pasa y se dibujan dos curvas | «Otro mide temperatura y presión. Con la presión calcula a qué altura va.» | Temperatura · Presión → altura |
| 7 | 48–60 | La onda 3D roja y azul sale de la antena y llega a tierra; aparece un dato en la laptop | «Y todo eso viaja por radio, sin internet. La onda sale hacia todos lados: aunque gire, en tierra lo escuchan.» | LoRa · 915 MHz · simulación |
| 8 | 60–71 | Cámara lenta: gira el servo, se abre la puerta, sale la tela, se tensan los cordones, se infla | «Ahora sí. Un motor gira la puerta. El paracaídas sale. Y frena.» (silencio en el tirón) | ¡Abierto! |
| 9 | 71–76 | Cae con el paracaídas; toca tierra; la laptop sigue recibiendo | «Una lata, tres placas y una sola oportunidad.» | |
| 10 | 76–80 | Logo | «Todavía no ha volado. ¿Qué parte harías vos?» | Contanos tu carrera |

### Cómo se hace cada escena

| Escena | Método | Dificultad |
|---|---|---|
| Potencia, sensores | Modelo actual con rayos X y recorridos de luz | Baja |
| Onda 3D | `simulacion/` (hecha), llevada al render | Media |
| Caída y giro | Animación con claves; ejes y horizonte ligados al mismo giro | Baja |
| Dron, laptop y paisaje | Modelos nuevos y sencillos, fondo desenfocado | Media |
| Paracaídas | Tela simulada en Blender; formas clave si falla | Alta |

### Límites que hay que respetar

- La puerta gira en el diseño, pero nada empuja todavía el paracaídas hacia fuera.
- Falta definir qué ordena la apertura (altura, tiempo u orden desde tierra). El guion no lo dice.
- En caída libre el acelerómetro casi no siente la gravedad: la inclinación se sigue con el giroscopio.
- «En tierra lo escuchan» es la meta. La forma de la onda es calculada; el alcance no se ha medido y la antena sigue desafinada.
- Las gráficas llevan la etiqueta «datos de ejemplo».

## Universitarios, alternativa: «Nuestra antena perdía el 99 %» (38 s)

Cuenta un error verdadero. Enseña ingeniería sin presumir y deja ver que hay sitio para varias carreras.

| Tiempo | Imagen | Voz | Texto |
|---|---|---|---|
| 0–3 | Macro de la antena; la señal se apaga | «Esta antena perdía el 99 % de la señal.» | 99 % perdido |
| 3–8 | La cámara se aleja: es un CanSat, junto a una lata | «Va dentro de este satélite de práctica, del tamaño de una lata.» | CanSat |
| 8–14 | El resorte real y las ondas de la simulación | «No lo vimos en un examen. Lo vimos al simularla, antes de fabricarla.» | Simulado antes de fabricar |
| 14–20 | El resorte pasa de 17 a 13 mm; las ondas crecen | «El resorte era 4 milímetros más largo de la cuenta. Cuatro.» | 17 mm → 13 mm |
| 20–30 | Explosionada; cada grupo se ilumina con la voz | «Y así con todo: alguien diseña las placas, alguien programa, alguien imprime la estructura, alguien pelea con el paracaídas.» | Electrónica · Código · Mecánica · Paracaídas |
| 30–35 | Se arma de golpe y cae | «Todavía no ha volado. Falta probarlo todo.» | Aún sin volar |
| 35–38 | Logo | «¿Qué parte te tocaría a vos?» | Contanos tu carrera |

Otros ganchos para probar con las mismas imágenes: «Cuatro milímetros casi nos dejan sin señal» · «Lo que no te enseñan de una antena» · «Esto no es una tarea».

**Exactitud:** el 99 % y los 13 mm son de `simulacion/`, con medidas supuestas y sin medir. El texto «según nuestra simulación» debe verse entre 0 y 3 s. Con 13 mm mejora mucho, pero aún hay que ajustarla: no decir «arreglada». Antes de grabar, medir la antena real; si no mide 17 mm, este guion cambia.

## Público general (30 s): «Un satélite del tamaño de una lata»

| Tiempo | Imagen | Voz | Texto en pantalla |
|---|---|---|---|
| 0–3 | El CanSat cae junto a una lata de refresco y ambos se posan | «Una de estas dos es un satélite.» | ¿Cuál es el satélite? |
| 3–7 | La lata sale; el CanSat gira | «Bueno, uno de práctica: no llega al espacio, pero hace el mismo trabajo.» | CanSat: satélite de práctica |
| 7–14 | Se separa pieza por pieza (explosionada) | «Batería: el corazón. Computadora: el cerebro. Sensores: la piel. Antena: la voz.» | Corazón · Cerebro · Piel · Voz |
| 14–20 | Se cierra de golpe y cae; ondas reales de la simulación | «Mientras cae, le cuenta a la gente en tierra qué siente: temperatura, presión y dónde está.» | Habla mientras cae |
| 20–26 | Gira la puerta, sale el paracaídas, frena | «Y antes de tocar el suelo tiene que abrir esto. Si no abre… se acabó.» | Un solo intento |
| 26–30 | Desciende; logo y BETA | «Lo estamos construyendo ahora. ¿Abrirá?» | Síguenos para ver la prueba |

## Ideas para la serie (15–25 s cada una)

1. **«¿Qué lleva adentro?»** Gancho: «Abrimos un satélite.» Las piezas como partes del cuerpo. Cierre: «¿Qué le pondrías tú?»
2. **«Cómo habla sin internet»** Gancho: «Esto no tiene wifi, ni chip, ni señal de celular.» Las ondas salen de la antena en todas direcciones: «como gritar en un estadio: te oyen aunque gires». Cierre: «¿Hasta dónde llegará? Lo vamos a medir.»
3. **«El segundo más importante»** Gancho: «Si esto falla, todo se rompe.» Cámara lenta: motor, puerta, tela, tirón. Cierre: «Antes de la prueba: ¿abre o no abre?» (encuesta)
4. **«De la pantalla a la mano»** Gancho: «Hace un mes esto era un dibujo.» El render se funde con la pieza impresa real. Requiere tener las piezas.
5. **«La prueba»** Grabación real, salga bien o mal. Es el pago de toda la serie: conviene prometerlo solo con fecha.

Orden sugerido: general → qué lleva → cómo habla → paracaídas → de pantalla a mano → la prueba. Un post fijo (explosionada compacta) y una historia con encuesta acompañan cada reel.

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
