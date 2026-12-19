"""Generate the eight engineering drawings as DXF (editable), PDF and PNG (A3 landscape, 1 unit = 1 mm).
Symbols are simplified single-line-diagram symbols; drawings are PRELIMINARY and not for construction."""
import math
import ezdxf
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from .common import ROOT

OUT = ROOT / "drawings"
W, Hh = 420, 297

class Dwg:
    def __init__(self, number, title, notes=None):
        self.number, self.title, self.notes = number, title, notes or []
        self.e = []   # entities
    # --- primitives (all coordinates in mm, origin bottom-left)
    def rect(self, x, y, w, h, text="", size=3.0, fill=None, lw=0.5, layer="EQUIP", dash=False):
        self.e.append(("rect", x, y, w, h, fill, lw, layer, dash))
        if text: self.text(x + w / 2, y + h / 2, text, size, "mm")
    def line(self, pts, lw=0.5, layer="POWER", dash=False, color="k"):
        self.e.append(("line", pts, lw, layer, dash, color))
    def text(self, x, y, s, size=3.0, anchor="lm", bold=False, color="k"):
        self.e.append(("text", x, y, s, size, anchor, bold, color))
    def circle(self, x, y, r, lw=0.5, layer="EQUIP", fill=None):
        self.e.append(("circle", x, y, r, lw, layer, fill))
    def breaker(self, x, y, label="", vertical=True, size=2.6):
        """x,y = centre. Draws a box with an X (CB symbol)."""
        s = 3.2
        self.rect(x - s / 2, y - s / 2, s, s, lw=0.5, layer="SYMBOL")
        self.line([(x - s / 2, y - s / 2), (x + s / 2, y + s / 2)], 0.4, "SYMBOL"); self.line([(x - s / 2, y + s / 2), (x + s / 2, y - s / 2)], 0.4, "SYMBOL")
        if label: self.text(x + (4 if vertical else 0), y + (0 if vertical else 5), label, size, "lm" if vertical else "mm")
    def transformer(self, x, y, label=""):
        self.circle(x, y + 4, 6, layer="SYMBOL"); self.circle(x, y - 4, 6, layer="SYMBOL")
        if label: self.text(x + 9, y, label, 2.8)
    def arrow(self, x1, y1, x2, y2, lw=0.4, dash=False):
        self.line([(x1, y1), (x2, y2)], lw, "CTRL", dash)
        a = math.atan2(y2 - y1, x2 - x1); L = 2.5
        self.line([(x2, y2), (x2 - L * math.cos(a - 0.4), y2 - L * math.sin(a - 0.4))], lw, "CTRL")
        self.line([(x2, y2), (x2 - L * math.cos(a + 0.4), y2 - L * math.sin(a + 0.4))], lw, "CTRL")
    # --- frame
    def _frame(self):
        self.rect(5, 5, W - 10, Hh - 10, lw=0.8, layer="FRAME")
        x0, y0, w, h = W - 195, 5, 190, 42
        self.rect(x0, y0, w, h, lw=0.6, layer="FRAME")
        self.line([(x0, y0 + 28), (x0 + w, y0 + 28)], 0.4, "FRAME"); self.line([(x0 + 120, y0), (x0 + 120, y0 + 28)], 0.4, "FRAME")
        self.text(x0 + 3, y0 + 36, "SMART MICROGRID + BESS: G+2 commercial office, Delhi", 4.2, bold=True)
        self.text(x0 + 3, y0 + 31, self.title, 3.6)
        self.text(x0 + 3, y0 + 22, f"Drawing no.: {self.number}", 3.6, bold=True)
        self.text(x0 + 3, y0 + 16, "Drawn: Anuj Kumar, B.Tech EE, DTU", 2.8)
        self.text(x0 + 3, y0 + 11, "Rev 0 | Sheet A3 | Scale NTS", 2.8)
        self.text(x0 + 3, y0 + 6, "PRELIMINARY: NOT FOR CONSTRUCTION", 2.8, bold=True, color="r")
        self.text(x0 + 123, y0 + 22, "Companion to Parts 1 and 2", 2.6); self.text(x0 + 123, y0 + 17, "(building-electrical-design-g2,", 2.6); self.text(x0 + 123, y0 + 13, "ev-charging-design)", 2.6)
        self.text(x0 + 123, y0 + 7, "Ratings are preliminary.", 2.6)
        for i, n in enumerate(self.notes): self.text(10, 14 + 4 * (len(self.notes) - 1 - i), n, 2.6)
    # --- renderers
    def save(self):
        OUT.mkdir(exist_ok=True)
        self._frame_done = getattr(self, "_frame_done", False)
        if not self._frame_done: self._frame(); self._frame_done = True
        self._mpl(); self._dxf()
    def _mpl(self):
        fig = plt.figure(figsize=(W / 25.4, Hh / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, Hh); ax.axis("off")
        pt = 72 / 25.4
        for e in self.e:
            k = e[0]
            if k == "rect":
                _, x, y, w, h, fill, lw, layer, dash = e
                ax.add_patch(Rectangle((x, y), w, h, fill=fill is not None, fc=fill or "none", ec="k", lw=lw * pt * 0.5, ls="--" if dash else "-"))
            elif k == "line":
                _, pts, lw, layer, dash, color = e
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw * pt * 0.5, ls="--" if dash else "-", solid_capstyle="butt")
            elif k == "text":
                _, x, y, s, size, anchor, bold, color = e
                ha = {"l": "left", "m": "center", "r": "right"}[anchor[0]]
                ax.text(x, y, s, fontsize=size * pt * 0.95, ha=ha, va="center", fontweight="bold" if bold else "normal", color=color, family="DejaVu Sans")
            elif k == "circle":
                _, x, y, r, lw, layer, fill = e
                ax.add_patch(Circle((x, y), r, fill=fill is not None, fc=fill or "none", ec="k", lw=lw * pt * 0.5))
        fig.savefig(OUT / f"{self.number}.pdf"); fig.savefig(OUT / f"{self.number}.png", dpi=110); plt.close(fig)
    def _dxf(self):
        doc = ezdxf.new("R2010", setup=True); msp = doc.modelspace()
        for name, col in (("FRAME", 7), ("POWER", 1), ("EQUIP", 5), ("SYMBOL", 3), ("CTRL", 4), ("TEXT", 7)):
            doc.layers.add(name, color=col)
        for e in self.e:
            k = e[0]
            if k == "rect":
                _, x, y, w, h, fill, lw, layer, dash = e
                msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, dxfattribs={"layer": layer, "linetype": "DASHED" if dash else "Continuous"})
            elif k == "line":
                _, pts, lw, layer, dash, color = e
                msp.add_lwpolyline(pts, dxfattribs={"layer": layer, "linetype": "DASHED" if dash else "Continuous"})
            elif k == "text":
                _, x, y, s, size, anchor, bold, color = e
                t = msp.add_text(s, dxfattribs={"layer": "TEXT", "height": size})
                al = {"lm": "MIDDLE_LEFT", "mm": "MIDDLE_CENTER", "rm": "MIDDLE_RIGHT"}.get(anchor, "MIDDLE_LEFT")
                t.set_placement((x, y), align=ezdxf.enums.TextEntityAlignment[al])
            elif k == "circle":
                _, x, y, r, lw, layer, fill = e
                msp.add_circle((x, y), r, dxfattribs={"layer": layer})
        doc.saveas(OUT / f"{self.number}.dxf")

