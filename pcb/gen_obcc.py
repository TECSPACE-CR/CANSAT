"""OBCC 44 x 44 mm: XIAO ESP32-S3 soldado en la cara F, RFM95W-915 en la B, antena de resorte y zócalo acodado al bus."""
import os
from kicadgen import ESQUINAS, build, m3

BUS = {1: "+3V3", 2: "GND", 3: "+5V", 4: "SCL", 6: "SDA", 7: "GPS_EN",
       8: "PWM", 9: "OBC_TX", 10: "GPS_TX", 11: "GND"}
# Zócalo acodado girado 90° con el cuerpo hacia el borde inferior y la cara F mirando a +x de la trasera:
# la fila cercana a la placa toca los pines impares, así que el pad n de la huella es el pin 13-n del bus.
socket = {str(13 - pin): net for pin, net in BUS.items()}

R = "Resistor_SMD:R_0805_2012Metric"
C = "Capacitor_SMD:C_0805_2012Metric"
R06 = "Resistor_SMD:R_0603_1608Metric"
TP = "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"
XIAO = "Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical"

def part(ref, value, sym, fp, at, nets, rot=0, **k):
    return dict(ref=ref, value=value, sym=sym, fp=fp, at=at, nets=nets, rot=rot, **k)

parts = [
    part("J1", "Bus 2x6", "Connector_Generic:Conn_02x06_Odd_Even",
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 35.4), socket, 90,
         sin_plano=("11", "2")),
    part("A1", "XIAO ESP32-S3", "Connector_Generic:Conn_01x14", "XIAO:XIAO-ESP32-S3-SMD", (13.08, 23.5),
         {"1": "PWM", "2": "GPS_EN", "3": "DIO0", "4": "NSS", "5": "SDA", "6": "SCL", "7": "OBC_TX",
          "8": "GPS_TX", "9": "SCK", "10": "MISO", "11": "MOSI", "13": "GND", "14": "XIAO_5V"},
         modelo=("XIAO-ESP32S3.step", (15.03, 8.70, 0.25), (-90, 0, -90))),
    part("U1", "RFM95W-915S2", "RF_Module:RFM95W-915S2", "RF_Module:HOPERF_RFM9XW_SMD", (22, 14),
         {"1": "GND", "2": "MISO", "3": "MOSI", "4": "SCK", "5": "NSS", "6": "RESET", "8": "GND",
          "9": "ANT_RF", "10": "GND", "13": "+3V3", "14": "DIO0"}, atras=True, modelo=("RFM95_LoRa_Fusion.step", (-8, 8, 0), (-90, 0, 0))),
    part("TP1", "Antena de resorte", "Connector:TestPoint", TP, (3, 21.05), {"1": "ANT"},
         modelo=("antena_vertical.step", (0, 0, 0), (0, 0, 0))),
    # Red pi de la antena: de fábrica solo el puente R3; R4 y R5 se montan tras medir con VNA.
    part("R3", "0R", "Device:R", R06, (9.35, 21.05), {"1": "ANT_RF", "2": "ANT"}, atras=True),
    part("R4", "DNP", "Device:R", R06, (7.1, 20.22), {"1": "ANT", "2": "GND"}, 90, atras=True, dnp=True),
    part("R5", "DNP", "Device:R", R06, (11.6, 20.22), {"1": "ANT_RF", "2": "GND"}, 90, atras=True, dnp=True),
    part("TP2", "RESET", "Connector:TestPoint", TP, (33, 27), {"1": "RESET"}),
    part("TP3", "DIO0", "Connector:TestPoint", TP, (33, 31), {"1": "DIO0"}),
    part("D1", "SS14", "Device:D_Schottky", "Diode_SMD:D_SMA", (37, 12), {"1": "XIAO_5V", "2": "+5V"}, 90),
    part("C3", "10u", "Device:C", C, (37, 18.5), {"1": "XIAO_5V", "2": "GND"}, 90),
    part("C1", "10u", "Device:C", C, (9.5, 11), {"1": "+3V3", "2": "GND"}, atras=True),
    part("C2", "100n", "Device:C", C, (9.5, 14), {"1": "+3V3", "2": "GND"}, atras=True),
    part("R1", "4k7", "Device:R", R, (14, 28), {"1": "+3V3", "2": "SCL"}),
    part("R2", "4k7", "Device:R", R, (14, 31), {"1": "+3V3", "2": "SDA"}),
]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("+3V3", "GND"), 1)]
# La antena sale en vertical por fuera del borde izquierdo, lejos de la trasera.
parts += m3(ESQUINAS)
texts = [("USB", 22, 1.7), ("OBCC revB", 37.5, 35.6), ("ANT", 3, 24),
         ("RST", 36.6, 27), ("DIO0", 36.9, 30.6)]

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "obcc"), "obcc", (44, 44),
      parts, texts, ["+3V3", "+5V", "XIAO_5V", "GND", "ANT", "ANT_RF"], radio=4,
      sin_relleno=[(0, 12, 5.6, 30)], vias=[(7.1, 18.1), (10.05, 19.45)],
      marca=dict(logo=(23.7, 26.3, 14), autor=(23.7, 29.3), beta=(23.7, 31.7)))
