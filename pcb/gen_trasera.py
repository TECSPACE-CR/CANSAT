"""Placa trasera 100 x 28 mm: 3 ranuras 2x6 de 2 mm, servo, final de carrera y puntos de prueba."""
import os
from kicadgen import build

BUS = {"1": "+3V3", "2": "GND", "3": "+5V", "4": "SCL", "6": "SDA", "7": "PDM_FB",
       "8": "PWM", "9": "OBC_TX", "10": "GPS_TX", "11": "GND"}
parts = []
for i, x in enumerate((12, 36, 60)):
    parts.append(dict(ref=f"J{i+1}", value=f"Ranura {i+1}", sym="Connector_Generic:Conn_02x06_Odd_Even",
                      fp="Connector_PinHeader_2.00mm:PinHeader_2x06_P2.00mm_Vertical", at=(x, 9), nets=BUS))
for p in parts:  # las ranuras toman GND por pista, no por el plano
    p["sin_plano"] = ("2", "11")
parts += [
    dict(ref="J4", value="Servo", sym="Connector_Generic:Conn_01x03",
         fp="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", at=(75, 5),
         nets={"1": "PWM", "2": "+5V", "3": "GND"}),
    dict(ref="J5", value="Fin de carrera", sym="Connector_Generic:Conn_01x02",
         fp="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", at=(75, 19), rot=270,
         nets={"1": "PDM_FB", "2": "GND"}),
    dict(ref="C1", value="220u 10V", sym="Device:C_Polarized",
         fp="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", at=(68, 14), nets={"1": "+5V", "2": "GND"}),
]
TP = ["+3V3", "+5V", "GND", "SCL", "SDA", "OBC_TX", "GPS_TX", "PWM", "PDM_FB"]
for i, n in enumerate(TP):
    x, y = (88, 7 + 3.5 * i) if i < 5 else (95, 8.75 + 3.5 * (i - 5))
    parts.append(dict(ref=f"TP{i+1}", value=n, sym="Connector:TestPoint",
                      fp="TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm", at=(x, y), nets={"1": n}))
for i, at in enumerate([(3, 3), (3, 25), (97, 3), (97, 25)]):
    parts.append(dict(ref=f"H{i+1}", value="M2", sym="Mechanical:MountingHole",
                      fp="MountingHole:MountingHole_2.2mm_M2", at=at, nets={}))
texts = [("CanSat TECSPACE  BP revA", 37, 3), ("S1", 13, 6.5), ("S2", 37, 6.5), ("S3", 61, 6.5),
         ("SERVO", 75, 2.6), ("S", 72.2, 5), ("+", 72.2, 7.54), ("-", 72.2, 10.08), ("FIN", 75, 24.5)]
for i, n in enumerate(TP):
    x, y = (84.8, 7 + 3.5 * i) if i < 5 else (95, 6.9 + 3.5 * (i - 5))
    texts.append((n.replace("OBC_", "").replace("GPS_TX", "RX").replace("PDM_", ""), x, y))

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trasera"), "trasera", (100, 28),
      parts, texts, ["+3V3", "+5V", "GND"])
