"""Sensores 44 x 44 mm: BME280 e ICM-20948 como chips, conector del GPS Beitian BE-180 y zócalo acodado al bus.
Todo el SMD va en la cara B; la cara F lleva el conector y el módulo GPS (18 x 18 mm, componentes hacia arriba)."""
import os
from kicadgen import ESQUINAS, build, m3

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
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 35.4), socket, 90,
         sin_plano=("11", "2")),
    # GPS: 1 EN, 2 GND, 3 RX, 4 TX, 5 VCC, 6 PPS (hoja de datos VK2828U7G5LF v1.0)
    # Acodado THT en la cara F, boca hacia el GPS (solo 3D), centrado en (18, 16).
    # BE-180: GND, RX, TX y VCC (5 V conmutado) en los pines 2 a 5; 1 y 6 quedan para un GPS con EN y PPS.
    part("J2", "GPS JST PH 6", "Connector_Generic:Conn_01x06", "Connector_JST:JST_PH_S6B-PH-K_1x06_P2.00mm_Horizontal",
         (42.2, 12), sin_plano=("2",), nets={"1": "GPS_EN", "2": "GND", "3": "OBC_TX", "4": "GPS_TX", "5": "GPS_5V", "6": "PPS"}, rot=270,
         modelos_extra=[("BE-180.step", (13, -15.2, 2.9), (0, 0, 180))]),
    b("U1", "BME280", "Sensor:BME280", "Package_LGA:Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering", (10, 5.5),
      {"1": "GND", "2": "+3V3", "3": "SDA", "4": "SCL", "5": "GND", "6": "+3V3", "7": "GND", "8": "+3V3"}),
    b("C1", "100n", "Device:C", C, (10, 2.3), {"1": "+3V3", "2": "GND"}),
    b("C2", "100n", "Device:C", C, (10, 8.9), {"1": "+3V3", "2": "GND"}),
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
parts += [b(f"TP{i}", n, "Connector:TestPoint", TP, (10 + 4 * i, 39.5), {"1": n})
          for i, n in enumerate(("+3V3", "GND", "+1V8", "SCL", "SDA", "PPS", "INT"))]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("+3V3", "GND", "+5V"), 1)]
parts += m3(ESQUINAS)
texts = [("GPS BE-180", 18, 16), ("SENSORES revB", 19, 32.4)]

HOJA = dict(titulo="Sensores: IMU, presión y GPS", bloques=[
    ("Bus a la trasera", 25, 30), ("Regulador 1,8 V", 110, 30), ("Traductor I2C 3V3 / 1V8", 212, 30),
    ("Presión y temperatura (0x76)", 305, 30), ("IMU (0x68)", 25, 110), ("Puntos de prueba", 262, 118),
    ("GPS: interruptor de 5 V y conector", 25, 195)],
    pos={"J1": (55, 62), "C7": (118, 62), "U3": (150, 62), "C8": (182, 62),
         "R1": (228, 47), "Q1": (228, 94), "R2": (268, 47), "Q2": (268, 94),
         "U1": (328, 62), "C1": (368, 62), "C2": (392, 62),
         "U2": (65, 150), "C3": (125, 150), "C4": (152, 150), "C5": (179, 150), "C6": (206, 150),
         "TP0": (272, 130), "TP1": (297, 130), "TP2": (322, 130), "TP3": (347, 130), "TP4": (372, 130),
         "TP5": (272, 170), "TP6": (297, 170), "#FLG1": (330, 170), "#FLG2": (355, 170), "#FLG3": (380, 170),
         "R4": (45, 232), "Q4": (85, 232), "R3": (130, 222), "Q3": (170, 232), "C9": (210, 232), "J2": (262, 232), **{f"H{i}": (300 + 20 * i, 232) for i in range(1, 5)}})

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sensores"), "sensores", (44, 44),
      parts, texts, [], radio=4, hoja=HOJA, sin_relleno=[(0, 12, 3, 30)], vias=[(2, 10), (34, 2.5), (3, 33), (41, 33)], pista=0.15, aislamiento=0.205,
      marca=dict(logo=(22, 27.4, 18), autor=(22, 30.4), beta=(30, 32.4)))
