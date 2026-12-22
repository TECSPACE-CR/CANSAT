# OBCC revB

44 × 44 mm con esquinas redondeadas de 4 mm de radio, 2 capas, GND en ambas. Regenerar: `sh pcb/verificar.sh obcc`.

## Verificado (KiCad 10.0.9, reglas oficiales de PCBWay)
- ERC 0 errores; DRC 0 errores, 0 sin conectar, 0 diferencias con el esquemático.
- Avisos: 6 de serigrafía de las huellas de KiCad; 1 en ERC porque el símbolo del radio se aplana al generarlo.

## Comprobar contra datasheet o con las piezas en mano, antes de fabricar
- **Zócalo J1:** se supuso que la fila de contactos cercana a la placa sale en los pads más próximos al cuerpo,
  y que la cara superior del módulo mira hacia +x de la placa trasera (pad n de la huella = pin 13 − n del bus).
  Si fuera al revés, el bus queda cruzado. Probar continuidad con un zócalo y una cabecera reales.
- XIAO soldado por sus pads laterales (footprint oficial de Seeed, `pcb/lib`), cara superior; USB hacia "USB".
  El radio va en la cara inferior, detrás del XIAO.
- RFM95W: huella de KiCad contra el módulo que se compre (versión de 915 MHz).
- No tiene agujeros de fijación: depende de la estructura, aún sin diseñar.
- Antena helicoidal de resorte en el punto "ANT" (cara inferior), con zona sin cobre debajo. Confirmar que sea de
  915 MHz; alcance sin medir. El modelo 3D viene del módulo de 433 MHz del diseño anterior.
- El firmware actual habla por UART con comandos AT: hay que portarlo a SPI.
- Sin revisión independiente.
- Red π de antena (0603): R3 = puente 0 Ω; R4 (lado antena) y R5 (lado radio) sin montar. Calcular valores tras medir la
  antena montada con un VNA; usar condensadores C0G e inductores de RF.

## revB
- Cuatro agujeros M3 en (4, 4), (40, 4), (4, 40) y (40, 40), sin pistas bajo la cabeza. Separadores de 10 mm (12 mm bajo la PDS).
- Antena vertical por fuera del borde izquierdo; sus medidas (Ø5,4 × 17 mm) son supuestas. Usar separadores de nailon de ese lado.
- Alcance sin medir; ajustar la red pi con VNA dentro de la carcasa.
- Sustituye lo dicho arriba sobre fijación y posición de la antena.
