"""Generate the LTspice .asc/.asy and KiCad .kicad_sch for the LM386 preamp
from a single netlist, so all three stay in sync. Usage: python3 gen.py <repo>"""
import sys, uuid, os, json

REPO = sys.argv[1]

# ---------------------------------------------------------------- netlist
# LTspice parts (simulation view, includes pickup/amp models + pot halves)
LT = [
    # name, symbol, value, value2, nets (in symbol pin order)
    # --- guitar + cable model (not real parts) ---
    ("Vgtr", "voltage", "SINE(0 0.1 440)", "AC 1", ["SRC", "0"]),
    ("Rpu",  "res",  "6.5k", None, ["SRC", "P1"]),
    ("Lpu",  "ind",  "2.5",  None, ["P1", "IN"]),
    ("Ccab", "cap",  "470p", None, ["IN", "0"]),
    # --- kit parts ---
    ("RV1a", "res",  "{Rvol*(1-vol)+1}", None, ["IN", "VW"]),   # VOLUME A10k
    ("RV1b", "res",  "{Rvol*vol+1}",     None, ["VW", "0"]),
    ("C3",   "polcap", "10u", None, ["G1", "GX"]),                    # gain cap
    ("RV2",  "res",  "{1k*(1-gpos)+1}", None, ["GX", "G8"]),    # GAIN B1k (rheostat)
    ("C4",   "polcap", "10u", None, ["BYP", "0"]),                    # pin 7 bypass
    ("R1",   "res",  "10",   None, ["OUT", "ZB"]),                    # Zobel
    ("C2",   "cap",  "47n",  None, ["ZB", "0"]),
    ("C6",   "polcap", "220u", None, ["OUT", "OAC"]),                 # output coupling
    # --- add-on (not in kit): LEVEL pot as load/attenuator ---
    ("RV3a", "res",  "{10k*(1-lvl)+1}", None, ["OAC", "OW"]),
    ("RV3b", "res",  "{10k*lvl+1}",     None, ["OW", "0"]),
    ("Rkatana", "res", "1Meg", None, ["OW", "0"]),                    # amp input model
    # --- power ---
    ("V1",   "voltage", "9", None, ["VIN", "0"]),
    ("D1",   "diode", "1N4148", None, ["VIN", "V9"]),
    ("C5",   "polcap", "10u", None, ["V9", "0"]),
    ("C1",   "cap",  "100n", None, ["V9", "0"]),
    # LM386 pins 1..8
    ("U1", "LM386", "LM386", None, ["G1", "0", "VW", "0", "OUT", "V9", "BYP", "G8"]),
]

# LTspice symbol pin offsets at R0, and stub direction (dx,dy)
LTPINS = {
    "res":     [((16, 16), (0, -16)), ((16, 96), (0, 16))],
    "ind":     [((16, 16), (0, -16)), ((16, 96), (0, 16))],
    "cap":     [((16, 0), (0, -16)),  ((16, 64), (0, 16))],
    "polcap":  [((16, 0), (0, -16)),  ((16, 64), (0, 16))],
    "diode":   [((16, 0), (0, -16)),  ((16, 64), (0, 16))],
    "voltage": [((0, 16), (0, -16)),  ((0, 96), (0, 16))],
    "LM386": [((-32, -80), (0, -16)), ((-64, 32), (-32, 0)), ((-64, -32), (-32, 0)),
              ((0, 80), (0, 16)), ((64, 0), (32, 0)), ((32, -80), (0, -16)),
              ((32, 80), (0, 16)), ((0, -80), (0, -16))],
}


