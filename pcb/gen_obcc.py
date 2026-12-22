"""OBCC 44 x 44 mm: XIAO ESP32-S3 en zócalos, RFM95W-915, antena de alambre y zócalo acodado al bus."""
import os
from kicadgen import build

BUS = {1: "+3V3", 2: "GND", 3: "+5V", 4: "SCL", 6: "SDA", 7: "GPS_EN",
       8: "PWM", 9: "OBC_TX", 10: "GPS_TX", 11: "GND"}
# Zócalo acodado girado 90° con el cuerpo hacia el borde inferior y la cara F mirando a +x de la trasera:
# la fila cercana a la placa toca los pines impares, así que el pad n de la huella es el pin 13-n del bus.
socket = {str(13 - pin): net for pin, net in BUS.items()}

R = "Resistor_SMD:R_0805_2012Metric"
C = "Capacitor_SMD:C_0805_2012Metric"
TP = "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"
XIAO = "Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical"

def part(ref, value, sym, fp, at, nets, rot=0, **k):
    return dict(ref=ref, value=value, sym=sym, fp=fp, at=at, nets=nets, rot=rot, **k)

parts = [
    part("J1", "Bus 2x6", "Connector_Generic:Conn_02x06_Odd_Even",
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 33.9), socket, 90,
         sin_plano=("11", "2")),
    part("J2", "XIAO D0-D6", "Connector_Generic:Conn_01x07", XIAO, (5, 5),
         {"1": "PWM", "2": "GPS_EN", "3": "DIO0", "4": "NSS", "5": "SDA", "6": "SCL", "7": "OBC_TX"}),
    part("J3", "XIAO 5V-D7", "Connector_Generic:Conn_01x07", XIAO, (20.24, 5),
         {"1": "XIAO_5V", "2": "GND", "4": "MOSI", "5": "MISO", "6": "SCK", "7": "GPS_TX"}),
    part("U1", "RFM95W-915S2", "RF_Module:RFM95W-915S2", "RF_Module:HOPERF_RFM9XW_SMD", (32.5, 13),
         {"1": "GND", "2": "MISO", "3": "MOSI", "4": "SCK", "5": "NSS", "6": "RESET", "8": "GND",
          "9": "ANT", "10": "GND", "13": "+3V3", "14": "DIO0"}),
    part("TP1", "ANT 81,4 mm", "Connector:TestPoint", TP, (40.5, 25), {"1": "ANT"}),
    part("TP2", "RESET", "Connector:TestPoint", TP, (24, 25), {"1": "RESET"}),
    part("TP3", "DIO0", "Connector:TestPoint", TP, (24, 29.5), {"1": "DIO0"}),
    part("D1", "SS14", "Device:D_Schottky", "Diode_SMD:D_SMA", (8, 26), {"1": "XIAO_5V", "2": "+5V"}),
    part("C3", "10u", "Device:C", C, (13.5, 26), {"1": "XIAO_5V", "2": "GND"}, 90),
    part("C1", "10u", "Device:C", C, (37, 25), {"1": "+3V3", "2": "GND"}, 90),
    part("C2", "100n", "Device:C", C, (34, 25), {"1": "+3V3", "2": "GND"}, 90),
    part("R1", "4k7", "Device:R", R, (8, 31), {"1": "+3V3", "2": "SCL"}),
    part("R2", "4k7", "Device:R", R, (8, 34), {"1": "+3V3", "2": "SDA"}),
]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("+3V3", "GND"), 1)]
texts = [("USB", 12.6, 2), ("TECSPACE", 36.5, 34), ("OBCC revA", 36.5, 36), ("ANT", 40.5, 28),
         ("RST", 27.5, 25), ("DIO0", 27.8, 29.5), ("915 MHz", 32.5, 2.8)]

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "obcc"), "obcc", (44, 44),
      parts, texts, ["+3V3", "+5V", "XIAO_5V", "GND", "ANT"], chaflan=3)
