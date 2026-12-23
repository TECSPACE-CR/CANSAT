"""PDS 44 x 44 mm: carga USB-C, batería 1S (llega por el bus), medición (INA219), 3V3 (TPS631000) y 5 V (TPS61023).
La potencia va trazada a mano (PISTAS); Freerouting solo rutea las señales."""
import os
from kicadgen import ESQUINAS, build, m3

BUS = {1: "+3V3", 2: "GND", 3: "+5V", 4: "SCL", 5: "BAT_IN", 6: "SDA", 11: "GND", 12: "BAT_IN"}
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
         "Connector_PinSocket_2.00mm:PinSocket_2x06_P2.00mm_Horizontal", (17, 35.4), socket, 90, sin_plano=("11", "2")),
    part("J2", "USB-C (carga)", "Connector:USB_C_Receptacle_USB2.0_16P",
         "Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A", (20, 4), usb, 180, recortar=("A1", "A12", "B1", "B12"), modelo=("USB_C.step", (0, 0, 0), (0, 0, 0))),
    r("R1", "5k1", (13, 9), "CC1", "GND"), r("R2", "5k1", (27, 9), "CC2", "GND"),
    part("U3", "MCP73831", "Battery_Management:MCP73831-2-OT", "Package_TO_SOT_SMD:SOT-23-5", (7, 11),
         {"1": "STAT", "2": "GND", "3": "BAT_P", "4": "VBUS", "5": "PROG"}),
    c("C1", "4u7", (10.3, 12.6), "VBUS", CG, rot=270), c("C2", "4u7", (7, 14.2), "BAT_P", CG),
    r("R3", "2k0 (500 mA)", (9.6, 8.2), "PROG", "GND"),
    r("R4", "1k", (13, 6), "VBUS", "LED_A"),
    part("D1", "CARGA rojo", "Device:LED", "LED_SMD:LED_0603_1608Metric", (13, 3), {"1": "STAT", "2": "LED_A"}),
    part("Q1", "AO3401A (inversión)", "Transistor_FET:AO3401A", "Package_TO_SOT_SMD:SOT-23", (11.5, 17),
         {"1": "GND", "2": "BAT_P", "3": "BAT_IN"}, rot=180),
    r("R5", "0R1 1 % 1206", (15.5, 18), "BAT_P", "VSYS", rot=270),
    part("U4", "INA219", "Sensor_Energy:INA219AxDCN", "Package_TO_SOT_SMD:SOT-23-8", (15.5, 13),
         {"1": "BAT_P", "2": "VSYS", "3": "GND", "4": "+3V3", "5": "SCL", "6": "SDA", "7": "GND", "8": "GND"}),
    c("C3", "100n", (20, 13), "+3V3"),
    part("SW1", "ON/OFF", "Switch:SW_SPDT", "Button_Switch_SMD:SW_SPDT_PCM12", (41.5, 13.5), {"1": "VSYS", "2": "EN", "3": "GND"}, 90),
    r("R6", "100k", (36, 13.5), "EN", "GND", 90),
    # 3V3: VFB 0,5 V -> 0,5 x (1 + 511/91) = 3,31 V
    part("U1", "TPS631000", "TEC:TPS631000", "Package_TO_SOT_SMD:SOT-583-8", (26, 19),
         {"1": "+3V3", "2": "LX2", "3": "LX1", "4": "VSYS", "5": "EN", "6": "GND", "7": "GND", "8": "FB33"}),
    part("L1", "1uH >3 A", "Device:L", L, (22, 19), {"1": "LX2", "2": "LX1"}, rot=270),
    c("C4", "22u", (26.2, 21.3), "VSYS", CG, rot=0),
    c("C5", "22u", (26.2, 16.7), "+3V3", CG, rot=0), c("C6", "22u", (26.2, 14.6), "+3V3", CG, rot=0),
    r("R7", "511k", (29.6, 17.0), "+3V3", "FB33", rot=90), r("R8", "91k", (29.6, 20.4), "FB33", "GND", rot=90),
    # 5 V: VREF 0,595 V -> 0,595 x (1 + 732/100) = 4,95 V
    part("U2", "TPS61023", "TEC:TPS61023", "Package_TO_SOT_SMD:SOT-563", (33.5, 26),
         {"1": "FB5", "2": "EN", "3": "VSYS", "4": "GND", "5": "SW5", "6": "+5V"}),
    part("L2", "1uH >4 A", "Device:L", L, (33.5, 29.8), {"1": "VSYS", "2": "SW5"}, rot=0),
    c("C7", "10u", (30.6, 25.6), "VSYS", CG, rot=90),
    c("C8", "22u", (35.9, 25.75), "+5V", CG, rot=270), c("C9", "22u", (37.9, 25.75), "+5V", CG, rot=270),
    r("R9", "732k", (31.5, 22.85), "+5V", "FB5", rot=0), r("R10", "100k", (34.6, 22.85), "FB5", "GND", rot=0),
    r("R11", "2k2", (33, 34.5), "+3V3", "LED_P"),
    part("D2", "ON verde", "Device:LED", "LED_SMD:LED_0603_1608Metric", (38, 34.5), {"1": "GND", "2": "LED_P"}),
]
parts += [part(f"TP{i}", n, "Connector:TestPoint", TP, (6 + 4 * i, 41.3), {"1": n}, atras=True)
          for i, n in enumerate(("VBUS", "BAT_P", "VSYS", "+3V3", "+5V", "GND", "EN"), 1)]
