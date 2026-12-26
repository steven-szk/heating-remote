"""在 SolidWorks 2024 里生成暖气遥控支架。
坐标（毫米）：X 向右，0 = 面板右边缘；Y 向上，0 = 面板顶边；Z 从墙面向外，0 = 墙。
所有零件都按装配位置建模，装配体里原点重合即可。用法：python build.py
"""
import os, sys, math
import pythoncom
import win32com.client as w
from win32com.client import gencache

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'solidworks'); STL = os.path.join(HERE, 'stl')
os.makedirs(OUT, exist_ok=True); os.makedirs(STL, exist_ok=True)

# ---- 实测尺寸 ----
PW, PH, PT = 152.0, 90.0, 27.0        # 面板 宽 高 厚
SEL = (-17.0, -47.0)                  # SELECT 中心
LED = (-52.5, -46.0)                  # 红灯中心
# ---- 设计尺寸 ----
PIVOT_Y, PIVOT_Z = -63.0, 38.5        # 舵机轴
SV_L, SV_W = 23.4, 13.0               # 舵机开口（MG90S 22.8 x 12.4，留 0.3 间隙）
SV_CY = PIVOT_Y - 5.5                 # 舵机本体中心
EAR = 14.0                            # 耳孔到本体中心

mm = 1e-3
SW = gencache.EnsureModule('{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 32, 0)
try: sw = w.GetActiveObject('SldWorks.Application')   # 已经打开就直接用
except pythoncom.com_error: sw = w.Dispatch('SldWorks.Application')
sw.Visible = True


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

    # 平面内的 (a,b)：xy -> X,Y   xz -> X,Z   yz -> Y,Z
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

    # 从 lo 到 hi（沿平面法线的全局坐标）拉伸
    def boss(self, plane, draw, lo, hi, name):
        self.sketch(plane, draw, name + '_草图')
        f = self.fm.FeatureExtrusion3(True, False, False, 0, 0, (hi - lo) * mm, 0, False, False, False, False,
                                      0, 0, False, False, False, False, True, True, True,
                                      3, abs(lo) * mm, lo < 0)
        return self._named(f, name)

    def cut(self, plane, draw, lo, hi, name):
        self.sketch(plane, draw, name + '_草图')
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
    # C 形夹架：立柱在面板右侧，上下臂夹住面板。下臂短，避开面板底部的螺丝
    c = [(-26, 1), (0.8, 1), (0.8, -96), (-13, -96), (-13, -104), (8.8, -104), (8.8, 8), (-26, 8)]
    p.boss('xy', lambda s, k: s.poly(k, c), 4, 26, 'C形夹架')
    # 顶在面板正面的搭板，连到舵机座。上边停在 -53，离 SELECT 下沿约 2 mm
    p.boss('xy', lambda s, k: s.rect(k, -6.8, -53, 8.8, -88), 27, 31, '正面搭板')
    p.boss('xy', lambda s, k: s.rect(k, 0.8, -53, 8.8, -88), 26, 27, '搭板连接')
    p.boss('yz', lambda s, k: s.rect(k, -50.5, 31, -88, 49.5), -6.8, -2.8, '舵机座')
    h = SV_L / 2; v = SV_W / 2
    p.cut('yz', lambda s, k: s.rect(k, SV_CY - h, PIVOT_Z - v, SV_CY + h, PIVOT_Z + v), -7.8, -1.8, '舵机开口')
    def ears(s, k):
        for d in (-EAR, EAR): s.circle(k, SV_CY + d, PIVOT_Z, 1.7)
    p.cut('yz', ears, -7.8, -1.8, '舵机螺丝孔')
    # 夹紧螺丝 M4：通孔 + 朝上的六角螺母槽
    p.cut('xz', lambda s, k: s.circle(k, -6, 15, 4.5), -105, -95, 'M4通孔')
    r = 7.3 / math.sqrt(3)
    hexa = [(-6 + r * math.cos(math.radians(60 * i)), 15 + r * math.sin(math.radians(60 * i))) for i in range(6)]
    p.cut('xz', lambda s, k: s.poly(k, hexa), -99.4, -95, 'M4螺母槽')
    return p.save()


def finger():
    p = Part('finger')
    # 画在"刚好按下"的位置。侧面轮廓沿 X 拉伸，可平放打印、无支撑
    y0, z0 = PIVOT_Y, PIVOT_Z
    tip = SEL[1]
    prof = [(y0, z0 - 4.5), (tip - 3, z0 - 4.5), (tip - 3, 30), (tip - 1.5, 28.5), (tip + 1.5, 28.5),
            (tip + 3, 30), (tip + 3, z0 + 4.5), (y0, z0 + 4.5)]
    p.boss('yz', lambda s, k: s.poly(k, prof), -21, -13, '按压臂')
    p.boss('yz', lambda s, k: s.circle(k, y0, z0, 13), -21, -13, '轮毂')
    # 舵机单臂嵌进去的槽
    p.cut('yz', lambda s, k: s.circle(k, y0, z0, 7.6), -14.8, -12, '舵臂轮毂槽')
    p.cut('yz', lambda s, k: s.poly(k, [(y0, z0 - 3.2), (y0 + 17, z0 - 2.4), (y0 + 17, z0 + 2.4), (y0, z0 + 3.2)]),
          -14.8, -12, '舵臂槽')
    p.cut('yz', lambda s, k: s.circle(k, y0, z0, 6), -22, -12, '中心螺丝孔')
    p.cut('yz', lambda s, k: s.rect(k, y0 + 7, z0 - 1.1, y0 + 14, z0 + 1.1), -22, -12, 'M2固定槽')
    return p.save()


def pad():
    p = Part('pad')
    p.boss('xz', lambda s, k: s.rect(k, -12, 7, -0.5, 23), -95.5, -91, '夹紧垫')
    p.cut('xz', lambda s, k: s.circle(k, -6, 15, 4.6), -96, -93.5, '螺丝窝')
    return p.save()


def shroud():
    p = Part('light_shroud')
    x, y = LED
    p.boss('xy', lambda s, k: s.rect(k, x - 9, y - 7, x + 9, y + 7), PT, PT + 2, '粘贴底座')
    p.boss('xy', lambda s, k: s.circle(k, x, y, 10), PT + 2, PT + 13, '遮光筒')
    p.cut('xy', lambda s, k: s.circle(k, x, y, 5.3), PT - 1, PT + 14, '5mm传感器孔')
    p.cut('xy', lambda s, k: s.circle(k, x, y, 6.6), PT + 11, PT + 14, '法兰沉台')
    return p.save()


# ---- 参考件，不打印 ----
def ref_panel():
    p = Part('ref_panel')
    p.boss('xy', lambda s, k: s.rect(k, -PW, -PH, 0, 0), 0, PT, '面板')
    p.boss('xy', lambda s, k: s.rect(k, -29, -51, -5, -43), PT, PT + 1.5, 'SELECT')
    p.boss('xy', lambda s, k: s.rect(k, -28, -96, -19, -90), 5, 15, '底部螺丝')
    return p.save(stl=False)


def ref_servo():
    p = Part('ref_servo_mg90s')
    y0, y1 = SV_CY - 11.4, SV_CY + 11.4; z0, z1 = PIVOT_Z - 6.2, PIVOT_Z + 6.2
    e = -2.8                               # 耳朵贴着舵机座右面
    p.boss('yz', lambda s, k: s.rect(k, y0, z0, y1, z1), e - 5.0, e + 21, '本体')
    p.boss('yz', lambda s, k: s.rect(k, SV_CY - 16.1, z0, SV_CY + 16.1, z1), e, e + 2.5, '耳')
    p.boss('yz', lambda s, k: s.circle(k, PIVOT_Y, PIVOT_Z, 11.8), e - 7.4, e - 5.0, '齿轮塔')
    p.boss('yz', lambda s, k: s.circle(k, PIVOT_Y, PIVOT_Z, 6.8), e - 11.8, e - 7.4, '轴和舵臂轮毂')
    return p.save(stl=False)


if __name__ == '__main__':
    todo = sys.argv[1:] or ['clamp', 'finger', 'pad', 'shroud', 'ref_panel', 'ref_servo']
    for n in todo:
        print(n, flush=True)
        try: globals()[n]()
        finally: sw.CloseDoc(cast(sw.ActiveDoc, 'IModelDoc2').GetTitle())
