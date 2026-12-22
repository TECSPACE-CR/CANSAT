"""Placa trasera 65 x 28 mm: 3 ranuras 2x6 de 2 mm, servo y puntos de prueba."""
import os
from kicadgen import build, m3

BUS = {"1": "+3V3", "2": "GND", "3": "+5V", "4": "SCL", "6": "SDA", "7": "GPS_EN",
       "8": "PWM", "9": "OBC_TX", "10": "GPS_TX", "11": "GND"}
parts = []
for i, x in enumerate((12, 23.6, 35.2)):
    parts.append(dict(ref=f"J{i+1}", value=f"Ranura {i+1}", sym="Connector_Generic:Conn_02x06_Odd_Even",
                      fp="Connector_PinHeader_2.00mm:PinHeader_2x06_P2.00mm_Vertical", at=(x, 9), nets=BUS))
for p in parts:  # las ranuras toman GND por pista, no por el plano
    p["sin_plano"] = ("2", "11")
parts += [
    dict(ref="J4", value="Servo", sym="Connector_Generic:Conn_01x03",
         fp="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", at=(53, 5),
         nets={"1": "PWM", "2": "+5V", "3": "GND"}),
    dict(ref="C1", value="220u 10V", sym="Device:C_Polarized",
         fp="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", at=(52.5, 17), nets={"1": "+5V", "2": "GND"}),
]
TP = ["+3V3", "+5V", "GND", "SCL", "SDA", "OBC_TX", "GPS_TX", "PWM", "GPS_EN"]
for i, n in enumerate(TP):
    x, y = (42.4, 7 + 3.5 * i) if i < 5 else (46.6, 8.75 + 3.5 * (i - 5))
    parts.append(dict(ref=f"TP{i+1}", value=n, sym="Connector:TestPoint",
                      fp="TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm", at=(x, y), nets={"1": n}))
parts += m3([(4, 9), (4, 19), (61, 9), (61, 19)])
texts = [("CanSat TECSPACE  BP revB", 26, 3), ("S1", 13, 6.5), ("S2", 24.6, 6.5), ("S3", 36.2, 6.5),
         ("SERVO", 53, 2.6), ("S", 50.2, 5), ("+", 50.2, 7.54), ("-", 50.2, 10.08)]
for i, n in enumerate(TP):
    x, y = (42.4, 5.2 + 3.5 * i) if i < 5 else (46.6, 6.9 + 3.5 * (i - 5))
    texts.append((n.replace("OBC_", "").replace("GPS_TX", "RX").replace("GPS_EN", "EN"), x, y))

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trasera"), "trasera", (65, 28),
      parts, texts, ["+3V3", "+5V", "GND"], vias=[(2, 2), (2, 26), (17.8, 2), (17.8, 26), (29.4, 26), (40, 2), (40, 26), (57, 2), (57, 26), (63, 2), (63, 26)],
      sin_cobre=[(0, 0, 65, 0.5), (0, 27.5, 65, 28)])
