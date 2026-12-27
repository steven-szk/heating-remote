"""Builds the heating remote bracket in SolidWorks 2024.
Coordinates in mm: X points right, 0 = right edge of the panel; Y points up, 0 = top edge;
Z points out from the wall, 0 = wall.
Every part is modeled in its assembled position, so the assembly just lines up the origins.
Usage: python build.py
"""
import os, sys, math
import pythoncom
import win32com.client as w
from win32com.client import gencache

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'solidworks'); STL = os.path.join(HERE, 'stl')
os.makedirs(OUT, exist_ok=True); os.makedirs(STL, exist_ok=True)

# ---- Measured on the panel ----
PW, PH, PT = 152.0, 90.0, 27.0        # panel width, height, depth
SEL = (-17.0, -47.0)                  # center of SELECT
LED = (-52.5, -46.0)                  # center of the red lamp
# ---- Design sizes ----
PIVOT_Y, PIVOT_Z = -63.0, 38.5        # servo shaft
SV_L, SV_W = 23.4, 13.0               # servo opening (MG90S is 22.8 x 12.4, plus 0.3 clearance per side)
SV_CY = PIVOT_Y - 5.5                 # center of the servo body
EAR = 14.0                            # from the servo screw holes to the body center

# ---- Electronics box: ESP32-C3 board with a 0.42 inch OLED, USB-C facing down ----
BW, BH = 20.5, 25.0                   # board width and height
BX, BY = 11.8, -20.1                  # lower left corner of the board
BZ0, BZ1 = 27.0, 28.2                 # back and front of the board
OX0, OY0, OX1, OY1 = 9.8, -22.0, 34.3, 7.0    # outside of the box; 1 mm of foam tape at X 8.8-9.8
OZ0, RIM, OZ1 = 4.0, 32.4, 34.0       # back of the box, top of its walls, front of the lid
WALL = 1.6
# Two M3x12 screws hold the lid. For each: center, corners of its ear, corners of the slot its nut slides into
LID_SCREWS = [((13.5, 10.8), (9.8, 6, 17.2, 14.6), (10.65, 7.5, 16.35, 15.6)),
              ((33.2, -25.7), (28.9, -29.6, 36.7, -21), (29.9, -28.55, 37.7, -22.85))]
USB = (BX + BW / 2 - 6.25, BX + BW / 2 + 6.25)     # opening for the USB-C plug

