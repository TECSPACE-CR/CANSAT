# Placa trasera revB

100 × 28 mm, 2 capas, plano de GND en ambas. Regenerar y verificar: `sh pcb/verificar.sh trasera`.
El script es la fuente: los cambios hechos a mano en KiCad se pierden al regenerar.

## Verificado (KiCad 10.0.9, reglas oficiales de PCBWay)
- ERC 0; DRC 0 errores, 0 sin conectar, 0 diferencias con el esquemático.
- Excepciones (9 avisos): 9 de serigrafía a 0,14 mm (regla 0,15), propios de las huellas de KiCad.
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
