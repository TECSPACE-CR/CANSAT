"""PDS 44 x 44 mm: carga USB-C, batería 1S, medición (INA219), 3V3 (TPS631000) y 5 V (TPS61023).
Etapa 1: esquemático y colocación. El cobre de los reguladores se traza después."""
import os
from kicadgen import build

BUS = {1: "+3V3", 2: "GND", 3: "+5V", 4: "SCL", 6: "SDA", 11: "GND"}
socket = {str(13 - pin): net for pin, net in BUS.items()}  # mismo criterio que la OBCC

R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
CG = "Capacitor_SMD:C_0805_2012Metric"
TP = "TestPoint:TestPoint_Pad_D1.5mm"
L = "Inductor_SMD:L_Bourns-SRN4018"

def part(ref, value, sym, fp, at, nets, rot=0, **k):
    return dict(ref=ref, value=value, sym=sym, fp=fp, at=at, nets=nets, rot=rot, **k)
r = lambda ref, v, at, a, b, rot=0: part(ref, v, "Device:R", R, at, {"1": a, "2": b}, rot)
c = lambda ref, v, at, a, fp=C, rot=0: part(ref, v, "Device:C", fp, at, {"1": a, "2": "GND"}, rot)

usb = {n: "GND" for n in ("A1", "A12", "B1", "B12", "SH")}
usb.update({n: "VBUS" for n in ("A4", "A9", "B4", "B9")})
usb.update({"A5": "CC1", "B5": "CC2"})

parts = [
    part("J1", "Bus 2x6", "Connector_Generic:Conn_02x06_Odd_Even",
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 33.9), socket, 90),
    part("J2", "USB-C (carga)", "Connector:USB_C_Receptacle_USB2.0_16P",
         "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", (20, 4), usb, 180),
    r("R1", "5k1", (13, 9), "CC1", "GND"), r("R2", "5k1", (27, 9), "CC2", "GND"),
    part("U3", "MCP73831", "Battery_Management:MCP73831-2-OT", "Package_TO_SOT_SMD:SOT-23-5", (7, 7),
         {"1": "STAT", "2": "GND", "3": "BAT_P", "4": "VBUS", "5": "PROG"}),
    c("C1", "4u7", (7, 3.5), "VBUS", CG), c("C2", "4u7", (7, 10.5), "BAT_P", CG),
    r("R3", "2k0 (500 mA)", (3, 10), "PROG", "GND", 90),
    r("R4", "1k", (13, 6), "VBUS", "LED_A"),
    part("D1", "CARGA rojo", "Device:LED", "LED_SMD:LED_0603_1608Metric", (13, 3), {"1": "STAT", "2": "LED_A"}),
    part("J3", "Batería 1S JST PH", "Connector_Generic:Conn_01x02",
         "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal", (7.5, 18), {"1": "BAT_IN", "2": "GND"}, 270),
    part("Q1", "AO3401A (inversión)", "Transistor_FET:AO3401A", "Package_TO_SOT_SMD:SOT-23", (11.5, 14),
         {"1": "GND", "2": "BAT_P", "3": "BAT_IN"}),
    r("R5", "0R1 1 % 1206", (15.5, 18), "BAT_P", "VSYS", 90),
    part("U4", "INA219", "Sensor_Energy:INA219AxDCN", "Package_TO_SOT_SMD:SOT-23-8", (15.5, 13),
         {"1": "BAT_P", "2": "VSYS", "3": "GND", "4": "+3V3", "5": "SCL", "6": "SDA", "7": "GND", "8": "GND"}),
    c("C3", "100n", (20, 13), "+3V3"),
    part("SW1", "ON/OFF", "Switch:SW_SPDT", "Button_Switch_SMD:SW_SPDT_PCM12", (41.5, 8), {"1": "VSYS", "2": "EN", "3": "GND"}, 90),
    r("R6", "100k", (36, 8), "EN", "GND", 90),
    # 3V3: VFB 0,5 V -> 0,5 x (1 + 511/91) = 3,31 V
    part("U1", "TPS631000", "TEC:TPS631000", "Package_TO_SOT_SMD:SOT-583-8", (25, 18),
         {"1": "+3V3", "2": "LX2", "3": "LX1", "4": "VSYS", "5": "EN", "6": "GND", "7": "GND", "8": "FB33"}),
    part("L1", "1uH >3 A", "Device:L", L, (25, 23), {"1": "LX1", "2": "LX2"}),
    c("C4", "22u", (20.5, 19), "VSYS", CG, 90),
    c("C5", "22u", (29.5, 17), "+3V3", CG, 90), c("C6", "22u", (32, 17), "+3V3", CG, 90),
    r("R7", "511k", (29, 13), "+3V3", "FB33"), r("R8", "91k", (33, 13), "FB33", "GND"),
    # 5 V: VREF 0,595 V -> 0,595 x (1 + 732/100) = 4,95 V
    part("U2", "TPS61023", "TEC:TPS61023", "Package_TO_SOT_SMD:SOT-563", (35.5, 23),
         {"1": "FB5", "2": "EN", "3": "VSYS", "4": "GND", "5": "SW5", "6": "+5V"}),
    part("L2", "1uH >4 A", "Device:L", L, (35.5, 28), {"1": "VSYS", "2": "SW5"}),
    c("C7", "10u", (31, 24), "VSYS", CG, 90),
    c("C8", "22u", (39.5, 21), "+5V", CG, 90), c("C9", "22u", (42, 21), "+5V", CG, 90),
    r("R9", "732k", (39.5, 27), "+5V", "FB5", 90), r("R10", "100k", (41.8, 27), "FB5", "GND", 90),
    r("R11", "2k2", (33, 33), "+3V3", "LED_P"),
    part("D2", "ON verde", "Device:LED", "LED_SMD:LED_0603_1608Metric", (38, 33), {"1": "GND", "2": "LED_P"}),
]
parts += [part(f"TP{i}", n, "Connector:TestPoint", TP, (7 + 5 * i, 40), {"1": n}, atras=True)
          for i, n in enumerate(("VBUS", "BAT_P", "VSYS", "+3V3", "+5V", "GND", "EN"), 1)]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("GND", "VBUS", "VSYS"), 1)]