def write_ltspice():
    d = os.path.join(REPO, "ltspice")
    out = ["Version 4", "SHEET 1 2400 1200"]
    # layout: rows of parts
    order = ["Vgtr", "Rpu", "Lpu", "Ccab", "RV1a", "RV1b",
             "U1", "C3", "RV2", "C4", "R1", "C2", "C6", "RV3a", "RV3b", "Rkatana",
             "V1", "D1", "C5", "C1"]
    pos = {}
    x, y = 0, 0
    for n in order:
        if n == "U1":
            x, y = 64, 400
        if n == "C3":
            x, y = 320, 400
        if n == "V1":
            x, y = 0, 720
        pos[n] = (x, y)
        x += 160 if n != "U1" else 0
        if n == "RV1b":
            pass
    parts = {p[0]: p for p in LT}
    wires, flags, syms = [], [], []
    for n in order:
        name, sym, val, val2, nets = parts[n]
        sx, sy = pos[n]
        syms.append(f"SYMBOL {sym} {sx} {sy} R0")
        syms.append(f"SYMATTR InstName {name}")
        syms.append(f"SYMATTR Value {val}")
        if val2:
            syms.append(f"SYMATTR Value2 {val2}")
        for (pin, stub), net in zip(LTPINS[sym], nets):
            px, py = sx + pin[0], sy + pin[1]
            ex, ey = px + stub[0], py + stub[1]
            wires.append(f"WIRE {px} {py} {ex} {ey}")
            flags.append(f"FLAG {ex} {ey} {net}")
    out += wires + flags + syms
    texts = [
        "TEXT 0 -120 Left 2 ;LM386 Audio Amplifier kit as a guitar preamp for Boss Katana -- kit reference designators -- nets joined by name labels",
        "TEXT 0 -88 Left 2 ;Pots are split into two resistors: vol, lvl, gpos = 0..1 (knob position). Vgtr+Rpu+Lpu+Ccab = guitar pickup + cable. Rkatana = amp input. RV3 (LEVEL) is an add-on, not in the kit. Try Rvol=100k/250k to hear the effect of the volume pot on tone.",
        "TEXT 0 1000 Left 2 !.lib LM386.lib",
        "TEXT 0 1032 Left 2 !.param vol=1 lvl=0.5 gpos=0 Rvol=10k",
        "TEXT 0 1064 Left 2 !.tran 0 100m 0 10u",
        "TEXT 0 1096 Left 2 ;.ac dec 50 10 100k",
        "TEXT 0 1128 Left 2 ;.step param gpos list 0 0.5 1",
        "TEXT 640 1000 Left 2 ;For frequency response: make the .ac line a directive (right-click > SPICE directive) and comment out .tran.",
        "TEXT 640 1032 Left 2 ;Probe OW (to Katana), OUT (LM386 pin 5) and VW (LM386 input).",
    ]
    out += texts
    with open(os.path.join(d, "lm386_preamp.asc"), "w") as f:
        f.write("\n".join(out) + "\n")

    asy = """Version 4
SymbolType BLOCK
RECTANGLE Normal -64 -80 64 80
LINE Normal -48 -32 -32 -32
LINE Normal -40 -40 -40 -24
LINE Normal -48 32 -32 32
TEXT -60 -64 Left 0 G1
TEXT -4 -64 Left 0 G8
TEXT 26 -64 Left 0 Vs
TEXT -12 64 Left 0 GND
TEXT 24 64 Left 0 BYP
TEXT 30 0 Left 0 OUT
WINDOW 0 72 -64 Left 2
WINDOW 3 72 64 Left 2
SYMATTR Value LM386
SYMATTR Prefix X
SYMATTR SpiceModel LM386
SYMATTR Description LM386 low-voltage audio power amplifier (behavioral model in LM386.lib)
"""
    pins = [("G1", -32, -80, "TOP"), ("-IN", -64, 32, "LEFT"), ("+IN", -64, -32, "LEFT"),
            ("GND", 0, 80, "BOTTOM"), ("OUT", 64, 0, "RIGHT"), ("VS", 32, -80, "TOP"),
            ("BYP", 32, 80, "BOTTOM"), ("G8", 0, -80, "TOP")]
    for i, (pn, px, py, side) in enumerate(pins, 1):
        asy += f"PIN {px} {py} NONE 8\nPINATTR PinName {pn}\nPINATTR SpiceOrder {i}\n"
    with open(os.path.join(d, "LM386.asy"), "w") as f:
        f.write(asy)

    # flat netlist from same data (for ngspice cross-check)
    lines = ["* auto-generated from the same data as lm386_preamp.asc", ".include ../ltspice/LM386.lib",
             ".param vol=1 lvl=0.5 gpos=0 Rvol=10k",
             ".model 1N4148 D(Is=2.52n Rs=0.568 N=1.752 Cjo=4p M=0.4 tt=20n Bv=100)"]
    for name, sym, val, val2, nets in LT:
        if sym == "LM386":
            lines.append(f"X{name} {' '.join(nets)} LM386")
        elif sym == "voltage":
            v = val.replace("SINE", "SIN")
            lines.append(f"{name} {' '.join(nets)} {v} {val2 or ''}")
        elif sym == "diode":
            lines.append(f"{name} {' '.join(nets)} {val}")
        else:
            lines.append(f"{name} {' '.join(nets)} {val}")
    with open(os.path.join(REPO, "sim", "from_schematic.cir"), "w") as f:
        f.write("\n".join(lines) + "\n.control\nop\nprint v(out) v(v9)\ntran 10u 100m\nmeas tran vpp_to_katana pp v(ow) from=60m to=100m\nmeas tran vpp_lm386_in pp v(vw) from=60m to=100m\n.endc\n.end\n")


