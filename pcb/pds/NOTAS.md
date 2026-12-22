# PDS revC · 44 × 44 mm, 2 capas

Batería 1S (trasera, pines 5 y 12 del bus) → Q1 (inversión) → R5 0,1 Ω (INA219, 0x40) → TPS631000 (3V3) y TPS61023 (5 V).
El USB-C carga la batería por el MCP73831 (500 mA), en el mismo nodo después de Q1. SW1 apaga los dos reguladores. La potencia está trazada a mano (`PISTAS` en `pcb/gen_pds.py`).

- **Batería:** se enchufa en la trasera, no aquí. Usar solo la ranura 1.
- Para probar la PDS suelta hay que alimentar los pines 1 u 8 (+) y 2 u 11 (−) del zócalo J1.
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

## revC
- Sale J3 (JST de la batería); BAT_IN entra por los pines 1 y 8 de J1 (5 y 12 de la trasera), pista de 1,0 a 1,2 mm.
- Los GND de J1 entran al plano con pista de 1 mm: por ahí vuelve la corriente de la batería.
