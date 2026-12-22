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

## Universitarios: «Nuestra antena perdía el 99 %» (38 s)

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