# ---------------------------------------------------------------- KiCad
U = lambda: str(uuid.uuid4())
ROOT = U()

def fnt(hide=False, just=None):
    j = f" (justify {just})" if just else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size 1.27 1.27)){j}{h})"

def pin(num, name, x, y, ang, length=1.27, etype="passive", hide=False):
    h = " hide" if hide else ""
    return (f"(pin {etype} line (at {x} {y} {ang}) (length {length}){h} "
            f"(name \"{name}\" {fnt()}) (number \"{num}\" {fnt()}))")

def libsym(lib_id, ref, body, pins, power=False, pin_names_hide=True, value=None):
    nm = lib_id.split(":")[1]
    p = " (power)" if power else ""
    pnh = "(pin_names (offset 0) hide)" if pin_names_hide else "(pin_names (offset 1.016))"
    return (f"(symbol \"{lib_id}\"{p} {pnh} (exclude_from_sim no) (in_bom {'no' if power else 'yes'}) (on_board {'no' if power else 'yes'})\n"
            f"  (property \"Reference\" \"{ref}\" (at 2.54 0 90) {fnt(hide=power)})\n"
            f"  (property \"Value\" \"{value or nm}\" (at -2.54 0 90) {fnt()})\n"
            f"  (property \"Footprint\" \"\" (at 0 0 0) {fnt(hide=True)})\n"
            f"  (property \"Datasheet\" \"\" (at 0 0 0) {fnt(hide=True)})\n"
            f"  (symbol \"{nm}_0_1\" {body})\n"
            f"  (symbol \"{nm}_1_1\" {' '.join(pins)})\n)")