texts = [("+", 9.8, 17), ("TECSPACE", 8, 29), ("PDS revA", 8, 31.5), ("ON", 40, 3)]

POS = {"J2": (50, 62), "R1": (90, 55), "R2": (112, 55),
       "C1": (150, 62), "U3": (182, 62), "R3": (214, 62), "C2": (238, 62), "R4": (265, 50), "D1": (265, 82),
       "SW1": (320, 62), "R6": (355, 62),
       "J3": (45, 140), "Q1": (80, 140), "R5": (115, 140), "U4": (155, 140), "C3": (188, 140), "J1": (235, 140),
       "C4": (30, 215), "U1": (75, 215), "L1": (115, 215), "C5": (140, 215), "C6": (162, 215), "R7": (188, 205), "R8": (188, 235),
       "C7": (235, 215), "U2": (272, 215), "L2": (310, 215), "C8": (335, 215), "C9": (357, 215), "R9": (383, 205), "R10": (383, 235),
       "R11": (30, 260), "D2": (55, 260),
       **{f"TP{i}": (90 + 22 * i, 265) for i in range(1, 8)},
       "#FLG1": (355, 140), "#FLG2": (375, 140), "#FLG3": (395, 140)}
HOJA = dict(titulo="PDS: carga, batería, medición, 3V3 y 5 V", pos=POS, bloques=[
    ("Entrada USB-C", 25, 30), ("Cargador (500 mA)", 140, 30), ("Encendido", 308, 30),
    ("Batería, protección y medición (0x40)", 25, 112), ("Bus a la trasera", 215, 112),
    ("3V3: buck-boost TPS631000", 25, 186), ("5 V: elevador TPS61023", 222, 186), ("Indicador y puntos de prueba", 25, 245)])

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pds"), "pds", (44, 44),
      parts, texts, [], radio=4, hoja=HOJA, rutear=False)