# =================================================================== drawings
def sld_complete():
    d = Dwg("MG-EL-SLD-001", "Complete microgrid single line diagram",
            ["1. 3-ph, 4-wire, 415 V, 50 Hz, TN-S. Transformer 11/0.433 kV Dyn11 (Part 1).", "2. Grid, DG and PCS-island are interlocked; PV and PCS trip on loss of mains (anti-islanding).", "3. Zero-export relay (32R) at PCC. Ratings preliminary."])
    d.rect(20, 255, 60, 16, "11 kV GRID\n(DISCOM)".replace("\n", " "), 3.2); d.line([(50, 255), (50, 238)]); d.breaker(50, 233, "HT VCB + metering"); d.line([(50, 231), (50, 212)])
    d.transformer(50, 204, "315 kVA 11/0.433 kV Dyn11 Z=4.5%"); d.line([(50, 194), (50, 182)]); d.breaker(50, 178, "PCC ACB 500 A + 27/59/81/32R/25"); d.line([(50, 176), (50, 168)])
    # MLTP bus
    d.line([(30, 164), (395, 164)], 1.6, "POWER"); d.text(32, 169, "MAIN LT PANEL (MLTP) 415 V BUS, 25 kA 1 s", 3.0, bold=True)
    feeders = [(60, "F01-F03\nFloor DBs"), (95, "F04\nVRF/HVAC"), (130, "F05-F07\nLift, pumps, fire"), (165, "F08\nUPS 30 kVA"), (200, "F09\nEV DB (Part 2)\n6 chargers 94 kW"), (235, "APFC\n75 kVAr 7% det."), ]
    for x, t in feeders:
        d.line([(x, 164), (x, 150)]); d.breaker(x, 146); d.line([(x, 144), (x, 132)]); d.rect(x - 15, 112, 30, 20, "", 2.6)
        for i, ln in enumerate(t.split("\n")): d.text(x, 126 - 5 * i, ln, 2.5, "mm")
    # microgrid sources
    d.line([(280, 164), (280, 150)]); d.breaker(280, 146, "ACB 100 A"); d.line([(280, 144), (280, 132)]); d.rect(262, 112, 36, 20, "", 2.6)
    d.text(280, 126, "PV INVERTER", 2.6, "mm", True); d.text(280, 121, "60 kW, 3-ph", 2.5, "mm"); d.text(280, 116, "(74.8 kWp array)", 2.5, "mm")
    d.line([(280, 112), (280, 100)]); d.rect(262, 82, 36, 18, "PV ARRAY\n136 x 550 Wp".replace("\n", " "), 2.5)
    d.line([(335, 164), (335, 150)]); d.breaker(335, 146, "MCCB 160 A (bidirectional)"); d.line([(335, 144), (335, 132)]); d.rect(317, 112, 36, 20, "", 2.6)
    d.text(335, 126, "PCS 110 kVA", 2.6, "mm", True); d.text(335, 121, "100 kW, grid-forming", 2.5, "mm"); d.text(335, 116, "AC/DC bidirectional", 2.5, "mm")
    d.line([(335, 112), (335, 100)]); d.rect(317, 78, 36, 22, "", 2.6); d.text(335, 94, "LiFePO4 BESS", 2.6, "mm", True); d.text(335, 89, "200 kWh, 20-90% SOC", 2.4, "mm"); d.text(335, 84, "BMS + fire safety", 2.4, "mm")
    # DG via AMF
    d.line([(375, 164), (375, 150)]); d.breaker(375, 146, "ACB 500 A (AMF)"); d.line([(375, 144), (375, 132)]); d.rect(358, 112, 34, 20, "", 2.6)
    d.text(375, 126, "DG 320 kVA", 2.6, "mm", True); d.text(375, 121, "AMF / ATS interlock", 2.4, "mm")
    # EMS
    d.rect(180, 52, 210, 24, "", 3, dash=True, layer="CTRL"); d.text(285, 70, "MICROGRID CONTROLLER (EMS) + SCADA", 3.2, "mm", True); d.text(285, 63, "Smart meters at PCC, PV, PCS, EV DB | dispatch, EV limits, curtailment, genset request", 2.4, "mm")
    d.text(285, 57, "Control signals shown on MG-CTRL-001 / MG-COMM-001", 2.4, "mm")
    d.arrow(278, 82, 278, 77, 0.3, True); d.arrow(333, 78, 333, 77.5, 0.3, True)
    d.save()