ST = "(stroke (width 0.254) (type default)) (fill (type none))"
LIBS = {
    "Device:R": (libsym("Device:R", "R", f"(rectangle (start -1.016 -2.54) (end 1.016 2.54) {ST})",
                        [pin(1, "~", 0, 3.81, 270), pin(2, "~", 0, -3.81, 90)]),
                 {"1": (0, 3.81, 270), "2": (0, -3.81, 90)}),
    "Device:C": (libsym("Device:C", "C", f"(polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) {ST}) (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) {ST})",
                        [pin(1, "~", 0, 3.81, 270, 3.048), pin(2, "~", 0, -3.81, 90, 3.048)]),
                 {"1": (0, 3.81, 270), "2": (0, -3.81, 90)}),
    "Device:C_Polarized": (libsym("Device:C_Polarized", "C", f"(rectangle (start -2.286 0.508) (end 2.286 1.016) {ST}) (polyline (pts (xy -1.778 2.286) (xy -0.762 2.286)) {ST}) (polyline (pts (xy -1.27 2.794) (xy -1.27 1.778)) {ST}) (rectangle (start 2.286 -0.508) (end -2.286 -1.016) (stroke (width 0) (type default)) (fill (type outline)))",
                        [pin(1, "~", 0, 3.81, 270, 2.794), pin(2, "~", 0, -3.81, 90, 2.794)]),
                 {"1": (0, 3.81, 270), "2": (0, -3.81, 90)}),
    "Device:R_Potentiometer": (libsym("Device:R_Potentiometer", "RV", f"(rectangle (start 1.016 2.54) (end -1.016 -2.54) {ST}) (polyline (pts (xy 2.54 0) (xy 1.524 0)) {ST}) (polyline (pts (xy 1.143 0) (xy 2.286 0.508) (xy 2.286 -0.508) (xy 1.143 0)) (stroke (width 0) (type default)) (fill (type outline)))",
                        [pin(1, "1", 0, 3.81, 270), pin(2, "2", 3.81, 0, 180), pin(3, "3", 0, -3.81, 90)]),
                 {"1": (0, 3.81, 270), "2": (3.81, 0, 180), "3": (0, -3.81, 90)}),
    "Device:D": (libsym("Device:D", "D", f"(polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27)) {ST}) (polyline (pts (xy 1.27 0) (xy -1.27 0)) {ST}) (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) {ST})",
                        [pin(1, "K", -3.81, 0, 0), pin(2, "A", 3.81, 0, 180)]),
                 {"1": (-3.81, 0, 0), "2": (3.81, 0, 180)}),
    "Switch:SW_SPST": (libsym("Switch:SW_SPST", "SW", f"(circle (center -2.032 0) (radius 0.508) {ST}) (circle (center 2.032 0) (radius 0.508) {ST}) (polyline (pts (xy -1.524 0.254) (xy 1.524 1.778)) {ST})",
                        [pin(1, "A", -5.08, 0, 0, 2.54), pin(2, "B", 5.08, 0, 180, 2.54)]),
                 {"1": (-5.08, 0, 0), "2": (5.08, 0, 180)}),
    "Connector:Conn_01x02_Socket": (libsym("Connector:Conn_01x02_Socket", "J", f"(rectangle (start -1.27 1.27) (end 1.27 -3.81) {ST})",
                        [pin(1, "Pin_1", -3.81, 0, 0, 2.54), pin(2, "Pin_2", -3.81, -2.54, 0, 2.54)], pin_names_hide=False),
                 {"1": (-3.81, 0, 0), "2": (-3.81, -2.54, 0)}),
    "Amplifier_Audio:LM386": (libsym("Amplifier_Audio:LM386", "U", f"(polyline (pts (xy -7.62 7.62) (xy 7.62 0) (xy -7.62 -7.62) (xy -7.62 7.62)) (stroke (width 0.254) (type default)) (fill (type background)))",
                        [pin(3, "+", -10.16, 2.54, 0, 2.54), pin(2, "-", -10.16, -2.54, 0, 2.54),
                         pin(5, "~", 10.16, 0, 180, 2.54), pin(6, "V+", -2.54, 10.16, 270, 4.445),
                         pin(1, "GAIN", 0, 10.16, 270, 5.715), pin(8, "GAIN", 2.54, 10.16, 270, 7.0),
                         pin(4, "GND", -2.54, -10.16, 90, 4.445), pin(7, "BYPASS", 2.54, -10.16, 90, 7.0)],
                        pin_names_hide=False),
                 {"3": (-10.16, 2.54, 0), "2": (-10.16, -2.54, 0), "5": (10.16, 0, 180),
                  "6": (-2.54, 10.16, 270), "1": (0, 10.16, 270), "8": (2.54, 10.16, 270),
                  "4": (-2.54, -10.16, 90), "7": (2.54, -10.16, 90)}),
    "power:GND": (libsym("power:GND", "#PWR", f"(polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) {ST})",
                        [pin(1, "~", 0, 0, 270, 0, "power_in", True)], power=True, value="GND"),
                  {"1": (0, 0, 270)}),
    "power:+9V": (libsym("power:+9V", "#PWR", f"(polyline (pts (xy -0.762 1.27) (xy 0 2.54)) {ST}) (polyline (pts (xy 0 0) (xy 0 2.54)) {ST}) (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) {ST})",
                        [pin(1, "~", 0, 0, 90, 0, "power_in", True)], power=True, value="+9V"),
                  {"1": (0, 0, 90)}),
    "power:PWR_FLAG": (libsym("power:PWR_FLAG", "#FLG", f"(polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) {ST})",
                        [pin(1, "~", 0, 0, 90, 0, "power_out")], power=True, value="PWR_FLAG"),
                  {"1": (0, 0, 90)}),
}

