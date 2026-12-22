# Liberación reutilizable del paracaídas

![Concepto](../mecanica/eyector.png)

## Cómo se hace normalmente

| Sistema | Energía | Qué se repone | Para este CanSat |
|---|---|---|---|
| Resorte y pistón, con pestillo de servo | Resorte | Nada | **Recomendado** |
| Liga y pasador movido por servo (Jolly Logic Chute Release) | El aire | La liga | Solo suelta; no expulsa |
| Compuerta con bisagra | Resorte o liga | Nada | Riesgo de enredo |
| Hilo caliente que corta nylon | Resorte o liga | Nylon | Un consumible por vuelo |
| CO₂ o pólvora | Gas | Cartucho o carga | Excesivo a este tamaño |

- El lanzador MARS Mini usa resorte y émbolo, con una puerta retenida por un servo que no necesita seguir activo ([Make](https://makezine.com/projects/diy-drone-recovery-parachute/)).
- Los Harrier de Fruity Chutes también son de resorte y servo, y el pistón se rearma empujándolo (leído solo en el resumen del buscador; la página no abrió).
- CanSat 2018, equipo 5002: se rompió la bisagra de la compuerta y el paracaídas se enredó en ella ([informe, p. 35](https://www.cansatcompetition.com/docs/teams/CanSat2018_5002_PFR_V01.pdf)).
- No se encontraron datos publicados de fiabilidad que comparen estos sistemas.

## Concepto A: pistón con resorte (`mecanica/eyector.py`, sin integrar en `exo.py`)

- Servo SG90 acostado, colgado de una cubierta que se arma en la mesa y entra en la bahía con tres M3 × 6.
- Un dedo curvo, concéntrico con el eje del servo, retiene el gancho del pistón: la fuerza del resorte apunta al eje y no lo hace girar. Al girar 40° lo suelta.
- Resorte cónico calculado: alambre de 1,2 mm, 40 a 18 mm de diámetro, 5 espiras, 80 mm libre. Unos 11 N comprimido. Soltar pide unos 0,3 kg·cm (roce supuesto 0,3).
- Cámara para el paracaídas: 34 mm de alto, 91 cm³. La tapa sale entera, sin bisagra.

## Falta para integrar el concepto A

- Sumar tres apoyos a la bahía y pasar el conector del servo (J4) a JST PH: el enchufe recto actual choca con el servo.
- Retén de la tapa, amarre del cordón a la cubierta, y cordones para no perder tapa ni pistón.
- El gancho queda a 8 mm del centro: comprobar con una impresión que el pistón no se acuñe.
- Probar en tierra: 20 aperturas seguidas, con el paracaídas plegado de verdad y también boca abajo.

## Concepto B: compuerta giratoria (`mecanica/compuerta.py`, sin integrar en `exo.py`)

![Compuerta](../mecanica/compuerta.png)

Idea del equipo: dos medios cilindros de distinto radio; al girar, uno se esconde detrás del otro.

- La cuna fija abarca 184° y guarda el paracaídas. La puerta abarca 180° y gira 178° por fuera, con 2° (1,1 mm) de traslape por lado; así, el borde no arrastra la tela.
- La boca queda de 176° y 57,6 mm de ancho, abierta por el frente y por parte del techo.
- Cámara: 29 mm de alto, 75 cm³. Ningún tornillo entra en ella; la argolla sobresale menos de 9 mm del piso y el nervio sube unos 20 mm junto a la pared.
- El cordón se amarra en el fondo de la cámara, en una argolla de 5 mm de grueso con un nervio triangular de 3,5 mm que sube por la pared del fondo, a 10 mm del eje hacia adentro y sobre el M3 trasero de la cuna. Al salir se apoya en el canto redondeado del disco central del techo, sin guía, y no toca la puerta. El servo no carga el tirón.
- Descubre el paracaídas, pero no lo empuja: depende del aire o de un resorte pequeño que lo saque hacia el frente.

### Eje de rotación

- Abajo: el cubo de la puerta gira dentro de un aro de la cubierta (cojinete impreso de 21,2 mm, 0,25 mm de juego radial).
- Arriba: la puerta gira en un perno impreso de 10 mm sobre el techo fijo.
- El servo solo pone el giro: su palanca de fábrica encaja en el brazo de la puerta y queda fija con su tornillo.

### Sujeción del servo

| Pieza | Cantidad | Dónde |
|---|---|---|
| M2 × 8 autorroscante, de la bolsa del servo | 2 | Orejas, desde abajo hacia los colgantes de la cubierta |
| M2 × 4, de la bolsa del servo | 1 | Palanca al eje |
| M3 × 6 cilíndrico con inserto | 3 | Cubierta a cuna, desde abajo |
| M3 × 6 cilíndrico con inserto | 3 | Bahía a cubierta, desde afuera, con la cabeza hundida |

Las medidas M2 salen del modelo 3D del SG90; hay que medir los tornillos reales, porque cambian entre lotes.

### Montaje

1. Atornillar el servo a la cubierta y ponerlo en la posición de cerrado.
2. Encajar la palanca en la puerta, bajar la puerta sobre el eje y poner el M2 × 4 por el agujero del techo de la puerta.
3. Girar la puerta 60° y meter la cuna de lado: solo en ese ángulo las caras planas del perno la dejan pasar.
4. Atornillar la cuna desde abajo, bajar el conjunto a la bahía y poner los tres M3 desde afuera.

### Falta para integrar el concepto B

- Probar con una caída si el aire saca el paracaídas; si no, sumar el resorte.
- Medir el giro del servo real: la boca abre ese giro menos 2° (con 170° quedaría en 168°). Comprobar que mantiene la puerta cerrada con vibración.
- Al ir por fuera, la puerta no puede girar mientras el CanSat esté dentro de un tubo o contenedor ajustado.
- Medir el tirón de apertura: la resistencia del amarre se calculó con 50 N supuestos.
- Dividir la cuna para imprimirla sin soportes difíciles, y sumar los apoyos de la cubierta a la bahía.
- Pasar J4 a JST PH.
