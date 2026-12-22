# Placa trasera revA

100 × 28 mm, 2 capas, plano de GND en ambas. Regenerar y verificar: `sh pcb/verificar.sh trasera`.
El script es la fuente: los cambios hechos a mano en KiCad se pierden al regenerar.

## Verificado (KiCad 10.0.9, reglas oficiales de PCBWay)
- ERC 0; DRC 0 errores, 0 sin conectar, 0 diferencias con el esquemático.
- Excepciones (10 avisos): 9 de serigrafía a 0,14 mm (regla 0,15), propios de las huellas de KiCad;
  pads del JST PH agrandados para cumplir el anillo mínimo de 0,25 mm.
- J1 pin 11 y J3 pin 11 no tocan el plano: van unidos a GND por pista.

## Pendiente antes de fabricar
- Revisión por otra persona o agente.
- Huellas contra datasheet: Samtec TMM-106 (cabecera 2×6) y JST PH.
- El zócalo acodado de cada módulo debe casar pin a pin con estas cabeceras.
- Posición de ranuras, agujeros M2 y altura del condensador en el ensamblaje 3D.
- Servo en J4: señal, +5 V, GND (orden estándar).
- C1 de 220 µF para los picos del servo: valor supuesto, sin medir.
