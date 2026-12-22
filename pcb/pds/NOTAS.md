# PDS revA · 44 × 44 mm, 2 capas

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