def sld_pv():
    d = Dwg("MG-EL-SLD-002", "PV distribution single line diagram", ["1. 136 modules x 550 Wp = 74.8 kWp: 8 strings of 17 modules. Voc(17) ≈ 850 V at 25 C; check at Delhi minimum temperature against inverter limit.", "2. 60 kW inverter, 4 MPPT x 2 strings. DC/AC ratio 1.25. Verify string voltage window with datasheet."])
    for i in range(8):
        x = 25 + i * 22; d.rect(x, 225, 18, 22, "", 2.4); d.text(x + 9, 242, f"S{i+1}", 2.8, "mm", True); d.text(x + 9, 236, "17 x 550 Wp", 2.2, "mm"); d.text(x + 9, 230, "(string)", 2.2, "mm")
        d.line([(x + 9, 225), (x + 9, 205)]); d.rect(x + 6, 213, 6, 4, "", 2)
    for g in range(4):
        x1 = 25 + (2 * g) * 22 + 9; x2 = x1 + 22; d.line([(x1, 205), (x2, 205)]); d.text((x1 + x2) / 2, 201, f"MPPT {g+1}", 2.6, "mm")
    d.line([(34, 195), (34, 190)]); d.rect(20, 172, 175, 18, "DC COMBINER / SPD / DC ISOLATOR (string fuses 20 A gPV, DC SPD Type II, 1000 V DC isolator)", 2.8)
    d.line([(108, 172), (108, 160)]); d.rect(70, 130, 76, 30, "", 3); d.text(108, 153, "SOLAR INVERTER 60 kW", 3.2, "mm", True); d.text(108, 147, "3-ph, 415 V, anti-islanding IEC 62116", 2.5, "mm"); d.text(108, 141, "IEC 62109, grid code ride-through", 2.5, "mm"); d.text(108, 135, "RS-485 / Modbus to EMS", 2.5, "mm")
    d.line([(108, 130), (108, 118)]); d.breaker(108, 114, "AC ACB/MCCB 100 A + AC SPD"); d.line([(108, 112), (108, 100)]); d.line([(108, 100), (300, 100)], 1.2); d.text(210, 104, "to MLTP bus (feeder M02, 3.5C x 70 mm2 Al XLPE, 40 m)", 2.8, "mm")
    d.rect(250, 140, 100, 40, "", 2.6, dash=True, layer="CTRL"); d.text(300, 172, "Generation meter", 2.8, "mm", True); d.text(300, 166, "(V, I, P, Q, f, kWh)", 2.5, "mm"); d.text(300, 158, "Irradiance + module temp sensors", 2.5, "mm"); d.text(300, 152, "Rapid-shutdown / firefighter switch per local code", 2.5, "mm")
    d.arrow(250, 150, 146, 150, 0.3, True)
    d.save()

