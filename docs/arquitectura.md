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
| Batería | Li-Ion 1S1P 802540 con protección, conectada a la trasera | [L] requisito y BOM |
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
| 5, 12 | BAT (batería cruda, solo en la ranura 1) | potencia | — | usa y carga | — |

Cambios respecto a las placas actuales:
- **Sin cruce en la placa trasera**: TX y RX van rectos y cada módulo nombra el pin según este cuadro. La PDS va siempre en la ranura 1, la única con batería; OBCC y Sensores sirven en cualquiera.
- **La batería se conecta a la trasera** (JST PH, J5) y llega a la PDS por los pines 5 y 12 en paralelo. Protección contra inversión, cargador e INA219 siguen en la PDS.
- Con la batería enchufada, los pines 5 y 12 de la ranura 1 tienen tensión aunque la PDS esté fuera o el interruptor en OFF. El 12 está junto a GND (11): desconectar la batería antes de sacar la PDS.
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

- Módulos 44 × 44 mm, esquinas de 4 mm de radio y cuatro M3 en (4, 4), (40, 4), (4, 40) y (40, 40).
- Apilado con separadores M3: 12 mm bajo la PDS (batería) y 10 mm entre módulos; paso de 11,6 mm. Orden: batería, PDS, OBCC, Sensores.
- Separadores de nailon del lado de la antena y de latón en el otro.
- Placa trasera 65 × 28 mm (el encargo pide 100 × 28; se acortó para ganar espacio), atornillada al espaldar de la base.
- El zócalo de cada módulo sobresale 1 mm del borde para librar el plástico del macho de la trasera.
- Insertos térmicos M3 en las piezas impresas (agujero de 4,0 mm): 4 mm de largo; los cuatro de la trasera, de 3 mm. El de cada unión queda tapado por la pieza atornillada.
- Antena vertical, por fuera del borde izquierdo de la OBCC.
- Carcasa Ø66 × 122 mm (`mecanica/carcasa.py`): base, tubo de 2 mm, mampara y tapa, en PETG sin fibra de carbono.
- Compartimento del paracaídas: unos 61 mm sobre la mampara, menos el servo y la punta de la trasera. El cordón va a terminales de ojal bajo tornillos M3 del lado de latón.
- Liberación del paracaídas: dos conceptos en `docs/paracaidas_liberacion.md` (pistón con resorte y compuerta giratoria), sin integrar.
- `mecanica/ensamble.py` comprueba choques, envolvente, paso de los cables USB y masa (249 g, con supuestos).
- Resistencia al golpe, ajuste de las piezas impresas y alcance de la antena: sin probar.

> La torre y la variante rack quedaron con la batería enchufada a la PDS (revB): no se actualizaron a la trasera revC.

### Estructura elegida: rack en bloque cerrado (`mecanica/exo.py`, `ensamble_exo.py`)

![Vista explosionada](../mecanica/explosion.png)

Vista explosionada con la compuerta giratoria, que sigue siendo un concepto (`mecanica/explosion.py`).

![Exoesqueleto](../mecanica/ensamble_exo.png)

- Bloque inferior cerrado: pared maciza atrás y, delante, una tapa lisa atornillada (`mecanica/tapa_frontal.png`).
- USB en una cara plana rotulada DATOS y CARGA: ventanas de 13,4 × 7,6 mm con bisel y túnel hasta el conector (cable supuesto de hasta 12,4 × 6,6 mm).
- Atrás, ranura de 19 × 9 mm para medir en los nueve puntos de prueba de la trasera, con sus nombres en la serigrafía posterior. Los de PDS, OBCC y Sensores solo se alcanzan sacando el módulo.
- El interruptor queda hundido y se acciona con una punta.
- Piezas: cuerpo, puerta, bahía y tapa. Mismas placas que las otras variantes. Conceptos previos en `docs/estructura_conceptos/`.
- Los módulos entran por el frente. Rieles en C abrazan 1,2 mm de sus bordes laterales y dos peines de la puerta muerden las esquinas delanteras.
- Riel completo (32 mm por lado) en la PDS, salvo el labio superior derecho junto al interruptor. En la OBCC falta el labio superior izquierdo por la antena. En Sensores solo hay 14 mm por lado, por la antena y el conector del GPS; el resto lo sujetan los peines y el zócalo.
- 12 tornillos iguales, M3 × 6 de cabeza cilíndrica ISO 4762, hundidos en la puerta (cortes en `mecanica/tornillos_M3.png`) con insertos de 3 o 4 mm de largo (modelos y origen en `mecanica/modelos/FUENTES.md`): cinco en la puerta, tres del piso de la bahía al cuerpo y cuatro en la trasera.
- El GPS va pegado a la placa con espuma. El cordón del paracaídas se ata a terminales bajo los tornillos del piso de la bahía.
- Sin probar: ajuste impreso, golpe y mecanismo de la tapa.

### Variante rack (`mecanica/rack.py`, `ensamble.py --rack`)

- Mismas placas, tubo y tapa. Los módulos entran por el frente en rieles impresos y se enchufan a la trasera; sin separadores.
- Para sacar un módulo: quitar el tubo (3 tornillos), un tornillo del marco frontal y tirar de la placa.
- La mampara va con tres tornillos a insertos M3 en lo alto de las paredes; el cordón del paracaídas, a los dos de la derecha.
- Los rieles solo abrazan 1,2 mm del borde, y se interrumpen por la antena, el interruptor y el conector del GPS.
- El GPS se pega a la placa con espuma adhesiva y sale con ella.
- Sin probar: ajuste de los rieles y resistencia al golpe (los módulos no van atornillados).

## 9. Diagramas

- `bloques_contexto.png`: CanSat como caja única.
- `bloques_nivel1.png`: placas e interfaces.
- `bloques_nivel2.png`: señales y pines por PCB.
