# Auditoría de placas CanSat (solo lectura, 2026-12-21)

Fuente: caché local de Fusion (`...\W.login\F\`), no modificada. Copias analizadas en `auditoria\copias\`, scripts en `auditoria\scripts\`.
[V] = verificado en el XML · [S] = supuesto o inferencia. No se analizaron los `.f3d`, no se corrió DRC/ERC ni se abrió Fusion.

## Criticidades
1. [V] OBCC: pad 6 del RFM96W unido a **GND**. [S] Pad 6 = RESET (la versión anterior lo llevaba en el net `RESET` al XIAO D1); en GND el radio queda en reset permanente.
2. [V] OBCC sin rutear: **MOSI, DIO0, NSS, TX** (4 airwires). El pad 9 (ANT) no está conectado a nada: no hay antena ni conector RF.
3. [V] Backplane sin rutear: **EN** (J4.7 → J5.7; el trazo llega a (0; 80,6) y queda un airwire). El EN del OBCC no llega al GPS.
4. [V] PDS sin rutear: 11 airwires (+3V3 ×5, VIN− ×4, SCL, SDA). Placa incompleta.
5. [S] UART/GPS: XIAO TX (D6) → bus 9 → cruce en backplane → ADS J1.10 `TX` → GPS J2.4. Si J2.4 es la *salida* TX del GPS, chocan TX con TX. Confirmar con el datasheet del conector GPS.
6. [V] Esquemas desactualizados: OBCC (solo un ESP32-C3 suelto, 0 nets) y PDS (diseño discreto con 2×TPS631000 e INA219; la placa usa cabeceras para módulos).

## Versiones y elección
Criterio: fecha interna más reciente de las entradas del ZIP. No se halló un número de versión legible (el XML solo da Eagle 9.x); las fechas de archivo son de descarga al caché. [S] La más reciente es la vigente.

| Placa | .fbrd (n) elegida | .fsch (n) elegida | Ambigüedad |
|---|---|---|---|
| OBCC | 3 · 9d04520e (2026-08-30) | 1 · 4e6791d9 (2025-02) | esquema no corresponde a la placa |
| Backplane | 5 · e6346a55 (2026-07-01) | 3 · e06462b3 (2026-03) | baf5e49b/d662ac51/f39ba8a0 (2025) son otra variante (24 nets / 106 partes) |
| PDS | 4 · 674d7344 (2026-08-25) | 2 · 8908f11c (2025-11) | placa y esquema son diseños distintos |
| ADS | 10 · 3c08e197 (2026-08-25) | 5 · 35e7ce30 (2026-02) | coinciden en nets |
| AMS | 5 · 677c7020 (2026-08-30) | 2 · 328b4f7e (2025-04) | coinciden |

## Geometría, DRC y trazas [V]
| Placa | Contorno mm | Capas con pistas (vías) | DRC cargada | Anchos mm (segmentos) | Airwires |
|---|---|---|---|---|---|
| OBCC | 42×48 | 1 y 16 (14) | PCBWay_2L_152um-Track | 1,016 (85), 0,8 (3) | 4 |
| Backplane | 28×120, 12 agujeros r=1,25 | 1 y 16 (4) | Fusion default | 1,016 (116), 0,305 (1) | 1 |
| PDS | 42×48 | 1 y 16 (14) | Fusion default | 1,5 (45), 0,8 (9) | 11 |
| ADS | 42×48 | solo 1 (0) | PCBWay_2L_152um-Track | 1,016 (35) | 0 |
| AMS | 42×48 | solo 1 (0) | Fusion default | 1,016 (13) | 0 |

- Sin polígonos ni plano de tierra en ninguna placa.
- PDS: aislamiento pista-pista en DRC `mdWireWire` = 0,052 mm (revisar; no es fabricable en proceso común).
- Cada placa usa reglas distintas; unificar antes de fabricar. ADS declara `layerSetup (1*64)`, inusual.

## Componentes (refdes: valor / package / librería) [V]
- **OBCC**: J2: SQT-106-01-X-D-RA / misma / SAMTEC-SQT-106-01-X-D-RA · U1: RFM96W-433S2 / MODULE_RFM96W-433S2 / RFM96W-433S2 · U3: XIAO-THRUHOLE (esquema: ESP32-C3) / XIAO-GENERIC-THRUHOLE-14P / Seeed Studio XIAO Series Custom.
- **Backplane**: J2–J5: TMM-106-01-X-D / CommonLibrary · J6: B3B-XH-A (+5V, PWM, GND) · J7: B2B-XH-A (UV, GND) · UV, +5V, +3.3V, GND: PINHD-1X1 / Connector.
- **PDS**: JS1: SQT-106 / librería SQT Custom · JP1–JP8: PINHD-1X2 · JP9: PINHD-1X6 (3V3, GND, SCL, SDA, VIN−, UV) / Connector.
- **ADS**: J1: SQT-106 · J2: S6B-PH-K-S (GPS) / S6B-PH-K-S_LF__SN_ · J3: ICM-20948 / CON10_1X10 / ICM-20948_Biblioteca.
- **AMS**: J1: SQT-106 (librería SQT Custom) · U$1: GY-BME280 / GY-BME280-FP / GY-BME280.
- **Librerías usadas** (además de las citadas): el esquema viejo de PDS usa Resistor, Tinkercad, INA219, TPS63000DRLR, MAKK2016T1R0M, GRM*, microbuilder; los esquemas ADS/AMS/PDS llaman `Biblioteca` al SQT.

## Conector a la backplane: netlist por pin [V]
Ranuras J2–J5 a y = 30, 50, 70 y 90 mm. [S] Asignación deducida de las señales: J2=PDS, J3=AMS, J4=OBCC, J5=ADS.

| Pin | BP J2 | BP J3 | BP J4 | BP J5 | PDS | AMS | OBCC | ADS |
|---|---|---|---|---|---|---|---|---|
| 1 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 (solo RFM) | 3V3 |
| 2 | GND | GND | GND | GND | GND | GND | GND | GND |
| 3 | 5V | 5V | 5V | 5V | 5V | — | 5V (XIAO) | 5V (sin carga) |
| 4 | SCL | SCL | SCL | SCL | SCL | SCL | SCL | SCL |
| 5 | — | — | — | — | — | — | — | — |
| 6 | SDA | SDA | SDA | SDA | SDA | SDA | SDA | SDA |
| 7 | — | — | EN | EN (sin rutear) | — | — | EN | EN (GPS) |
| 8 | — | — | PWM | — | — | — | PWM | — |
| 9 | — | — | TX (→J5.10) | RX | — | — | TX | RX (GPS J2.3) |
| 10 | — | — | RX (→J5.9) | TX | — | — | RX | TX (GPS J2.4) |
| 11 | GND | GND | GND | GND | GND | GND | GND | GND |
| 12 | UV | — | — | — | UV (batería) | — | — | — |

## Coherencia entre placas
- [V] Los nets por número de pin son coherentes en las cuatro placas con la ranura supuesta. OBCC en J5 perdería PWM; PDS fuera de J2 perdería UV.
- [V] **5 V sí está en el conector**: PDS (JP7) → bus pin 3 → XIAO pin 5V y servo J6. AMS no lo usa; ADS solo lo recibe.
- [V] En las huellas, el pin 1 de JS1 (PDS) queda en x=16 sin espejo; en OBCC/ADS/AMS en x=26 con `MR0`. [S] Es compatible si la PDS se inserta volteada respecto a las demás (cara superior opuesta); **verificar en el ensamblaje 3D**.

## Puntos específicos
- **433 vs 915 MHz** [V]: valor y huella dicen `RFM96W-433S2` (MODULE_RFM96W-433S2); no hay ninguna mención a 915 en las versiones de OBCC. [S] Es hardware de 433 MHz; si la competencia o el equipo de tierra exigen 915, hay que cambiar módulo y antena.
- **BAT+ / 3V3 en XIAO** [V]: en OBCC no hay pads BAT+ en la huella vigente y el pad 3V3 (12) del XIAO está sin conectar; en 4b1dbcba, 3V3 iba al pad 12 y BAT (21/22) estaba libre. No se halló la unión en el OBCC. En otro proyecto (`_ModulePCB`, 03bb9c42/c8a1400d) BAT+ está en el net `+3.7V`, al que se le colgaron símbolos de alimentación `+3.3V` (nombre engañoso); en la placa c8a1400d ese net no toca el pin 3V3 del XIAO.
- **IMU** [V]: vigente ICM-20948 (SCL, SDA, pad 6 a GND; [S] AD0 → 0x68). MPU-6050 solo en las versiones de 2024 (93a86f5b, ebdae695). [S] El orden CON10 frente al módulo físico no se verificó.
- **Barómetro** [V]: GY-BME280 en todas las versiones con sensor; no aparece BMP280. [S] Muchos módulos GY vendidos como BME280 traen BMP280: comprobar el chip ID (0x60 / 0x58).
- **OBCC, XIAO** [V]: D0 PWM, D1 EN, D2 DIO0, D3 NSS, D4 SDA, D5 SCL, D6 TX, D7 RX, D8 SCK, D9 MISO, D10 MOSI. La huella está en `MR0` (cara opuesta): [S] el XIAO debe montarse por esa cara o los pines quedan espejados.
- **PDS** [S]: UV es la batería cruda (J7 → J2.12 → JP9.6, entrada del módulo INA219; sale como VIN−). La placa vigente no tiene interruptor ni protección propia; PPS del GPS queda sin uso [V].