def sld_bess():
    d = Dwg("MG-EL-SLD-003", "BESS and PCS single line diagram", ["1. 200 kWh LiFePO4 in two racks of 100 kWh; PCS 100 kW / 110 kVA, 0.5 C.", "2. Fire detection, thermal management and venting per IEC 62619 / local fire code. Ratings preliminary."])
    for i in range(2):
        x = 30 + i * 60; d.rect(x, 190, 50, 60, "", 3); d.text(x + 25, 243, f"BATTERY RACK {i+1}", 3.0, "mm", True); d.text(x + 25, 236, "100 kWh LiFePO4", 2.6, "mm"); d.text(x + 25, 230, "rack BMS (slave)", 2.6, "mm"); d.text(x + 25, 224, "~ 750 V DC nominal", 2.6, "mm"); d.text(x + 25, 218, "cell-level monitoring", 2.5, "mm")
        d.line([(x + 25, 190), (x + 25, 175)]); d.rect(x + 18, 168, 14, 7, "FUSE", 2.2)
    d.line([(55, 168), (55, 160)]); d.line([(115, 168), (115, 160)]); d.line([(55, 160), (115, 160)]); d.text(85, 164, "DC bus", 2.6, "mm")
    d.rect(40, 140, 90, 14, "MASTER BMS + DC CONTACTORS + DC ISOLATOR", 2.8); d.line([(85, 160), (85, 154)]); d.line([(85, 140), (85, 125)])
    d.rect(40, 85, 90, 40, "", 3); d.text(85, 118, "PCS 100 kW / 110 kVA", 3.2, "mm", True); d.text(85, 111, "bidirectional AC/DC, grid-forming capable", 2.5, "mm"); d.text(85, 104, "LCL filter, isolation (transformer-less: confirm)", 2.5, "mm"); d.text(85, 97, "IEC 62109 / IEC 62477-1 / IEC 62116", 2.5, "mm"); d.text(85, 91, "Modbus TCP to EMS | CAN to BMS", 2.5, "mm")
    d.line([(85, 85), (85, 70)]); d.breaker(85, 66, "AC MCCB 160 A + AC SPD"); d.line([(85, 64), (85, 50)]); d.line([(85, 50), (230, 50)], 1.2); d.text(158, 54, "to MLTP via island-capable PCS breaker (feeder M01, 3.5C x 120 mm2 Al XLPE, 30 m)", 2.7, "mm")
    d.rect(200, 150, 190, 90, "", 2.6, dash=True, layer="CTRL"); d.text(295, 232, "BESS ENCLOSURE SERVICES", 3.0, "mm", True)
    for i, t in enumerate(["Thermal management (HVAC) ~1 kW aux: included as auxiliary load in the simulation", "Smoke / heat / gas detection, aerosol or water-mist suppression, deflagration venting", "Emergency stop, remote trip from EMS and fire panel", "Temperature, humidity, door sensors; alarm to SCADA", "Earthing: BESS frame bonded to main earth grid (Part 1: 0.99 ohm)"]):
        d.text(208, 222 - i * 9, "• " + t, 2.5)
    d.save()