mm = 1e-3
SW = gencache.EnsureModule('{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 32, 0)
try: sw = w.GetActiveObject('SldWorks.Application')   # use it if it is already open
except pythoncom.com_error: sw = w.Dispatch('SldWorks.Application')
sw.Visible = True
sw.SetCurrentWorkingDirectory(HERE)   # otherwise SolidWorks writes the last folder used into the files


def cast(obj, iface):
    cls = getattr(SW, iface)
    ole = getattr(obj, '_oleobj_', obj)
    return cls(ole.QueryInterface(cls.CLSID, pythoncom.IID_IDispatch))


TEMPLATES = r'C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2024\templates'


class Part:
    def __init__(self, name):
        self.name = name
        self.m = sw.NewDocument(os.path.join(TEMPLATES, 'Part.PRTDOT'), 0, 0, 0)
        assert self.m, 'cannot create part'
        self.m = cast(self.m, 'IModelDoc2')
        self.sm = self.m.SketchManager; self.fm = self.m.FeatureManager
        self.planes = []
        f = self.m.FirstFeature()
        while f and len(self.planes) < 3:
            f = cast(f, 'IFeature')
            if f.GetTypeName2() == 'RefPlane': self.planes.append(f)
            f = f.GetNextFeature()

    # (a, b) in each plane: xy -> X,Y   xz -> X,Z   yz -> Y,Z
    def _pt(self, plane, a, b):
        x, y = {'xy': (a, b), 'xz': (a, -b), 'yz': (-b, a)}[plane]
        return x * mm, y * mm, 0.0

    def sketch(self, plane, draw, name):
        self.m.ClearSelection2(True)
        self.planes[{'xy': 0, 'xz': 1, 'yz': 2}[plane]].Select2(False, 0)
        self.sm.InsertSketch(True)
        self.sm.AddToDB = True
        draw(self, plane)
        self.sm.AddToDB = False
        self.sm.InsertSketch(True)
        sk = cast(self.m.FeatureByPositionReverse(0), 'IFeature')
        sk.Name = name
        self.m.ClearSelection2(True)
        sk.Select2(False, 0)

    def poly(self, plane, pts):
        for p, q in zip(pts, pts[1:] + pts[:1]):
            assert self.sm.CreateLine(*self._pt(plane, *p), *self._pt(plane, *q))

    def rect(self, plane, a0, b0, a1, b1):
        self.poly(plane, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)])

    def circle(self, plane, a, b, d):
        x, y, z = self._pt(plane, a, b)
        assert self.sm.CreateCircleByRadius(x, y, z, d / 2 * mm)

    # Extrude from lo to hi, in global coordinates along the plane normal
    def boss(self, plane, draw, lo, hi, name):
        self.sketch(plane, draw, name + '_sketch')
        f = self.fm.FeatureExtrusion3(True, False, False, 0, 0, (hi - lo) * mm, 0, False, False, False, False,
                                      0, 0, False, False, False, False, True, True, True,
                                      3, abs(lo) * mm, lo < 0)
        return self._named(f, name)

    def cut(self, plane, draw, lo, hi, name):
        self.sketch(plane, draw, name + '_sketch')
        f = self.fm.FeatureCut4(True, False, True, 0, 0, (hi - lo) * mm, 0, False, False, False, False,
                                0, 0, False, False, False, False, False, True, True, True, True, False,
                                3, abs(lo) * mm, lo < 0, False)
        return self._named(f, name)

    def _named(self, f, name):
        assert f, f'{self.name}: feature failed: {name}'
        f = cast(f, 'IFeature'); f.Name = name
        self.m.ClearSelection2(True)
        return f

    def bodies(self):
        return [cast(b, 'IBody2') for b in (cast(self.m, 'IPartDoc').GetBodies2(0, True) or [])]

    def report(self):
        bs = self.bodies()
        for b in bs:
            bb = [round(v / mm, 2) for v in b.GetBodyBox()]
            print(f'  {self.name}: bbox X[{bb[0]},{bb[3]}] Y[{bb[1]},{bb[4]}] Z[{bb[2]},{bb[5]}]'
                  f' vol {b.GetMassProperties(1.0)[3] * 1e9:.0f} mm3')
        return bs

    def save(self, stl=True):
        self.m.ForceRebuild3(False); self.m.ViewZoomtofit2()
        n = len(self.report()); assert n == 1, f'{self.name}: {n} bodies'
        p = os.path.join(OUT, self.name + '.SLDPRT')
        assert self.m.SaveAs3(p, 0, 1) == 0, p
        if stl: assert self.m.SaveAs3(os.path.join(STL, self.name + '.STL'), 0, 1) == 0
        return p


def clamp():
    p = Part('clamp')
    # C-shaped clamp: the column sits right of the panel and the arms grip its top and bottom.
    # The lower arm is short, to clear the screw under the panel.
    c = [(-26, 1), (0.8, 1), (0.8, -96), (-13, -96), (-13, -104), (8.8, -104), (8.8, 8), (-26, 8)]
    p.boss('xy', lambda s, k: s.poly(k, c), 4, 26, 'C_clamp')
    # Plate against the front of the panel, leading to the servo mount.
    # It stops at -53, about 2 mm below SELECT.
    p.boss('xy', lambda s, k: s.rect(k, -6.8, -53, 8.8, -88), 27, 31, 'front_plate')
    p.boss('xy', lambda s, k: s.rect(k, 0.8, -53, 8.8, -88), 26, 27, 'plate_link')
    p.boss('yz', lambda s, k: s.rect(k, -50.5, 31, -88, 49.5), -6.8, -2.8, 'servo_mount')
    h = SV_L / 2; v = SV_W / 2
    p.cut('yz', lambda s, k: s.rect(k, SV_CY - h, PIVOT_Z - v, SV_CY + h, PIVOT_Z + v), -7.8, -1.8, 'servo_opening')
    def ears(s, k):
        for d in (-EAR, EAR): s.circle(k, SV_CY + d, PIVOT_Z, 1.7)
    p.cut('yz', ears, -7.8, -1.8, 'servo_screw_holes')
    # M4 clamp screw: clearance hole and a hex nut pocket that opens upward
    p.cut('xz', lambda s, k: s.circle(k, -6, 15, 4.5), -105, -95, 'M4_hole')
    r = 7.3 / math.sqrt(3)
    hexa = [(-6 + r * math.cos(math.radians(60 * i)), 15 + r * math.sin(math.radians(60 * i))) for i in range(6)]
    p.cut('xz', lambda s, k: s.poly(k, hexa), -99.4, -95, 'M4_nut_pocket')
    return p.save()