parts += [part(f"#FLG{i}", "PWR_FLAG", "power:PWR_FLAG", "", (0, 0), {"1": n}) for i, n in enumerate(("GND", "VBUS", "VSYS"), 1)]
parts += m3(ESQUINAS)
texts = [("PDS revC", 8, 31.8), ("ON", 37, 9.5)]

POS = {"J2": (50, 62), "R1": (90, 55), "R2": (112, 55),
       "C1": (150, 62), "U3": (182, 62), "R3": (214, 62), "C2": (238, 62), "R4": (265, 50), "D1": (265, 82),
       "SW1": (320, 62), "R6": (355, 62),
       "Q1": (60, 140), "R5": (115, 140), "U4": (155, 140), "C3": (188, 140), "J1": (235, 140),
       "C4": (30, 215), "U1": (75, 215), "L1": (115, 215), "C5": (140, 215), "C6": (162, 215), "R7": (188, 205), "R8": (188, 235),
       "C7": (235, 215), "U2": (272, 215), "L2": (310, 215), "C8": (335, 215), "C9": (357, 215), "R9": (383, 205), "R10": (383, 235),
       "R11": (30, 260), "D2": (55, 260),
       **{f"TP{i}": (90 + 22 * i, 265) for i in range(1, 8)},
       **{f"H{i}": (270 + 20 * i, 265) for i in range(1, 5)},
       "#FLG1": (355, 140), "#FLG2": (375, 140), "#FLG3": (395, 140)}
HOJA = dict(titulo="PDS: carga, batería, medición, 3V3 y 5 V", pos=POS, bloques=[
    ("Entrada USB-C", 25, 30), ("Cargador (500 mA)", 140, 30), ("Encendido", 308, 30),
    ("Batería, protección y medición (0x40)", 25, 112), ("Bus a la trasera", 215, 112),
    ("3V3: buck-boost TPS631000", 25, 186), ("5 V: elevador TPS61023", 222, 186), ("Indicador y puntos de prueba", 25, 245)])

