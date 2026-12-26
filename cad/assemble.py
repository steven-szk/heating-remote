"""Assembles the parts, checks the finger for interference across its swing, and exports a
preview picture. Run build.py first."""
import math, os
import pythoncom
import win32com.client as w
from build import sw, SW, cast, OUT, HERE, TEMPLATES, PIVOT_Y, PIVOT_Z, mm

NAMES = ['ref_panel', 'clamp', 'pad', 'light_shroud', 'ref_servo_mg90s', 'finger', 'ref_board', 'box', 'lid']
COLORS = {'ref_panel': (.93, .91, .85), 'ref_servo_mg90s': (.25, .45, .8), 'clamp': (.95, .55, .2),
          'finger': (.2, .65, .45), 'pad': (.3, .3, .32), 'light_shroud': (.2, .2, .22),
          'box': (.95, .55, .2), 'lid': (.98, .75, .45), 'ref_board': (.15, .15, .3)}
math_util = cast(sw.GetMathUtility(), 'IMathUtility')


def transform(deg=0.0):
    """Turn by deg about the servo shaft (parallel to X); 0 = pressed, positive = lifted"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    y, z = PIVOT_Y * mm, PIVOT_Z * mm
    # transposed, because SolidWorks uses row vectors
    a = [1, 0, 0, 0, c, s, 0, -s, c, 0, y - (y * c - z * s), z - (y * s + z * c), 1, 0, 0, 0]
    v = w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, a)
    return math_util.CreateTransform(v)


for n in NAMES:
    assert sw.OpenDoc6(os.path.join(OUT, n + '.SLDPRT'), 1, 1, '', 0, 0), n
doc = sw.NewDocument(os.path.join(TEMPLATES, 'Assembly.ASMDOT'), 0, 0, 0)
m, asm = cast(doc, 'IModelDoc2'), cast(doc, 'IAssemblyDoc')
title = m.GetTitle()
comps = {}
for n in NAMES:
    c = asm.AddComponent5(os.path.join(OUT, n + '.SLDPRT'), 0, '', False, '', 0, 0, 0)
    assert c, n
    c = comps[n] = cast(c, 'IComponent2')
    c.Select4(False, None, False); asm.UnfixComponent()
    c.Transform2 = transform()
    r, g, b = COLORS[n]
    c.SetMaterialPropertyValues2(w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [r, g, b, .6, 1, .3, .3, 0, 0]), 1, '')
m.ForceRebuild3(False)

bad = 0
for deg in (0, 30, 60, 90):
    comps['finger'].Transform2 = transform(deg); m.EditRebuild3()
    im = cast(asm.InterferenceDetectionManager, 'IInterferenceDetectionMgr')
    im.TreatCoincidenceAsInterference = False
    hits = []
    for i in im.GetInterferences() or []:
        i = cast(i, 'IInterference')
        hits.append(([cast(c, 'IComponent2').Name2 for c in i.Components], round(i.Volume * 1e9, 2)))
    im.Done()
    box = comps['finger'].GetBox(False, False)
    print(f'lifted {deg:2d} deg: interference {hits or "none"}, finger Y[{box[1]/mm:.1f},{box[4]/mm:.1f}] Z[{box[2]/mm:.1f},{box[5]/mm:.1f}]')
    bad += len(hits)

for c in comps.values():
    c.Select4(False, None, False); asm.FixComponent()
m.ClearSelection2(True)
m.ShowNamedView2('*Isometric', 7); m.ViewZoomtofit2()
assert m.SaveAs3(os.path.join(OUT, 'assembly.SLDASM'), 0, 1) == 0
assert m.SaveAs3(os.path.join(HERE, 'assembly.png'), 0, 1) == 0
sw.CloseDoc(m.GetTitle())
for n in NAMES: sw.CloseDoc(n + '.SLDPRT')
assert not bad, 'interference found'
