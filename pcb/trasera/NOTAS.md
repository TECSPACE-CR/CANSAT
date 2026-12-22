# Placa trasera revC

65 × 28 mm, 2 capas, plano de GND en ambas. Regenerar y verificar: `sh pcb/verificar.sh trasera`.
El script es la fuente: los cambios hechos a mano en KiCad se pierden al regenerar.

## Verificado (KiCad 10.0.9, reglas oficiales de PCBWay)
- ERC 0; DRC 0 errores, 0 sin conectar, 0 diferencias con el esquemático.
- Excepciones (10 avisos): 9 de serigrafía a 0,14 mm (regla 0,15) y una huella con el pad agrandado.
- J1 pin 11 y J3 pin 11 no tocan el plano: van unidos a GND por pista.

## Pendiente antes de fabricar
- Revisión por otra persona o agente.
- Huellas contra datasheet: Samtec TMM-106 (cabecera 2×6).
- El zócalo acodado de cada módulo debe casar pin a pin con estas cabeceras.
- Posición de ranuras, agujeros M2 y altura del condensador en el ensamblaje 3D.
- Servo en J4: señal, +5 V, GND (orden estándar).
- C1 de 220 µF para los picos del servo: valor supuesto, sin medir.

## revB
- 65 × 28 mm (el encargo pide 100 × 28), ranuras cada 11,6 mm y cuatro M3 en (4, 9), (4, 19), (61, 9) y (61, 19).
- Sustituye las medidas anteriores. Plano inferior unido con vías en los bordes.

## revC
- J5 (JST PH, 2 vías): batería. Pin 1, pad cuadrado = +. El orden cambia según el proveedor: medir antes de conectar.
- BAT va solo a J1 (ranura 1), pines 5 y 12, con pista de 1 mm.
- Los pines 5 y 12 quedan con tensión si la batería está enchufada y la PDS no: no tocar ni medir ahí con puntas gruesas (el 12 está junto a GND).
- Sin fusible en la placa: depende de la protección de la propia batería.
- Corriente admisible por pin de la cabecera de 2 mm: sin cotejar con hoja de datos.
