"""Exports the reference parts (panel, servo and board) as STL files for render.py. Not for printing."""
import os
from build import sw, cast, OUT, HERE
R = os.path.join(HERE, 'render', 'ref'); os.makedirs(R, exist_ok=True)
for n in ('ref_panel', 'ref_servo_mg90s', 'ref_board'):
    m = cast(sw.OpenDoc6(os.path.join(OUT, n + '.SLDPRT'), 1, 1, '', 0, 0)[0], 'IModelDoc2')
    assert m.SaveAs3(os.path.join(R, n + '.STL'), 0, 1) == 0
    sw.CloseDoc(m.GetTitle())
    print(n, 'ok')
