# CanSat v2: arquitectura e interfaces (fase 2)

Marcas: **[L]** leído en las fuentes · **[C]** calculado · **[S]** supuesto (valor típico o de memoria, falta datasheet o medición). Nada está probado físicamente.

## 1. Decisiones

| Tema | Decisión | Motivo |
|---|---|---|
| Partición | 3 módulos (potencia, cómputo y radio, sensores) y placa trasera | Pedido del usuario: menos placas; ADS y AMS se unen en Sensores |
| MCU | XIAO ESP32-S3 (módulo) | [L] BOM; trae USB, U.FL |
| Radio | RFM95W-915 (SX1276) por SPI, en la OBCC | [S] RFM96W es de 433/470 MHz |
| Antena | Helicoidal de resorte de 915 MHz en la OBCC | Pedido del usuario; rinde menos que el monopolo: probar el alcance |
| IMU | ICM-20948 como chip, a 1,8 V con traductor I²C | Pedido del usuario: chips directos; montaje en PCBWay |
| Presión/temp. | BME280 como chip | Pedido del usuario; ya no se suelda a mano |
| GPS | Beitian BE-180 (M10) externo, 5 V conmutado por GPS_EN | Módulo oficial del proyecto según el usuario |
| Potencia | INA219, cargador USB-C, 3V3 y 5 V integrados en la PDS | [S] PCBWay monta esta placa (PCBA) |
| Batería | Li-Ion 1S1P 802540 con protección, conectada a la PDS | [L] requisito y BOM |
| Encendido | Interruptor ON/OFF en la PDS (propuesto) | No estaba en las fuentes; evita que la batería se descargue guardado |
| PCB | 2 capas, 1,6 mm, plano de tierra en ambas, reglas PCBWay | Encargo |

Reglas de diseño propias: pista de señal 0,25 mm, potencia ≥ 1,0 mm, vía 0,6/0,3 mm, aislamiento 0,2 mm (holgadas frente a PCBWay). Las reglas CNC de `PCB_General_Rules.md` no se usan.

## 2. Conector de placa trasera (2×6, 2 mm)

| Pin | Señal | Tipo | OBCC | PDS | Sensores |
|---|---|---|---|---|---|
| 1 | 3V3 | potencia | usa | **fuente** | usa |
| 2, 11 | GND | potencia | x | x | x |
| 3 | 5V | potencia | XIAO 5V | **fuente** | — |
| 4 | SCL | I²C | maestro | INA219 | ICM, BME |
| 6 | SDA | I²C | maestro | INA219 | ICM, BME |
| 7 | GPS_EN | digital | salida | — | entrada |
| 8 | PWM | PWM 50 Hz | salida | — | — |
| 9 | OBC_TX → GPS_RX | UART 3V3 | salida | — | entrada |
| 10 | GPS_TX → OBC_RX | UART 3V3 | entrada | — | salida |
| 5, 12 | libre | — | — | — | — |

Cambios respecto a las placas actuales:
- **Sin cruce en la placa trasera**: TX y RX van rectos y cada módulo nombra el pin según este cuadro. Cualquier ranura sirve para cualquier módulo (bus paralelo).
- **Pin 12 (batería cruda) desaparece**: la batería y el INA219 quedan en la PDS.
- Servo: cabecera de 3 pines (señal, 5V, GND). En la placa trasera. Sin final de carrera: la apertura no se confirma (el estado queda en `COMMAND_SENT`).

## 3. Pines del XIAO ESP32-S3

D0 PWM · D1 GPS_EN · D2 LORA_DIO0 · D3 LORA_NSS · D4 SDA · D5 SCL · D6 TX · D7 RX · D8 SCK · D9 MISO · D10 MOSI.

Los 11 quedan ocupados. RESET del radio se deja sin conectar, con punto de prueba [S: el SX1276 lo permite]. D2 es pin de arranque (GPIO3): verificar. El firmware actual usa D0 a D3 para otra cosa y habla AT: hay que portarlo a SPI (fase 4).

## 4. Buses y trama

- I²C a 400 kHz: INA219 0x40, ICM-20948 0x68, BME280 0x76. Pull-ups de 4,7 kΩ solo en la OBCC.
- LoRa: 915 MHz, SF7, 125 kHz, CR 4/5, preámbulo 8, trama de 100 bytes cada 2 s [L].
- Se conserva la tabla de 35 bytes de `LoRa_Frame.md`. Correcciones: batería 0 a 4,3 V (no 3,7); aclarar en firmware el estado del paracaídas (offset 34 en la tabla, 48 en el paquete).
- Tiempo en el aire: 174 ms por trama, ocupación 8,7 % [C].

## 5. Potencia [S las corrientes, C las sumas]

| Carga (3V3) | On | Stand-by |
|---|---|---|
| XIAO ESP32-S3 | 60 mA | 20 mA |
| RFM95W (TX 90 mA al 8,7 %, RX 12 mA) | 19 mA | 12 mA |
| GPS | 45 mA | 1 mA |
| Sensores, INA219 y LED | 15 mA | 3 mA |
| **Total** | **139 mA** | **36 mA** |
| **Desde la batería (η 90 %)** | **≈138 mA** | **≈36 mA** |

Batería de 800 mAh [S], 80 % útil: ≈ 4,6 h en On y ≈ 18 h en stand-by; cumple las 6 h. Servo: ≈ 10 mA en reposo, pico ≈ 0,7 A a 5 V.

Reguladores propuestos: TPS631000 (3V3, buck-boost) y TPS61023 (5 V, elevador). **Riesgo:** 95 % de eficiencia a 1 A desde 1S probablemente no se alcance a 5 V [S]; se confirma con las curvas del datasheet.

## 6. Enlace a 500 m [C]

TX +17 dBm, antenas 0 dBi, pérdida en espacio libre 85,7 dB, sensibilidad −123 dBm [S]: margen 54 dB; descontando 20 dB por orientación y obstáculos quedan 34 dB.

## 7. Masa [S]

PCB 25 g · componentes 32 g · batería 17 g · GPS 15 g · conectores 12 g · servo 9 g · estructura 100 g · tornillos 8 g · paracaídas 10 g = **≈ 228 g** (límite 350 g).

Consumo y masa por módulo (placa más componentes): OBCC 79 mA y 14 g · PDS 3 mA y 18 g (sin batería) · Sensores 49 mA y 32 g (con GPS).

## 8. Mecánica

- Módulos 44 × 44 mm con esquinas redondeadas de 4 mm de radio. La diagonal sin chaflán es 62,2 mm, casi el diámetro interior.
- Placa trasera 100 × 28 mm, 3 ranuras a unos 25 mm de paso [S], sin posición fija por módulo.
- `PCB_General_Rules.md` dice 42 × 48 mm; manda el requisito de S&A (44 × 44).
- En Sensores, el BME280 va en el borde, ventilado y lejos del ICM y del conector.
- Ensamble (`mecanica/ensamble.py`): PDS abajo, OBCC en medio, Sensores arriba; radio 29,7 mm (cilindro 33), alto 100 de 122 mm.
- El zócalo de cada módulo sobresale 1 mm del borde para librar el plástico del macho de la trasera (J1 en y = 35,4).
- Batería plana debajo de la PDS (ranura más baja), enchufada desde abajo: centro de masa bajo.
- Todo por validar en 3D: apilado, batería, antena y compartimento del paracaídas.

## 9. Diagramas

- `bloques_contexto.png`: CanSat como caja única.
- `bloques_nivel1.png`: placas e interfaces.
- `bloques_nivel2.png`: señales y pines por PCB.