# Physical (build) netlist: ref, lib_id, value, footprint, {pin: net}, (x,y), description
FP = {
    "R": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    "C": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "CP5": "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
    "CP6": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
    "CP8": "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
    "POT": "Potentiometer_THT:Potentiometer_Alpha_RD901F-40-00D_Single_Vertical",
    "D": "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
    "SW": "Button_Switch_THT:SW_Slide_SPDT_Straight_CK_OS102011MS2Q",
    "DIP": "Package_DIP:DIP-8_W7.62mm_Socket",
    "WIRE2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
}
KI = [
    ("J1", "Connector:Conn_01x02_Socket", "IN (1=Tip 2=Sleeve)", FP["WIRE2"], {"1": "IN", "2": "GND"}, (40.64, 76.2)),
    ("RV1", "Device:R_Potentiometer", "VOLUME A10k", FP["POT"], {"1": "IN", "2": "LM_IN", "3": "GND"}, (66.04, 78.74)),
    ("U1", "Amplifier_Audio:LM386", "LM386N-4", FP["DIP"], {"3": "LM_IN", "2": "GND", "5": "LM_OUT", "6": "+9V", "1": "GAIN_1", "8": "GAIN_8", "4": "GND", "7": "BYPASS"}, (104.14, 81.28)),
    ("C3", "Device:C_Polarized", "10u", FP["CP5"], {"1": "GAIN_1", "2": "GAIN_X"}, (101.6, 50.8)),
    ("RV2", "Device:R_Potentiometer", "GAIN B1k", FP["POT"], {"1": "GAIN_X", "2": "GAIN_8", "3": "GAIN_8"}, (116.84, 50.8)),
    ("C4", "Device:C_Polarized", "10u", FP["CP5"], {"1": "BYPASS", "2": "GND"}, (106.68, 109.22)),
    ("R1", "Device:R", "10", FP["R"], {"1": "LM_OUT", "2": "ZOBEL"}, (132.08, 99.06)),
    ("C2", "Device:C", "47n", FP["C"], {"1": "ZOBEL", "2": "GND"}, (132.08, 114.3)),
    ("C6", "Device:C_Polarized", "220u", FP["CP8"], {"1": "LM_OUT", "2": "OUT_AC"}, (147.32, 78.74)),
    ("RV3", "Device:R_Potentiometer", "LEVEL A10k (ADD-ON, not in kit)", FP["POT"], {"1": "OUT_AC", "2": "AMP_OUT", "3": "GND"}, (162.56, 78.74)),
    ("J2", "Connector:Conn_01x02_Socket", "OUT to Katana (1=Tip 2=Sleeve)", FP["WIRE2"], {"1": "AMP_OUT", "2": "GND"}, (195.58, 76.2)),
    ("J3", "Connector:Conn_01x02_Socket", "POWER 9V (1=+ 2=-)", FP["WIRE2"], {"1": "VBAT", "2": "GND"}, (35.56, 134.62)),
    ("SW1", "Switch:SW_SPST", "SPST power", FP["SW"], {"1": "VBAT", "2": "VIN"}, (50.8, 134.62)),
    ("D1", "Device:D", "1N4148", FP["D"], {"2": "VIN", "1": "+9V"}, (68.58, 134.62)),
    ("C5", "Device:C_Polarized", "10u", FP["CP5"], {"1": "+9V", "2": "GND"}, (83.82, 137.16)),
    ("C1", "Device:C", "100n", FP["C"], {"1": "+9V", "2": "GND"}, (96.52, 137.16)),
]

def r(v):
    return round(v, 3)