def pv_layout():
    d = Dwg("MG-PV-LAYOUT-001", "Rooftop module arrangement (plan, roof 30 m x 20 m)", ["1. Modules portrait, 15 deg tilt, south facing, 8 rows x 17 = 136 x 550 Wp (74.8 kWp). Row pitch 2.96 m (no shading at winter-solstice noon).", "2. Plant (VRF outdoor units, lift machine room, water tank) sits north of the array so it never shades modules. Confirm structural loading and parapet height."])
    s = 8.0   # drawing scale: 1 m -> 8 mm
    x0, y0 = 25, 40                       # roof origin (SW corner)
    d.rect(x0, y0, 30 * s * 0.0 + 20 * s, 30 * s, "", 0.8, lw=0.9)   # 20 m E-W (x), 30 m N-S (y)
    d.text(x0 + 22 * s, y0 + 29 * s, "N ↑", 3.6, "lm", True)
    d.rect(x0 + 1 * s, y0 + 1 * s, 18 * s, 0.0001, "", 1)
    # parapet setback shown dashed
    d.rect(x0 + 0.5 * s, y0 + 0.5 * s, 19 * s, 29 * s, "", 2, dash=True)
    pitch = 2.96; mw = 1.13; row_len = 17 * mw; px = x0 + (20 - row_len) / 2 * s
    for r in range(8):
        ry = y0 + (1.2 + r * pitch) * s
        d.rect(px, ry, row_len * s, 2.28 * 0.966 * s, "", 2.5, fill="#cfe2f3", lw=0.4)
        for m in range(1, 17): d.line([(px + m * mw * s, ry), (px + m * mw * s, ry + 2.28 * 0.966 * s)], 0.15, "EQUIP")
        d.text(px - 2, ry + 1.1 * s, f"R{r+1}", 2.4, "rm")
    ny = y0 + (1.2 + 8 * pitch + 0.5) * s
    d.rect(x0 + 1 * s, ny, 18 * s, y0 + 29 * s - ny, "", 2, fill="#f4f4f4", dash=True); d.text(x0 + 10 * s, ny + 3.1 * s, "PLANT ZONE (north strip)", 2.6, "mm", True)
    for i in range(9):
        cx = x0 + (1.3 + (i % 5) * 2.6) * s; cy = ny + (0.35 if i < 5 else 1.75) * s; d.rect(cx, cy, 2.0 * s, 1.0 * s, "VRF", 2.0, fill="#fce5cd")
    d.rect(x0 + 15.0 * s, ny + 0.35 * s, 1.9 * s, 1.4 * s, "LIFT\nM/R".replace("\n", " "), 1.8, fill="#d9d2e9")
    d.rect(x0 + 17.0 * s, ny + 0.35 * s, 1.8 * s, 1.4 * s, "TANK", 2.0, fill="#d0e0e3")
    d.rect(x0 + 1 * s, y0 + 0.3 * s - 0.2 * s, 0, 0, "", 1)
    d.line([(x0 + 0.5 * s, y0 + 0.9 * s), (x0 + 19.5 * s, y0 + 0.9 * s)], 0.3, "CTRL", True); d.text(x0 + 10 * s, y0 - 4, "0.8 m maintenance path along south edge; 1.0 m min. between rows ends and parapet", 2.5, "mm")
    d.text(255, 250, "AREA SUMMARY", 3.2, "lm", True)
    for i, t in enumerate(["Gross rooftop: 600 m2", "Module area: 136 x 2.6 = 353.6 m2 (59% of gross)", "Array footprint incl. row spacing: 8 x 2.96 x 19.2 = 455 m2", "Plant zone and paths: remainder (~145 m2, tight)", "Strings: 8 x 17 modules; MPPT pairs R1+R2, R3+R4 ...", "DC combiner on roof, AC to MLTP via riser (40 m)"]):
        d.text(255, 242 - i * 7, t, 2.7)
    d.text(255, 190, "Verify: shading from parapet/lift core, wind loading, roof waterproofing", 2.6); d.text(255, 184, "and walkable access with the structural engineer.", 2.6)
    d.save()

