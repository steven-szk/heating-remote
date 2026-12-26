"""Turntable animation: the model turns once, and the finger presses SELECT three times while
the front faces the camera. Run ../export_ref.py first, then:

  blender -b -P render.py -- test      render a preview frame
  blender -b -P render.py -- frames    render every frame
  blender -b -P render.py -- video     join the frames into ../turntable.mp4
  python make_gif.py                   make ../turntable.gif from the frames
"""
import bpy, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); CAD = os.path.dirname(HERE)
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'test'
FRAMES = os.path.join(HERE, 'frames'); MP4 = os.path.join(CAD, 'turntable.mp4')
FPS, N = 24, 192
PIVOT = Vector((0, -63.0, 38.5))
S = 0.1                                       # 1 unit = 1 cm

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N

if MODE == 'video':
    se = sc.sequence_editor_create()
    files = sorted(f for f in os.listdir(FRAMES) if f.endswith('.png'))
    assert len(files) == N, len(files)
    st = se.strips
    s = st.new_image('t', os.path.join(FRAMES, files[0]), 1, 1)
    for f in files[1:]: s.elements.append(f)
    sc.view_settings.view_transform = 'Standard'
    im = sc.render.image_settings
    if hasattr(im, 'media_type'): im.media_type = 'VIDEO'
    im.file_format = 'FFMPEG'
    ff = sc.render.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'
    sc.render.filepath = MP4; sc.render.use_file_extension = False
    bpy.ops.render.render(animation=True)
    sys.exit(0)


def material(name, rgb, rough=.45, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m


spin = bpy.data.objects.new('spin', None); root = bpy.data.objects.new('cad', None)
for o in (spin, root): sc.collection.objects.link(o)
root.parent = spin
root.rotation_euler = (math.radians(90), 0, 0)           # CAD is Y up, Blender is Z up
root.location = (5.9, 1.6, 4.8)                          # put the middle of the model on the turning axis


def finish(o, mat, bevel):
    o.parent = root
    o.data.materials.clear(); o.data.materials.append(mat)
    d = o.modifiers.new('d', 'DECIMATE'); d.decimate_type = 'DISSOLVE'; d.angle_limit = math.radians(1)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel * S; b.segments = 3
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); b.use_clamp_overlap = True


def stl(path, lo, mat, bevel=.5, pivot=None):
    """lo: lowest corner of the part in the assembly. SolidWorks shifts negative coordinates to 0
    when it exports, so this moves the part back."""
    bpy.ops.wm.stl_import(filepath=os.path.join(CAD, path))
    o = bpy.context.selected_objects[0]
    p = pivot or Vector()
    off = Vector([min(v, 0) for v in lo]) - p
    for v in o.data.vertices: v.co = (v.co + off) * S
    o.location = p * S
    finish(o, mat, bevel)
    return o


def box(x0, y0, z0, x1, y1, z1, mat, bevel=.4):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new('box'); me.from_pydata([[c * S for c in p] for p in v], [], f)
    o = bpy.data.objects.new('box', me); sc.collection.objects.link(o); finish(o, mat, bevel)


cream = material('cream', (.78, .73, .62), .5)
stl('render/ref/ref_panel.STL', (-152, -96, 0), cream, .8)
box(-106, -58, 27, -32, -1, 27.6, material('bezel', (.24, .33, .42), .3), .3)
box(-96, -34, 27.6, -42, -7, 27.9, material('lcd', (.20, .23, .15), .15), .1)
stl('stl/clamp.STL', (-26, -104, 4), material('orange', (.90, .25, .04), .42), .6)
stl('stl/pad.STL', (-12, -95.5, 7), material('dark', (.05, .05, .06), .6), .3)
stl('stl/light_shroud.STL', (-61.5, -53, 27), material('black', (.02, .02, .025), .45), .3)
stl('render/ref/ref_servo_mg90s.STL', (-14.6, -84.6, 32.3), material('servo', (.03, .13, .55), .3), .4)
finger = stl('stl/finger.STL', (-21, -69.5, 28.5), material('green', (.02, .38, .20), .4), .4, PIVOT)
stl('render/ref/ref_board.STL', (11.8, -21.1, 10.5), material('board', (.03, .03, .05), .4), 0)
stl('stl/box.STL', (9.8, -22, 4), bpy.data.materials['orange'], .5)
stl('stl/lid.STL', (9.8, -22, 28.3), material('lid', (.92, .40, .12), .42), .3)