def write_kicad():
    d = os.path.join(REPO, "kicad")
    body = []
    pwr_n = [0]
    def place(lib_id, ref, value, fp, x, y, pins_uuid, rot=0, extra=""):
        props = (f"(property \"Reference\" \"{ref}\" (at {r(x+3.81)} {r(y-1.27)} 0) {fnt(hide=ref.startswith('#'), just='left')})\n"
                 f"(property \"Value\" \"{value}\" (at {r(x+3.81)} {r(y+1.27)} 0) {fnt(just='left')})\n"
                 f"(property \"Footprint\" \"{fp}\" (at {x} {y} 0) {fnt(hide=True)})\n"
                 f"(property \"Datasheet\" \"\" (at {x} {y} 0) {fnt(hide=True)})\n")
        pins = " ".join(f"(pin \"{p}\" (uuid \"{U()}\"))" for p in pins_uuid)
        isp = lib_id.startswith("power:")
        body.append(f"(symbol (lib_id \"{lib_id}\") (at {r(x)} {r(y)} {rot}) (unit 1) (exclude_from_sim no) (in_bom {'no' if isp else 'yes'}) (on_board {'no' if isp else 'yes'}) (dnp no) (uuid \"{U()}\")\n"
                    f"{props}{pins}\n(instances (project \"lm386_preamp\" (path \"/{ROOT}\" (reference \"{ref}\") (unit 1)))))")

    def power(net, x, y):
        pwr_n[0] += 1
        lib = "power:GND" if net == "GND" else "power:+9V"
        place(lib, f"#PWR{pwr_n[0]:02d}", net, "", x, y, ["1"])

    stubs = 2.54
    netpoints = {}
    for ref, lib, val, fp, pmap, (x, y) in KI:
        place(lib, ref, val, fp, x, y, list(LIBS[lib][1].keys()))
        for p, net in pmap.items():
            px, py, ang = LIBS[lib][1][p]
            sx, sy = x + px, y - py  # lib Y-up -> sheet Y-down
            # outward direction (opposite to pin direction)
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
            ex, ey = sx + dx * stubs, sy + dy * stubs
            body.append(f"(wire (pts (xy {r(sx)} {r(sy)}) (xy {r(ex)} {r(ey)})) (stroke (width 0) (type default)) (uuid \"{U()}\"))")
            netpoints.setdefault(net, []).append((ref, p))
            if net in ("GND", "+9V"):
                if net == "GND" and dy == -1:   # GND on an upward stub: extend sideways not needed; symbol still connects
                    pass
                power(net, r(ex), r(ey))
            else:
                angle = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
                just = "left bottom" if angle in (0, 90) else "right bottom"
                body.append(f"(label \"{net}\" (at {r(ex)} {r(ey)} {angle if angle in (0,180) else 90 if angle==90 else 270}) {fnt(just=just)} (uuid \"{U()}\"))")
    # power flags
    for i, (net, x, y) in enumerate([("+9V", 83.82, 124.46), ("GND", 96.52, 152.4)]):
        place("power:PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", "", x, y, ["1"])
        body.append(f"(wire (pts (xy {x} {y}) (xy {x} {r(y+2.54)})) (stroke (width 0) (type default)) (uuid \"{U()}\"))")
        power(net, x, r(y + 2.54))

    notes = [
        (25.4, 30.48, "LM386 Audio Amplifier kit as a guitar preamp -> Boss Katana guitar INPUT (no speaker; never a speaker output)"),
        (25.4, 35.56, "Nets are joined by labels. GAIN RV2 (wiper tied to lug 3) sets gain ~40x (1k) to ~200x (0 ohm). Refs match the kit BOM."),
        (25.4, 40.64, "RV3 LEVEL is an add-on (not in kit): output load + attenuator. Without it, use VOLUME to set level."),
        (25.4, 165.1, "Power: 9V centre-negative pedal supply or battery. SW1 = power switch, D1 1N4148 = reverse-polarity protection."),
    ]
    for x, y, t in notes:
        body.append(f"(text \"{t}\" (exclude_from_sim no) (at {x} {y} 0) {fnt(just='left bottom')} (uuid \"{U()}\"))")

    libs = "\n".join(v[0] for k, v in LIBS.items())
    sch = (f"(kicad_sch (version 20231120) (generator \"eeschema\") (generator_version \"8.0\")\n"
           f"(uuid \"{ROOT}\")\n(paper \"A4\")\n"
           f"(title_block (title \"LM386 Guitar Preamp for Boss Katana\") (rev \"0.1\") (comment 1 \"github: lm386-guitar-preamp\"))\n"
           f"(lib_symbols\n{libs}\n)\n" + "\n".join(body) +
           "\n(sheet_instances (path \"/\" (page \"1\")))\n)\n")
    with open(os.path.join(d, "lm386_preamp.kicad_sch"), "w") as f:
        f.write(sch)
    pro = {"meta": {"filename": "lm386_preamp.kicad_pro", "version": 1},
           "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[ROOT, "Root"]], "boards": [], "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
           "text_variables": {}}
    with open(os.path.join(d, "lm386_preamp.kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)

write_ltspice()
write_kicad()
print("ok")