def bess_layout():
    d = Dwg("MG-BESS-LAYOUT-001", "Battery and PCS layout (plan, outdoor pad beside electrical room)", ["1. Cabinet sizes are typical for 100 kWh LFP racks (1.3 x 1.3 m) and a 110 kVA PCS cabinet (1.2 x 0.8 m): confirm with the selected vendor.", "2. Fire separation distances, drainage and ventilation to be confirmed with the fire authority and NBC 2016 Part 4."])
    s = 28.0; x0, y0 = 60, 70
    d.rect(x0, y0, 8 * s * 0.0 + 8.0 * 20, 5.0 * 20, "", 0.8, lw=0.8, dash=True)   # pad 8 x 5 m at 20 mm/m
    sc = 20.0
    d.rect(x0, y0, 8 * sc, 5 * sc, "", 1, lw=0.8, dash=True); d.text(x0 + 4 * sc, y0 + 5 * sc + 6, "BESS PAD 8.0 m x 5.0 m (RCC plinth, drainage)", 2.8, "mm", True)
    d.rect(x0 + 1 * sc, y0 + 3.0 * sc, 1.3 * sc, 1.3 * sc, "RACK\n1".replace("\n", " "), 2.4, fill="#d9ead3"); d.rect(x0 + 2.5 * sc, y0 + 3.0 * sc, 1.3 * sc, 1.3 * sc, "RACK 2", 2.4, fill="#d9ead3")
    d.rect(x0 + 4.2 * sc, y0 + 3.2 * sc, 1.2 * sc, 0.8 * sc, "PCS", 2.4, fill="#fff2cc"); d.rect(x0 + 5.8 * sc, y0 + 3.2 * sc, 1.0 * sc, 0.8 * sc, "AC DB", 2.4, fill="#f4cccc")
    d.rect(x0 + 1 * sc, y0 + 0.6 * sc, 1.0 * sc, 0.7 * sc, "FIRE\nPANEL".replace("\n", " "), 2.0, fill="#ead1dc"); d.rect(x0 + 6.0 * sc, y0 + 0.6 * sc, 1.2 * sc, 0.7 * sc, "AUX / HVAC", 2.0, fill="#cfe2f3")
    d.line([(x0 + 1.65 * sc, y0 + 3.0 * sc), (x0 + 1.65 * sc, y0 + 2.2 * sc), (x0 + 4.8 * sc, y0 + 2.2 * sc), (x0 + 4.8 * sc, y0 + 3.2 * sc)], 0.8, "POWER"); d.text(x0 + 3 * sc, y0 + 2.0 * sc, "DC cable in tray", 2.3, "mm")
    d.line([(x0 + 6.3 * sc, y0 + 3.2 * sc), (x0 + 6.3 * sc, y0 + 2.6 * sc), (x0 + 8 * sc, y0 + 2.6 * sc)], 0.8, "POWER"); d.text(x0 + 8 * sc + 2, y0 + 2.6 * sc, "to MLTP / electrical room", 2.4)
    d.line([(x0 + 0.5 * sc, y0 + 2.7 * sc), (x0 + 4.0 * sc, y0 + 2.7 * sc)], 0.2, "CTRL", True)
    d.text(x0 + 0.1 * sc, y0 + 4.7 * sc, "Clearances: 1.0 m front/rear service aisles, 0.6 m sides", 2.3)
    d.rect(x0 - 3 * sc, y0, 3 * sc, 5 * sc, "ELECTRICAL\nROOM (GF)".replace("\n", " "), 2.4, fill="#eeeeee")
    d.text(255, 250, "NOTES AND CLEARANCES", 3.2, "lm", True)
    for i, t in enumerate(["Install 3 m clear of building openings and fuel storage (confirm)", "Two e-stops: at pad entrance and in the electrical room", "Class ABC extinguishers + fixed suppression inside cabinets", "Bollards on vehicle-facing side; gravel/non-combustible surface", "Cable entries from below, sealed against water and rodents", "Space for future 100 kWh expansion shown to the east"]):
        d.text(255, 242 - i * 7, "• " + t, 2.7)
    d.rect(x0 + 8 * sc + 6, y0 + 0.4 * sc, 4.0 * sc, 4.2 * sc, "FUTURE", 2.4, dash=True, layer="CTRL")
    d.save()