def finger():
    p = Part('finger')
    # Drawn in the pressed position. The side profile is extruded along X, so it prints flat
    # with no supports.
    y0, z0 = PIVOT_Y, PIVOT_Z
    tip = SEL[1]
    prof = [(y0, z0 - 4.5), (tip - 3, z0 - 4.5), (tip - 3, 30), (tip - 1.5, 28.5), (tip + 1.5, 28.5),
            (tip + 3, 30), (tip + 3, z0 + 4.5), (y0, z0 + 4.5)]
    p.boss('yz', lambda s, k: s.poly(k, prof), -21, -13, 'finger_arm')
    p.boss('yz', lambda s, k: s.circle(k, y0, z0, 13), -21, -13, 'hub')
    # Pocket for the single-arm servo horn
    p.cut('yz', lambda s, k: s.circle(k, y0, z0, 7.6), -14.8, -12, 'horn_hub_pocket')
    p.cut('yz', lambda s, k: s.poly(k, [(y0, z0 - 3.2), (y0 + 17, z0 - 2.4), (y0 + 17, z0 + 2.4), (y0, z0 + 3.2)]),
          -14.8, -12, 'horn_pocket')
    p.cut('yz', lambda s, k: s.circle(k, y0, z0, 6), -22, -12, 'center_screw_hole')
    p.cut('yz', lambda s, k: s.rect(k, y0 + 7, z0 - 1.1, y0 + 14, z0 + 1.1), -22, -12, 'M2_slot')
    return p.save()


def pad():
    p = Part('pad')
    p.boss('xz', lambda s, k: s.rect(k, -12, 7, -0.5, 23), -95.5, -91, 'clamp_pad')
    p.cut('xz', lambda s, k: s.circle(k, -6, 15, 4.6), -96, -93.5, 'screw_recess')
    return p.save()


def shroud():
    p = Part('light_shroud')
    x, y = LED
    p.boss('xy', lambda s, k: s.rect(k, x - 9, y - 7, x + 9, y + 7), PT, PT + 2, 'tape_base')
    p.boss('xy', lambda s, k: s.circle(k, x, y, 10), PT + 2, PT + 13, 'shroud_tube')
    p.cut('xy', lambda s, k: s.circle(k, x, y, 5.3), PT - 1, PT + 14, 'sensor_hole_5mm')
    p.cut('xy', lambda s, k: s.circle(k, x, y, 6.6), PT + 11, PT + 14, 'flange_recess')
    return p.save()


def box():
    p = Part('box')
    ix0, iy0, ix1, iy1 = OX0 + WALL, OY0 + WALL, OX1 - WALL, OY1 - WALL
    p.boss('xy', lambda s, k: s.rect(k, OX0, OY0, OX1, OY1), OZ0, RIM, 'block')
    # Ears for the lid screws. The nuts slide in from the top and from the right.
    for i, ((x, y), ear, slot) in enumerate(LID_SCREWS):
        p.boss('xy', lambda s, k: s.rect(k, *ear), OZ0, RIM, f'ear_{i + 1}')
        p.cut('xy', lambda s, k: s.circle(k, x, y, 3.4), 20, RIM + 1, f'screw_hole_{i + 1}')
        p.cut('xy', lambda s, k: s.rect(k, *slot), 24.5, 27.2, f'nut_slot_{i + 1}')
    p.cut('xy', lambda s, k: s.rect(k, ix0, iy0, ix1, iy1), OZ0 + WALL, RIM + 1, 'inside')
    # Four posts carry the corners of the board and leave room for the header pins and plugs
    for i, (x0, x1, y0, y1) in enumerate([(BX + 3, BX + 5.5, iy0, BY + 2.5), (BX + BW - 5.5, BX + BW - 3, iy0, BY + 2.5),
                                          (ix0, BX + 3.5, BY + BH - 3, iy1), (BX + BW - 3.5, ix1, BY + BH - 3, iy1)]):
        p.boss('xy', lambda s, k: s.rect(k, x0, y0, x1, y1), OZ0 + WALL - .5, BZ0, f'post_{i + 1}')
    p.cut('xz', lambda s, k: s.rect(k, USB[0], 26.3, USB[1], RIM + 1), OY0 - 1, iy0 + .01, 'usb_opening')
    # Servo and sensor wires. Wide enough for a 3-pin plug.
    p.cut('xz', lambda s, k: s.rect(k, BX + 5.8, 8, BX + BW - 5.8, 14), OY0 - 1, iy0 + .01, 'wire_opening')
    return p.save()


