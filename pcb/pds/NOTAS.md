# PDS revB · 44 × 44 mm, 2 capas

USB-C → MCP73831 (500 mA) → batería 1S → Q1 (inversión) → R5 0,1 Ω (INA219, 0x40) → TPS631000 (3V3) y TPS61023 (5 V).
SW1 apaga los dos reguladores. La potencia está trazada a mano (`PISTAS` en `pcb/gen_pds.py`).

- **Batería:** plana debajo de la placa (unos 8 × 25 × 40 mm); J3 es vertical en la cara inferior. Ranura más baja.
  El orden + / − del JST PH cambia según el proveedor: medir antes de conectar (pin 1, pad cuadrado = +).
- Q1 no protege si la batería se invierte con el USB conectado.
- Pines y valores de TPS631000 (SLVSFH3C) y TPS61023 (SLVSF14B): hojas de datos de TI.

## Sin verificar
- Trazado de los reguladores sin revisión independiente ni comparación detallada con el layout recomendado por TI.
- Bobinas (saturación), condensadores (tensión y derating) y shunt: sin referencia de compra elegida.
- MCP73831, INA219, AO3401A, USB-C e interruptor: símbolos y huellas de KiCad, sin cotejar con hojas de datos.
- Calentamiento, rizado y eficiencia: sin medir. No conectar las otras placas antes de medir 3V3 y 5 V en vacío.

## revB
- Cuatro agujeros M3 en (4, 4), (40, 4), (4, 40) y (40, 40), sin pistas bajo la cabeza. Separadores de 10 mm (12 mm bajo la PDS).
- Reguladores comparados a ojo con los ejemplos de TI (SLVSFH3C fig. 7-24, SLVSF14B fig. 10-1). SW5 pasa ahora bajo el TPS61023 y C8/C9 quedan más cerca.
- El plano de tierra encerrado por VSYS queda unido con vías. Interruptor en y = 13,5.
