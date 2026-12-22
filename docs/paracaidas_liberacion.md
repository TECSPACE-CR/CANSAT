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

## Concepto (`mecanica/eyector.py`, sin integrar en `exo.py`)

- Servo SG90 acostado, colgado de una cubierta que se arma en la mesa y entra en la bahía con tres M3 × 6.
- Un dedo curvo, concéntrico con el eje del servo, retiene el gancho del pistón: la fuerza del resorte apunta al eje y no lo hace girar. Al girar 40° lo suelta.
- Resorte cónico calculado: alambre de 1,2 mm, 40 a 18 mm de diámetro, 5 espiras, 80 mm libre. Unos 11 N comprimido. Soltar pide unos 0,3 kg·cm (roce supuesto 0,3).
- Cámara para el paracaídas: 34 mm de alto, 91 cm³. La tapa sale entera, sin bisagra.

## Falta para integrarlo

- Sumar tres apoyos a la bahía y pasar el conector del servo (J4) a JST PH: el enchufe recto actual choca con el servo.
- Retén de la tapa, amarre del cordón a la cubierta, y cordones para no perder tapa ni pistón.
- El gancho queda a 8 mm del centro: comprobar con una impresión que el pistón no se acuñe.
- Probar en tierra: 20 aperturas seguidas, con el paracaídas plegado de verdad y también boca abajo.