def screen_text(words):
    """Text on the OLED"""
    c = bpy.data.curves.new(words, 'FONT'); c.body = words; c.size = 4.4 * S
    c.align_x = 'CENTER'; c.align_y = 'CENTER'
    o = bpy.data.objects.new(words, c); sc.collection.objects.link(o); o.parent = root
    o.location = Vector((22.05, -5.1, 31.3)) * S
    c.materials.append(material('glow ' + words, (.55, .85, 1), .5, 0, 3))
    return o


off_text, on_text = screen_text('OFF'), screen_text('ON')

box(-29.1, -51.1, 26.9, -4.9, -42.9, 28.52, material('select', (.62, .56, .42), .45), .5)
ground = material('ground', (.72, .78, .84), .6)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -5.9)); bpy.context.object.data.materials.append(ground)
wld = bpy.data.worlds.new('w'); sc.world = wld; wld.use_nodes = True
bg = next(n for n in wld.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.80, .86, .93, 1); bg.inputs[1].default_value = .6


def aim(o, target=(0, 0, 0)):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


def area(loc, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new('a', l); o.location = loc; sc.collection.objects.link(o); aim(o)


area((-14, -20, 20), 12, 5200, (1, .96, .90)); area((22, -12, 10), 10, 1700, (.86, .92, 1)); area((4, 22, 18), 12, 3000)
cd = bpy.data.cameras.new('c'); cd.lens = 60
cam = bpy.data.objects.new('c', cd); cam.location = (0, -50, 16); sc.collection.objects.link(cam); aim(cam, (0, 0, -.6)); sc.camera = cam

sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
if hasattr(sc.eevee, 'use_raytracing'): sc.eevee.use_raytracing = False
sc.view_settings.view_transform = 'Standard'


def ease(t): return t * t * (3 - 2 * t)


def lift(f):
    """Finger angle: 90 = lifted, 0 = pressed"""
    for start in (14, 38, 62):
        t = f - start
        if 0 <= t < 7: return 90 * (1 - ease(t / 7))
        if 7 <= t < 12: return 0
        if 12 <= t < 19: return 90 * ease((t - 12) / 7)
    return 90


def pose(f):
    # Slow at the front and fast at the back, while the last frame still meets the first
    u = (f - 1) / N
    phase = u - 0.22                                    # slowest around frame 43
    a = u * 360 - 48 * math.sin(2 * math.pi * phase) - 48 * math.sin(2 * math.pi * .22)
    spin.rotation_euler = (0, 0, math.radians(a + START)); finger.rotation_euler = (math.radians(lift(f)), 0, 0)


START = 0
pose(43); START = -30 - math.degrees(spin.rotation_euler[2])     # slowest while the front and the device on the right both show
for f in range(1, N + 1):
    pose(f)
    spin.keyframe_insert('rotation_euler', frame=f); finger.keyframe_insert('rotation_euler', frame=f)
    for o, hidden in ((off_text, f >= 74), (on_text, f < 74)):      # the third press lands around frame 69
        o.hide_render = hidden
        o.keyframe_insert('hide_render', frame=f)

os.makedirs(FRAMES, exist_ok=True)
sc.render.image_settings.file_format = 'PNG'
if MODE == 'test':
    for f in (43,):
        sc.frame_set(f); sc.render.filepath = os.path.join(HERE, 'test', f'{f:03d}.png'); bpy.ops.render.render(write_still=True)
else:
    sc.render.use_overwrite = False
    sc.render.filepath = os.path.join(FRAMES, 'f'); bpy.ops.render.render(animation=True)
