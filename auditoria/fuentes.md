# CanSat: auditoría de fuentes (2026-12-21, solo lectura)

Repo DeltaLabo/CanSatWorkshop, `main` 28de271 (copia en `auditoria/repo`). Marcas: **[L]** leído; **[S]** supuesto, inferencia o conocimiento general sin verificar en estas fuentes.

## 1. Radio: RYLR896 (UART) vs RFM96W (SPI), 915 MHz
- [L] Firmware actual por UART con comandos AT (estilo RYLR): `OBCC/main/main.ino` l.141 `AT+SEND=0,100,`, l.363 `LoRa.begin(115200, …)`, l.373 `AT+BAND=`, l.378 `AT+PARAMETER=`. Pines D0/D1 (`main/pins.h`).
- [L] `OBCC/Pin Diagram.fzz` usa la pieza RYLR896 (RXD/TXD a D0/D1).
- [L] `PM&SE/BOM/BOM.csv` l.3: RFM96W, SPI. Igual en `OBCC/LoRa_Frame.md` l.22 y contrato `PM&SE/contracts/obcc_dps_lora_telemetry_contract.md` l.43 ("o equivalente aprobado y registrado"; no vi ese registro).
- [L] Hay una prueba antigua por SPI: `OBCC/legacy_tests/comms/LoRa_Receiver_Test` (LoRa.h, NSS D3, RST D1, DIO0 D2, 915E6). Esos pines chocan con radio/GPS actuales.
- [L] Banda 915 MHz coincide en contrato l.42 y `main/settings.h` l.24-25 (y en estación terrena).
- [L] El datasheet incluido es `RFM95W-V2.0.pdf`, no RFM96W. [S] En HopeRF, RFM95W = 868/915 MHz y RFM96W = 433/470 MHz: la BOM y el contrato pedirían un módulo que no sirve a 915. Verificar antes de comprar.
- [L] Contrato l.46: preámbulo 8, SF7, 125 kHz, CR 4/5. Firmware: `AT+PARAMETER=7,7,1,0`. [S] El último campo (preámbulo) no concuerda; revisar con el manual del RYLR896.
- Conclusión: lo implementado es RYLR896/UART; lo documentado es RFM96W/SPI. Falta decidir y alinear.

## 2. Alimentación: 7,4 V + XL401x vs 1S; BAT+ y 3V3
- [L] `PDS&ESS/README.md` l.40: 1S1P Li-Ion 3,7 V. BOM l.6: celda 1S1P 802540; l.9: 2× TPS631000.
- [L] `.fzz`: fuente "7.4V" (huella LiPo) a IN de un **XL4016** (no XL4015), OUT+ a la red 3.3V.
- [L] `.fzz`: en la red 3.3V está también `OBC.Pin 8`, que la pieza XIAO ESP32C3 define como **BAT+**. El pin 20 (3V3) queda sin conectar. Confirmado en el diagrama.
- [S] En hardware real eso alimentaría la entrada de batería (nominal 3,7 V) con 3,3 V. No encontré en el repo el esquemático/PCB fabricado, así que no sé si llegó a la placa.
- [L] El diagrama además usa XIAO **ESP32C3**, pero la BOM l.2 dice **ESP32S3**.
- [L] `LoRa_Frame.md` l.46: voltaje de batería en rango 0–3,7 V. [S] Una celda 1S cargada llega a 4,2 V: el rango está corto.
- Conclusión: el diagrama Fritzing (7,4 V) es incompatible con README/BOM (1S). [S] El diagrama parece obsoleto.

## 3. IMU: MPU6050 vs ICM-20948
- [L] ICM-20948 en BOM l.4, `ADS/README.md` l.32, `main.ino` l.9/58/61 (I2C 0x68), `LoRa_Frame.md` l.27, datasheet incluido.
- [L] MPU6050 (GY-521) solo aparece en `OBCC/Pin Diagram.fzz`. Vigente: ICM-20948.
- [L] Igual con GPS: diagrama BN-220; BOM l.5 UBX-G7020-KT.

## 4. Barómetro: BMP280 vs BME280
- [L] BME280 en BOM l.11, `AMS/COD_V0.1_AMS.ino`, `main.ino` l.8/402 (0x76), `LoRa_Frame.md` l.23, pieza del `.fzz`.
- [L] No encontré "BMP280" en .md/.ino/.h/.tex/.csv del repo. Vigente: BME280.
- [L] La trama v1.0 excluye humedad relativa (`LoRa_Frame.md` l.16).

## 5. 5 V exigidos vs conectores solo con 3V3
- [L] `PDS&ESS/README.md` l.18: 5±0,1 V y 1 A. `S&A/README.md` (requisitos del backplane): suministrar 5,0±0,1 V "a cada subsistema que lo requiera".
- [L] `S&A/Pin Interface_page-0001.jpg`: los 6 conectores mostrados (ESS, PDS, ADS, AMS, OBCC, PDM) tienen solo 3,3 V-1 A en pin 1; pines 3, 4, 7 y 12 libres. No hay 5 V.
- [L] No vi consumidor de 5 V declarado en BOM ni firmware. [S] El servo del PDM podría ser el candidato.
- Conclusión: inconsistencia confirmada: o se asigna un pin de 5 V o se elimina el requisito.
- [L] Mismo pinout: I2C en 5/6, PWM en 8, UART en 9/10 (OBCC TX/RX cruzado con ADS RX/TX).

## 6. Notion: "High Level Requirements"
- [L] Wiki > High Level Requirements (owner juanjorojash, tag Systems Engineering): **sin requisitos**; el texto extraído solo trae título, propiedades y la frase "High level requirements".
- [L] Los requisitos reales están en los README de subsistema (`README.md` raíz, OBCC, PDS&ESS, S&A).

## 7. Notion: tareas (vista By project / All tasks)
- [L] Grupos (visibles; completadas): ADS 6 (3/6), AMS 6 (4/6), BP 2 (0/2), DPS 7 (6/7), ESS 3 (2/3), OBCC 9 (7/9), PDM 7 (2/7), PDS 5 (2/5), PM 5 (0/5). Total 67.
- [L] OBCC: OBCC Requirements y Derived Requirements (Done), PCB design (Done, Aarón David Salas Alvarado), Variable getter template (Done), PDR Feedback (Done), Draft PCB inspection report (Not started), Parachute opening (Not started).
- [L] BP: BP Requirements (In progress), BP PDR (Not started). PDS/ESS Module (In progress).
- Los estados de Notion pueden estar desactualizados [S].

## Otros hallazgos
- [L] La documentación remite a modelos MBSE `.d2` (`PM&SE/MBSE/v1.0/`, `S&A/MBSE/`…) que **no están**: 0 archivos .d2 en las 3 ramas.
- [L] BOM incompleta (cantidades y totales vacíos); el README enlaza BOM y presupuesto en SharePoint.
- [L] PCB de módulo: 44×44 mm (`S&A/README.md`) vs 42×48 mm (`S&A/PCB_General_Rules.md`).

## No revisado
- Páginas de detalle de tareas y "Connections diagram" de Notion; SharePoint; PDF de la guía (solo parte del .tex); IVV.md completo (líneas 1-90).