def ctrl_arch():
    d = Dwg("MG-CTRL-001", "EMS control architecture", ["1. Safety and equipment limits override economic dispatch at every layer.", "2. Loss of EMS communication: PCS and PV fall back to local grid-follow / zero-export mode (test T14)."])
    layers = [(235, "SUPERVISORY", ["SCADA + Streamlit dashboard", "Tariff and weather forecast feed (V2)", "Historian / data logging"]), (170, "MICROGRID CONTROLLER (EMS)", ["V1 rule-based dispatch | V2 optimiser (LP)", "EV DLM limits | curtailment | DG request | load shed", "Power-balance and limit monitor (210 kVA design limit)"]), (105, "DEVICE CONTROL", ["PCS: P/Q setpoint, grid-form/follow", "BMS: SOC, SOH, faults", "PV inverter: curtail setpoint", "EV charge manager (OCPP)", "Protection relay: PCC trip, 32R"]), (40, "FIELD", ["Smart meters V, I, P, Q, f, kWh", "Breaker status, interlock contacts", "Temp / irradiance sensors", "Fire panel, e-stop"])]
    for y, name, items in layers:
        d.rect(25, y, 365, 48, "", 2.6, lw=0.6); d.text(30, y + 42, name, 3.2, "lm", True)
        for i, t in enumerate(items):
            w = 365 / len(items) - 6; d.rect(30 + i * (w + 6), y + 6, w, 28, t, 2.5, fill="#eaf1fb")
    for y in (193, 128, 63):
        for x in (100, 215, 330): d.arrow(x, y, x, y + 10, 0.4)
        d.text(25, y + 5, "", 2)
    for y in (185, 120, 55):
        for x in (112, 227, 342): d.arrow(x, y + 10, x, y, 0.4, True)
    d.save()

def comm_net():
    d = Dwg("MG-COMM-001", "Communication network", ["1. Addresses and protocols are placeholders for the integrator. Segregate OT network from the office LAN; firewall at the gateway.", "2. Cyber-security: no direct internet exposure of PCS/BMS/inverter; VPN for remote access; role-based accounts."])
    d.rect(150, 230, 120, 30, "MICROGRID CONTROLLER (EMS)\nIP 10.10.0.10".replace("\n", " | "), 3.0, fill="#eaf1fb")
    d.line([(210, 230), (210, 215)]); d.rect(150, 200, 120, 15, "MANAGED ETHERNET SWITCH (VLAN OT)", 2.8, fill="#fff2cc")
    devs = [(25, "PCS\nModbus TCP :502\n10.10.0.21"), (105, "BMS (via PCS)\nCAN 250 kbit/s"), (185, "PV inverter\nModbus TCP :502\n10.10.0.22"), (265, "EV charge mgr\nOCPP 1.6J\n10.10.0.23"), (345, "Meter gateway\nModbus RTU RS-485\n10.10.0.24")]
    for x, t in devs:
        d.line([(210, 200), (210, 190), (x + 30, 190), (x + 30, 175)]); d.rect(x, 135, 60, 40, "", 2.5)
        for i, ln in enumerate(t.split("\n")): d.text(x + 30, 166 - i * 8, ln, 2.4, "mm", i == 0)
    d.rect(300, 230, 100, 30, "FIREWALL / ROUTER\nVPN to cloud, DISCOM AMI".replace("\n", " | "), 2.8, fill="#f4cccc"); d.line([(270, 245), (300, 245)])
    d.rect(300, 270, 100, 14, "SCADA / DASHBOARD HMI", 2.8, fill="#d9ead3"); d.line([(350, 260), (350, 270)])
    d.rect(345, 60, 60, 60, "", 2.5); d.text(375, 112, "RS-485 bus", 2.6, "mm", True)
    for i, t in enumerate(["Meter PCC", "Meter PV", "Meter PCS", "Meter EV DB"]): d.text(350, 104 - i * 9, "• " + t, 2.4)
    d.line([(375, 135), (375, 120)])
    d.rect(25, 60, 300, 55, "", 2.5, dash=True, layer="CTRL"); d.text(30, 108, "HARDWIRED SAFETY (independent of network)", 2.8, "lm", True)
    for i, t in enumerate(["Breaker status and interlock contacts", "Fire panel trip to BESS breaker / DC contactor", "Emergency stops", "Relay trip outputs (PCC, PCS, PV)"]): d.text(32, 98 - i * 8, "• " + t, 2.5)
    d.save()

