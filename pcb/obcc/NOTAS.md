# OBCC revA

44 × 44 mm con esquinas redondeadas de 4 mm de radio, 2 capas, GND en ambas. Regenerar: `sh pcb/verificar.sh obcc`.

## Verificado (KiCad 10.0.9, reglas oficiales de PCBWay)
- ERC 0 errores; DRC 0 errores, 0 sin conectar, 0 diferencias con el esquemático.
- Avisos: 6 de serigrafía de las huellas de KiCad; 1 en ERC porque el símbolo del radio se aplana al generarlo.

## Comprobar contra datasheet o con las piezas en mano, antes de fabricar
- **Zócalo J1:** se supuso que la fila de contactos cercana a la placa sale en los pads más próximos al cuerpo,
  y que la cara superior del módulo mira hacia +x de la placa trasera (pad n de la huella = pin 13 − n del bus).
  Si fuera al revés, el bus queda cruzado. Probar continuidad con un zócalo y una cabecera reales.
- XIAO: 15,24 mm entre filas; USB hacia el borde marcado "USB".
- RFM95W: huella de KiCad contra el módulo que se compre (versión de 915 MHz).
- Los condensadores del radio quedan a unos 13 mm de su pin de 3,3 V.
- No tiene agujeros de fijación: depende de la estructura, aún sin diseñar.
- Antena: alambre de 81,4 mm en el punto "ANT". Sin medir.
- El firmware actual habla por UART con comandos AT: hay que portarlo a SPI.
- Sin revisión independiente.