PISTAS = [
    # LX y SW: cuello corto en el pad y ancho hasta la bobina
    ("LX2", 0.3, "F", [(25.26, 18.75), (24.6, 18.75), (23.7, 17.9)]), ("LX2", 1.0, "F", [(23.7, 17.9), (22.6, 17.47)]),
    ("LX1", 0.3, "F", [(25.26, 19.25), (24.6, 19.25), (23.7, 20.1)]), ("LX1", 1.0, "F", [(23.7, 20.1), (22.6, 20.53)]),
    # SW5 pasa por debajo del chip, como en la figura 10-1 de TI, para no cortar la tierra hacia C8 y C9
    ("SW5", 0.3, "F", [(34.21, 26.0), (33.5, 26.0), (33.5, 27.4)]), ("SW5", 0.8, "F", [(33.5, 27.55), (35.03, 29.0)]),
    # 3V3: salida del TPS631000 y bajada por la cara B hasta el zócalo
    ("+3V3", 0.3, "F", [(25.26, 18.25), (25.26, 17.6)]), ("+3V3", 0.9, "F", [(25.26, 17.6), (25.25, 16.7), (25.25, 14.6), (24.0, 14.9), (24.0, 13.9)]),
    ("+3V3", 1.0, "B", [(24.0, 13.9), (24.0, 14.9), (24.0, 32.0), (28.6, 32.0), (28.6, 37.4), (27.0, 37.4)]),
    # 5 V: salida del TPS61023 y bajada por la cara B
    ("+5V", 0.3, "F", [(34.21, 25.5), (34.9, 25.15)]), ("+5V", 0.45, "F", [(34.9, 25.15), (35.9, 25.05)]),
    ("+5V", 0.8, "F", [(35.9, 25.05), (37.9, 25.05), (40.6, 25.05), (40.6, 24.0)]),
    ("+5V", 1.0, "B", [(40.6, 24.0), (40.6, 25.05), (40.6, 31.0), (35.2, 36.4), (35.2, 39.4), (25.0, 39.4), (25.0, 37.4)]),
    # VSYS: del shunt a las entradas de los dos reguladores
    ("VSYS", 1.2, "F", [(15.5, 18.83), (15.5, 23.5), (25.25, 23.5), (29.0, 23.5), (29.0, 28.0), (30.8, 28.0), (30.8, 26.55)]),
    ("VSYS", 0.9, "F", [(25.25, 23.5), (25.25, 21.3)]), ("VSYS", 0.3, "F", [(25.25, 21.3), (25.26, 19.75)]),
    ("VSYS", 0.3, "F", [(32.79, 26.5), (31.7, 26.5)]), ("VSYS", 0.9, "F", [(31.7, 26.5), (30.6, 26.55)]),
    ("EN", 0.2, "F", [(32.79, 26.0), (32.2, 26.0), (31.9, 25.4)]),
    ("VSYS", 1.0, "F", [(30.8, 28.0), (31.97, 29.3)]),
    # Batería: pines 5 y 12 del bus, protección y shunt; rama de carga al MCP73831
    ("BAT_IN", 1.2, "F", [(17.0, 35.4), (14.8, 35.4), (14.8, 31.3), (10.56, 27.0), (10.56, 17.0)]),
    ("BAT_IN", 1.0, "F", [(23.0, 37.4), (23.0, 39.1), (14.8, 39.1), (14.8, 35.4)]),
    # Retorno de la batería: los dos GND del zócalo entran al plano por cobre ancho
    ("GND", 1.0, "B", [(17.0, 37.4), (13.2, 37.4)]), ("GND", 1.0, "F", [(27.0, 35.4), (27.0, 33.2)]),
    ("BAT_P", 1.0, "F", [(12.44, 16.05), (14.2, 16.05), (15.5, 17.17)]),
    ("BAT_P", 0.6, "F", [(5.86, 11.95), (6.05, 14.2), (6.05, 15.7), (11.2, 15.7), (12.44, 16.05)]),
]
VIAS = [(31.9, 25.4, "EN"), (24.0, 14.9, "+3V3"), (24.0, 13.9, "+3V3"), (24.9, 13.9, "+3V3"), (40.6, 25.05, "+5V"), (40.6, 24.0, "+5V"), (39.8, 24.0, "+5V"),
        (28.2, 16.7), (28.2, 14.6), (28.1, 21.3), (27.7, 19.0), (31.9, 24.3), (35.0, 27.5),
        (36.8, 28.3), (37.8, 28.3), (38.8, 28.3),
        (18.5, 16.0), (18.5, 21.8), (20.5, 25.5)]  # las tres últimas unen el plano encerrado por VSYS
PISTAS += [(red, 0.6, capa, pts) for capa in "FB" for red, pts in (("+3V3", [(24.0, 13.9), (24.9, 13.9)]), ("+5V", [(40.6, 24.0), (39.8, 24.0)]))]

build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pds"), "pds", (44, 44),
      parts, texts, ["VBUS"], radio=4, hoja=HOJA, pistas=PISTAS, vias=VIAS, ancho=0.5,
      pista=0.2, aislamiento=0.2,
      marca=dict(logo=(11, 26, 18), autor=(9.5, 29.4), beta=(16.5, 32.5)))
