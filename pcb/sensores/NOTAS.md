# Sensores revB · 44 × 44 mm, 2 capas

- BME280 (0x76) e ICM-20948 (0x68) como chips. El ICM va a 1,8 V (AP2112K-1.8) con traductor I²C de dos BSS138.
- SMD solo en la cara inferior. La cara superior lleva J2 (acodado THT) y el GPS **Beitian BE-180** (18 × 18 × 6,3 mm),
  con la cara de componentes hacia arriba y la antena hacia la placa (pedido del usuario; recepción sin probar).
- J2 (JST PH 6): 2 GND, 3 RX del GPS, 4 TX del GPS, 5 5 V conmutado; 1 (EN) y 6 (PPS) libres con el BE-180.
  El BE-180 tiene conector de 4 pines de 1 mm: hacer el cable por señal, no por posición, y comprobarlo con multímetro.
- GPS_EN controla el 5 V del GPS (AO3401A + BSS138). Sin señal queda encendido.
- Reglas: pista de 0,15 mm y aislamiento de 0,2 mm (el ICM tiene paso de 0,4 mm).

## Sin verificar
- BE-180: tensión y pines según tiendas, sin hoja de datos del fabricante. Medir que su TX sea de 3,3 V antes de conectarlo.
- Circuito del ICM-20948 (condensadores, RESV, FSYNC, CS) según la aplicación típica, sin cotejar con la hoja de datos.
- Huellas del BME280, ICM-20948, JST PH y transistores: las de KiCad, sin cotejar con las piezas compradas.
- Mapeo del zócalo al bus: misma suposición que la OBCC.
- Sin probar físicamente.

## revB
- Cuatro agujeros M3 en (4, 4), (40, 4), (4, 40) y (40, 40), sin pistas bajo la cabeza. Separadores de 10 mm (12 mm bajo la PDS).
- El BME280 quedó en (10, 5,5), junto a los agujeros de aire. El GPS lo sujeta el marco de la mampara con espuma de unos 3 mm.
