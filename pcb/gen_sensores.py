"""Sensores 44 x 44 mm: BME280 e ICM-20948 como chips, conector del GPS Beitian BE-180 y zócalo acodado al bus.
Todo el SMD va en la cara B; la cara F lleva el conector y el módulo GPS (18 x 18 mm, componentes hacia arriba)."""
import os
from kicadgen import build

BUS = {1: "+3V3", 2: "GND", 3: "+5V", 4: "SCL", 6: "SDA", 7: "GPS_EN", 9: "OBC_TX", 10: "GPS_TX", 11: "GND"}
socket = {str(13 - pin): net for pin, net in BUS.items()}  # mismo criterio que la OBCC

R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
TP = "TestPoint:TestPoint_Pad_D1.5mm"

def part(ref, value, sym, fp, at, nets, rot=0, **k):
    return dict(ref=ref, value=value, sym=sym, fp=fp, at=at, nets=nets, rot=rot, **k)

def b(ref, value, sym, fp, at, nets, rot=0):
    return part(ref, value, sym, fp, at, nets, rot, atras=True)

parts = [
    part("J1", "Bus 2x6", "Connector_Generic:Conn_02x06_Odd_Even",
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 33.9), socket, 90,
         sin_plano=("11", "2")),
    # GPS: 1 EN, 2 GND, 3 RX, 4 TX, 5 VCC, 6 PPS (hoja de datos VK2828U7G5LF v1.0)
    # Acodado THT en la cara F, boca hacia el GPS (solo 3D), centrado en (18, 16).
    # BE-180: GND, RX, TX y VCC (5 V conmutado) en los pines 2 a 5; 1 y 6 quedan para un GPS con EN y PPS.
    part("J2", "GPS JST PH 6", "Connector_Generic:Conn_01x06", "Connector_JST:JST_PH_S6B-PH-K_1x06_P2.00mm_Horizontal",
         (42.2, 12), sin_plano=("2",), nets={"1": "GPS_EN", "2": "GND", "3": "OBC_TX", "4": "GPS_TX", "5": "GPS_5V", "6": "PPS"}, rot=270,
         modelos_extra=[("BE-180.step", (13, -15.2, 2.9), (0, 0, 180))]),
    b("U1", "BME280", "Sensor:BME280", "Package_LGA:Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering", (7, 8),
      {"1": "GND", "2": "+3V3", "3": "SDA", "4": "SCL", "5": "GND", "6": "+3V3", "7": "GND", "8": "+3V3"}),
    b("C1", "100n", "Device:C", C, (7, 4.8), {"1": "+3V3", "2": "GND"}),
    b("C2", "100n", "Device:C", C, (7, 11.4), {"1": "+3V3", "2": "GND"}),
    b("U2", "ICM-20948", "Sensor_Motion:ICM-20948", "Sensor_Motion:InvenSense_QFN-24_3x3mm_P0.4mm", (19, 20),
      {"8": "+1V8", "9": "GND", "10": "REGOUT", "11": "GND", "12": "INT", "13": "+1V8", "18": "GND",
       "20": "GND", "22": "+1V8", "23": "SCL_18", "24": "SDA_18"}),
    b("C3", "100n", "Device:C", C, (18.6, 24), {"1": "REGOUT", "2": "GND"}),
    b("C4", "10n", "Device:C", C, (22.4, 23), {"1": "+1V8", "2": "GND"}),
    b("C5", "100n", "Device:C", C, (14.8, 21), {"1": "+1V8", "2": "GND"}, 90),
    b("C6", "2u2", "Device:C", C, (14.8, 17.5), {"1": "+1V8", "2": "GND"}, 90),
    b("U3", "AP2112K-1.8", "Regulator_Linear:AP2112K-1.8", "Package_TO_SOT_SMD:SOT-23-5", (8, 21),
      {"1": "+3V3", "2": "GND", "3": "+3V3", "5": "+1V8"}),
    b("C7", "1u", "Device:C", C, (8, 17.8), {"1": "+3V3", "2": "GND"}),
    b("C8", "1u", "Device:C", C, (8, 24.4), {"1": "+1V8", "2": "GND"}),
    b("Q1", "BSS138", "Transistor_FET:BSS138", "Package_TO_SOT_SMD:SOT-23", (23, 12), {"1": "+1V8", "2": "SCL_18", "3": "SCL"}),
    b("Q2", "BSS138", "Transistor_FET:BSS138", "Package_TO_SOT_SMD:SOT-23", (16, 12), {"1": "+1V8", "2": "SDA_18", "3": "SDA"}),
    b("R1", "4k7", "Device:R", R, (23, 8), {"1": "+1V8", "2": "SCL_18"}),
    b("R2", "4k7", "Device:R", R, (16, 8), {"1": "+1V8", "2": "SDA_18"}),
]
# Interruptor de 5 V del GPS: encendido por defecto (R4); GPS_EN en bajo lo apaga.
parts += [
    b("Q3", "AO3401A", "Transistor_FET:AO3401A", "Package_TO_SOT_SMD:SOT-23", (32, 21), {"1": "PGATE", "2": "+5V", "3": "GPS_5V"}),
    b("Q4", "BSS138", "Transistor_FET:BSS138", "Package_TO_SOT_SMD:SOT-23", (32, 27), {"1": "GPS_EN", "2": "GND", "3": "PGATE"}),
    b("R3", "100k", "Device:R", R, (32, 17), {"1": "+5V", "2": "PGATE"}),
    b("R4", "100k", "Device:R", R, (28, 27), {"1": "+3V3", "2": "GPS_EN"}),
    b("C9", "10u", "Device:C", C, (36.5, 25), {"1": "GPS_5V", "2": "GND"}, 90),
]
next(p for p in parts if p["ref"] == "U2")["modelo"] = ("ICM-20948.step", (0, 0, 0), (0, 0, 0))
parts += [b(f"TP{i}", n, "Connector:TestPoint", TP, (7 + 5 * i if i else 7, 39.5), {"1": n})
          for i, n in enumerate(("+3V3", "GND", "+1V8", "SCL", "SDA", "PPS", "INT"))]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("+3V3", "GND", "+5V"), 1)]
texts = [("GPS BE-180", 18, 16), ("TECSPACE", 18, 27), ("SENSORES revA", 18, 29)]

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sensores"), "sensores", (44, 44),
      parts, texts, [], radio=4, vias=[(3, 3), (41, 3), (3, 34), (41, 34)], pista=0.15, aislamiento=0.205)