def prot_interlock():
    d = Dwg("MG-PROT-001", "Protection and interlocking", ["1. 1 = closed, 0 = open. Grid-form mode: PCS forms the island after PCC opens; PV may run only when PCS forms voltage (confirm with PCS/inverter maker).", "2. Re-synchronisation by check-synchronising relay (25) before PCC re-closes. Interlocks are electrical + mechanical."])
    d.text(25, 275, "OPERATING MODES AND BREAKER STATES", 3.4, "lm", True)
    cols = ["Mode", "PCC ACB", "DG ACB", "PCS MCCB", "PV ACB", "Non-critical loads", "Critical loads"]
    xs = [25, 85, 130, 175, 220, 265, 335]
    rows = [("Grid-connected (normal)", "1", "0", "1", "1", "On", "On"), ("Grid outage, BESS island", "0", "0", "1", "1 (if PCS forms)", "Shed", "On via PCS"), ("Grid outage, BESS depleted -> DG", "0", "1", "0 / 1 (charging)", "0", "Partly shed", "On via DG"),
            ("Grid restoration (sync check)", "0 -> 1", "1 -> 0", "1", "0 -> 1", "Restored", "On"), ("BESS fault (BMS trip)", "1", "0", "0", "1", "On", "On (grid)"), ("PCC protection trip (fault)", "0", "0", "0", "0", "Off", "UPS only")]
    d.line([(25, 268), (395, 268)], 0.8, "FRAME")
    for x, c in zip(xs, cols): d.text(x, 263, c, 2.7, "lm", True)
    d.line([(25, 259), (395, 259)], 0.5, "FRAME")
    for i, r in enumerate(rows):
        for x, c in zip(xs, r): d.text(x, 253 - i * 9, c, 2.5)
    d.text(25, 190, "PROTECTION FUNCTIONS", 3.4, "lm", True)
    fn = ["27/59 under/over-voltage | 81U/O frequency | ROCOF / vector shift: anti-islanding at PCC and in PV inverter / PCS", "32R reverse power: zero export (EMS curtails PV first; relay trips as last resort)", "50/51, 50N/51N: overcurrent and earth fault at PCC, PCS and PV feeders (discriminate with Part 1 settings)",
          "25 check-synchronism before re-closing the PCC; DG never paralleled with the grid", "BMS: cell over/under-voltage, over-temperature, imbalance -> open DC contactor and PCS breaker", "Fire panel: detection trips BESS isolator and signals EMS; e-stop hardwired to PCS breaker and DC contactor",
          "Surge protection DC and AC; SPD back-up fuses; equipotential bonding to TN-S earth grid (0.99 ohm, Part 1)"]
    for i, t in enumerate(fn): d.text(25, 180 - i * 11, f"{i+1}. {t}", 2.6)
    d.text(25, 95, "INTERLOCK RULES", 3.4, "lm", True)
    for i, t in enumerate(["PCC ACB and DG ACB: mechanical key interlock plus AMF logic: never both closed.", "PCS MCCB may close in island only if PCC is open (dead bus) and in grid mode only after sync check.", "PCS and PV inverter trip on loss of mains within the anti-islanding limit and re-enter after the DISCOM-specified delay."]):
        d.text(25, 85 - i * 10, f"{i+1}. {t}", 2.6)
    d.save()

def build_all():
    for f in (sld_complete, sld_pv, sld_bess, pv_layout, bess_layout, ctrl_arch, comm_net, prot_interlock): f()

if __name__ == "__main__":
    build_all(); print(sorted(p.name for p in OUT.iterdir()))