def lid():
    p = Part('lid')
    p.boss('xy', lambda s, k: s.rect(k, OX0, OY0, OX1, OY1), RIM, OZ1, 'plate')
    for i, ((x, y), ear, _) in enumerate(LID_SCREWS):
        p.boss('xy', lambda s, k: s.rect(k, *ear), RIM, OZ1, f'ear_{i + 1}')
        p.cut('xy', lambda s, k: s.circle(k, x, y, 3.4), RIM - 1, OZ1 + 1, f'screw_hole_{i + 1}')
    # Lip that lines the lid up with the box
    a, b = WALL + .25, WALL + .25 + 1.2
    def lip(s, k):
        for d in (a, b): s.rect(k, OX0 + d, OY0 + d, OX1 - d, OY1 - d)
    p.boss('xy', lip, 30.4, RIM + .5, 'lip')
    # Four feet hold the corners of the board down
    for i, (x0, x1) in enumerate([(OX0 + a, OX0 + b), (OX1 - b, OX1 - a)]):
        for j, (y0, y1) in enumerate([(OY0 + a, BY + 1), (BY + BH - 2.5, OY1 - a)]):
            p.boss('xy', lambda s, k: s.rect(k, x0, y0, x1, y1), BZ1 + .1, 31, f'foot_{2 * i + j + 1}')
    p.cut('xy', lambda s, k: s.rect(k, USB[0], OY0 - 1, USB[1], OY0 + b + .1), 28, OZ1 + 1, 'usb_opening')
    cx, cy = BX + BW / 2, BY + 15
    p.cut('xy', lambda s, k: s.rect(k, cx - 6, cy - 4, cx + 6, cy + 4), RIM - 1, OZ1 + 1, 'screen_window')
    p.cut('xy', lambda s, k: s.circle(k, BX + BW - 3.9, BY + 23.1, 2.6), RIM - 1, OZ1 + 1, 'boot_button_hole')
    return p.save()


# ---- Reference parts, not printed ----
def ref_board():
    p = Part('ref_board')
    p.boss('xy', lambda s, k: s.rect(k, BX, BY, BX + BW, BY + BH), BZ0, BZ1, 'pcb')
    cx = BX + BW / 2
    p.boss('xy', lambda s, k: s.rect(k, cx - 4.5, BY - 1, cx + 4.5, BY + 6.3), BZ1, BZ1 + 3.2, 'usb_c')
    p.boss('xy', lambda s, k: s.rect(k, cx - 6, BY + 9, cx + 6, BY + 19.5), BZ1, BZ1 + 3, 'oled')
    for i, x in enumerate((BX + 3.9, BX + BW - 3.9)):
        p.boss('xy', lambda s, k: s.rect(k, x - 2, BY + 21.5, x + 2, BY + 24.7), BZ1, BZ1 + 2, f'button_{i + 1}')
    # Header pins with jumper wire plugs behind the board
    for i, x in enumerate((BX + 1.36, BX + BW - 1.36)):
        p.boss('xy', lambda s, k: s.rect(k, x - 1.27, BY + 1.1, x + 1.27, BY + 21.4), BZ0 - 16.5, BZ0, f'plugs_{i + 1}')
    return p.save(stl=False)


def ref_panel():
    p = Part('ref_panel')
    p.boss('xy', lambda s, k: s.rect(k, -PW, -PH, 0, 0), 0, PT, 'panel')
    p.boss('xy', lambda s, k: s.rect(k, -29, -51, -5, -43), PT, PT + 1.5, 'SELECT')
    p.boss('xy', lambda s, k: s.rect(k, -28, -96, -19, -90), 5, 15, 'bottom_screw')
    return p.save(stl=False)


def ref_servo():
    p = Part('ref_servo_mg90s')
    y0, y1 = SV_CY - 11.4, SV_CY + 11.4; z0, z1 = PIVOT_Z - 6.2, PIVOT_Z + 6.2
    e = -2.8                               # the ears sit against the right face of the mount
    p.boss('yz', lambda s, k: s.rect(k, y0, z0, y1, z1), e - 5.0, e + 21, 'body')
    p.boss('yz', lambda s, k: s.rect(k, SV_CY - 16.1, z0, SV_CY + 16.1, z1), e, e + 2.5, 'ears')
    p.boss('yz', lambda s, k: s.circle(k, PIVOT_Y, PIVOT_Z, 11.8), e - 7.4, e - 5.0, 'gear_tower')
    p.boss('yz', lambda s, k: s.circle(k, PIVOT_Y, PIVOT_Z, 6.8), e - 11.8, e - 7.4, 'shaft_and_horn_hub')
    return p.save(stl=False)


if __name__ == '__main__':
    todo = sys.argv[1:] or ['clamp', 'finger', 'pad', 'shroud', 'box', 'lid', 'ref_panel', 'ref_servo', 'ref_board']
    for n in todo:
        print(n, flush=True)
        try: globals()[n]()
        finally: sw.CloseDoc(cast(sw.ActiveDoc, 'IModelDoc2').GetTitle())
