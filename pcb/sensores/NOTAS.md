# Sensores revA · 44 × 44 mm, 2 capas

- BME280 (0x76) e ICM-20948 (0x68) como chips. El ICM va a 1,8 V (AP2112K-1.8) con traductor I²C de dos BSS138.
- SMD solo en la cara inferior. La cara superior lleva J2 (acodado THT) y el GPS (modelo con la antena hacia la placa, pedido del usuario;
  la recepción sobre el plano de tierra está sin probar) (28 × 28 × 8,6 mm), antena hacia arriba,
  pegado con cinta de espuma. Va en la ranura superior de la trasera.
- J2 (JST PH 6): 1 EN, 2 GND, 3 RX del GPS, 4 TX del GPS, 5 3V3, 6 PPS. Orden de la hoja de datos VK2828U7G5LF v1.0.
  El GPS tiene conector de 1,25 mm: confirmar el cable 1 a 1 con multímetro antes de conectar.
- EN en alto o al aire enciende el GPS; en bajo lo apaga.
- Reglas: pista de 0,15 mm y aislamiento de 0,2 mm (el ICM tiene paso de 0,4 mm).

## Sin verificar
- Circuito del ICM-20948 (condensadores, RESV, FSYNC, CS) según la aplicación típica, sin cotejar con la hoja de datos.
- Huellas del BME280, ICM-20948 y JST PH: las de KiCad, sin cotejar con las piezas compradas.
- Mapeo del zócalo al bus: misma suposición que la OBCC.
- Sin probar físicamente.
