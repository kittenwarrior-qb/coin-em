"""Build, rig and animate Emi, the EmCoin mascot, and export a GLB.

Run with the `bpy` wheel or Blender:  python build_emi.py out.glb [out.blend]
Front of the character is -Y, up is +Z (glTF export turns this into +Z front).
"""
import math, sys
import bpy, bmesh
from mathutils import Vector, Quaternion

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
TAU = math.tau

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

MATS = {}
for name, hexa in dict(Body='#f2b233', BodyDeep='#b9791f', BodyLight='#f8cf6a', Ink='#2a1f2d',
                       Cream='#f6ecd6', Cord='#b8322a', Gold='#d99a2b', Shoe='#6e2a26',
                       FaceInk='#2a1f2d', EyeWhite='#fbf5e6', Lid='#f2b233', Tongue='#d9574f').items():
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = srgb(hexa)
    bsdf.inputs['Roughness'].default_value = .9
    MATS[name] = m

parts = []

def mesh(name, verts, faces, mat, bone='body', weights=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(MATS[mat])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if weights is None:
        weights = [{bone: 1.0}] * len(verts)
    for i, w in enumerate(weights):
        for b, v in w.items():
            (ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)).add([i], v, 'REPLACE')
    parts.append(ob)
    return ob

def slab(name, outline, y0, y1, mat, bone='body'):
    """Extrude an (x, z) outline from depth y0 to y1."""
    n = len(outline)
    v = [(x, y0, z) for x, z in outline] + [(x, y1, z) for x, z in outline]
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, v, f, mat, bone)

def ring(name, outer, inner, y0, y1, mat, bone='body'):
    n = len(outer)
    v = [(x, y, z) for y in (y0, y1) for loop in (outer, inner) for x, z in loop]
    f = []
    for i in range(n):
        j = (i + 1) % n
        o0, i0, o1, i1 = 0, n, 2 * n, 3 * n
        f += [(o0 + i, o0 + j, i0 + j, i0 + i), (o1 + i, i1 + i, i1 + j, o1 + j),
              (o0 + i, o1 + i, o1 + j, o0 + j), (i0 + i, i0 + j, i1 + j, i1 + i)]
    return mesh(name, v, f, mat, bone)

def ellipse(cx, cz, rx, rz, n=40, a0=0, a1=TAU):
    full = abs(a1 - a0 - TAU) < 1e-6
    steps = n if full else n + 1
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(steps)]

def stroke(points, widths):
    """Closed outline of a tapered 2D brush stroke with round ends."""
    pts = [Vector(p) for p in points]
    up, down = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = Vector((-d.y, d.x))
        w = widths(i / (len(pts) - 1))
        up.append(p + nrm * w); down.append(p - nrm * w)
    def cap(i, sign):
        d = (pts[i] - pts[i - sign]).normalized()
        nrm = Vector((-d.y, d.x)) * sign
        w = widths(0 if sign < 0 else 1)
        return [pts[i] + (nrm * math.cos(a) + d * math.sin(a)) * w for a in [math.pi * k / 6 for k in range(1, 6)]]
    pts_last = len(pts) - 1
    return [tuple(v) for v in up + cap(pts_last, 1) + down[::-1] + cap(0, -1)]

def tube(name, path, radius, mat, weight_at, sides=12):
    pts = [Vector(p) for p in path]
    v, w, f = [], [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if i == 0 else (a - d * a.dot(d)).normalized()
        b = d.cross(a)
        for k in range(sides):
            v.append(p + (a * math.cos(TAU * k / sides) + b * math.sin(TAU * k / sides)) * radius)
            w.append(weight_at(i / (len(pts) - 1)))
    for i in range(len(pts) - 1):
        for k in range(sides):
            f.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    f += [list(range(sides))[::-1], list(range((len(pts) - 1) * sides, len(pts) * sides))]
    return mesh(name, v, f, mat, weights=w, smooth=True)

def bezier(p, n=24):
    p = [Vector(q) for q in p]
    out = []
    for i in range(n + 1):
        t = i / n
        q = p[:]
        while len(q) > 1:
            q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
        out.append(q[0])
    return out

def blob(name, center, radii, mat, bone, rot=None, floor=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
    verts = []
    for v in bm.verts:
        p = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
        if rot:
            p = rot @ p
        p += Vector(center)
        if floor is not None:
            p.z = max(p.z, floor)
        verts.append(p)
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return mesh(name, verts, faces, mat, bone, smooth=True)

# ---------------------------------------------------------------- coin body
CZ, HOLE_Z = 1.75, 2.42
coin = slab('coin', ellipse(0, CZ, 1, 1, 72), -.18, .18, 'Body')
cutter = slab('cutter', [(-.16, HOLE_Z - .16), (.16, HOLE_Z - .16), (.16, HOLE_Z + .16), (-.16, HOLE_Z + .16)], -.6, .6, 'BodyDeep')
parts.remove(cutter)
mod = coin.modifiers.new('hole', 'BOOLEAN'); mod.object = cutter; mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'
bpy.context.view_layer.objects.active = coin
bpy.ops.object.modifier_apply(modifier='hole')
bpy.data.objects.remove(cutter)
for v in coin.data.vertices:   # new hole vertices follow the body too
    coin.vertex_groups['body'].add([v.index], 1, 'REPLACE')

def square(h):
    return [(x * h, HOLE_Z + z * h) for x, z in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))]

for side in (-1, 1):
    ring('rim', ellipse(0, CZ, 1.03, 1.03, 72), ellipse(0, CZ, .88, .88, 72), side * .15, side * .26, 'BodyLight')
    ring('rimline', ellipse(0, CZ, .88, .88, 72), ellipse(0, CZ, .855, .855, 72), side * .18, side * .192, 'BodyDeep')
    ring('holeframe', square(.21), square(.16), side * .15, side * .235, 'BodyLight')
for i in range(48):            # milled edge
    a = TAU * i / 48
    c, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
    o = Vector((0, 0, CZ))
    q = [o + c * r + t * s for r, s in ((1.02, -.022), (1.055, -.018), (1.055, .018), (1.02, .022))]
    v = [(p.x, y, p.z) for y in (-.13, .13) for p in q]
    mesh('reed', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'BodyDeep')

# ---------------------------------------------------------------- red cord and tassel
KNOT = (0, 0, 2.9)
tube('loop', bezier([KNOT, (0, -.5, 2.95), (0, -.42, 2.3), (0, 0, 2.31)]) + bezier([(0, 0, 2.31), (0, .42, 2.3), (0, .5, 2.95), KNOT])[1:],
     .03, 'Cord', lambda t: {'body': 1})
blob('knot', KNOT, (.11, .09, .09), 'Cord', 'body')
tube('strand', bezier([KNOT, (.45, 0, 3.08), (1.02, 0, 2.92), (1.16, 0, 2.52)]), .028, 'Cord',
     lambda t: {'tassel1': 1 - t, 'tassel2': t})
blob('bead', (1.2, 0, 2.5), (.1, .1, .09), 'Gold', 'tassel2')
for i in range(10):
    a = TAU * i / 10
    tube('fringe', bezier([(1.2, 0, 2.44), (1.2 + .09 * math.cos(a), .09 * math.sin(a), 2.3), (1.21 + .12 * math.cos(a), .12 * math.sin(a), 2.08)], 10),
         .024, 'Cord', lambda t: {'tassel2': 1}, 6)

# ---------------------------------------------------------------- face
FACE = []   # (bone, head position)
EZ, MZ = 1.77, 1.27
for s, sx in (('L', -1), ('R', 1)):
    ex = .32 * sx
    FACE += [(f'eye.{s}', (ex, -.2, EZ), 'body'), (f'pupil.{s}', (ex, -.24, EZ - .05), f'eye.{s}'),
             (f'arc.{s}', (ex, -.2, EZ), 'body'), (f'lid.{s}', (ex, -.25, EZ + .31), 'body'), (f'brow.{s}', (ex, -.24, 2.12), 'body')]
    slab('eyeline', ellipse(ex, EZ, .215, .305), -.18, -.205, 'FaceInk', f'eye.{s}')
    slab('eyewhite', ellipse(ex, EZ, .187, .277), -.205, -.215, 'EyeWhite', f'eye.{s}')
    px, pz = ex - .025 * sx, EZ - .055
    wedge = [(px, pz)] + ellipse(px, pz, .105, .162, 32, math.radians(72), math.radians(72) + math.radians(322))
    slab('pupil', wedge, -.215, -.226, 'FaceInk', f'pupil.{s}')
    arc = [(ex + .2 * math.cos(a), EZ - .06 + .17 * math.sin(a)) for a in [math.radians(165 - 150 * i / 16) for i in range(17)]]
    slab('arc', stroke(arc, lambda t: .022 + .025 * math.sin(math.pi * t)), -.18, -.22, 'FaceInk', f'arc.{s}')
    slab('lid', ellipse(ex, EZ, .224, .315, 24, math.radians(8), math.radians(172)), -.225, -.245, 'Lid', f'lid.{s}')
    slab('lidline', stroke([(ex - .225, EZ + .043), (ex, EZ + .035), (ex + .225, EZ + .043)], lambda t: .022), -.225, -.255, 'FaceInk', f'lid.{s}')
    brow = [(ex - .17 + .34 * i / 12, 2.11 + .045 * math.sin(math.pi * i / 12)) for i in range(13)]
    width = (lambda t: .026 + .024 * t) if sx < 0 else (lambda t: .05 - .024 * t)
    slab('brow', stroke(brow, width), -.19, -.245, 'FaceInk', f'brow.{s}')

def curve(fx, fz, n=20):
    return [(fx(i / n), fz(i / n)) for i in range(n + 1)]

def mouth(kind, outline, y=-.21):
    slab(kind, outline, -.18, y, 'FaceInk', f'mouth.{kind}')

for k in ('smile', 'grin', 'frown', 'o', 'wavy', 'smirk', 'teeth'):
    FACE.append((f'mouth.{k}', (0, -.2, MZ), 'body'))
thick = lambda t: .022 + .026 * math.sin(math.pi * t)
mouth('smile', stroke(curve(lambda t: -.3 + .6 * t, lambda t: MZ + .05 - .15 * math.sin(math.pi * t)), thick))
mouth('frown', stroke(curve(lambda t: -.24 + .48 * t, lambda t: MZ - .1 + .13 * math.sin(math.pi * t)), thick))
mouth('smirk', stroke(curve(lambda t: -.24 + .5 * t, lambda t: MZ - .05 + .11 * t * t - .05 * math.sin(math.pi * t)), thick))
mouth('wavy', stroke(curve(lambda t: -.27 + .54 * t, lambda t: MZ - .03 + .045 * math.sin(3 * TAU * t / 2), 36), lambda t: .032))
mouth('o', ellipse(0, MZ - .06, .14, .18))
slab('tongue_o', ellipse(0, MZ - .16, .085, .06), -.21, -.218, 'Tongue', 'mouth.o')
top = [(-.34 + .68 * i / 16, MZ + .08 - .05 * math.sin(math.pi * i / 16)) for i in range(17)]
mouth('grin', top + [(.34 * math.cos(a), MZ + .08 - .36 * math.sin(a)) for a in [math.pi * i / 24 for i in range(1, 24)]])
slab('tongue', [(.19 * math.cos(a), MZ - .2 + .085 * math.sin(a)) for a in [math.pi * i / 16 for i in range(17)]]
     + [(-.13, MZ - .235), (0, MZ - .265), (.13, MZ - .235)], -.21, -.219, 'Tongue', 'mouth.grin')
mouth('teeth', [(-.3, MZ - .13), (-.17, MZ + .06), (.17, MZ + .06), (.3, MZ - .13), (0, MZ - .08)])
slab('toothrow', [(-.2, MZ - .045), (-.15, MZ + .025), (.15, MZ + .025), (.2, MZ - .045)], -.21, -.218, 'EyeWhite', 'mouth.teeth')

# ---------------------------------------------------------------- limbs
ARM = {}
def smooth01(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)

for s, sx in (('L', -1), ('R', 1)):
    sh, el, wr = Vector((.96 * sx, 0, 1.5)), Vector((1.23 * sx, 0, 1.25)), Vector((1.5 * sx, 0, 1.0))
    ARM[s] = (sh, el, wr)
    def arm_w(t, s=s):
        lower = smooth01((t - .3) / .4)
        return {f'arm1.{s}': 1 - lower, f'arm2.{s}': lower}
    tube('arm', [sh.lerp(wr, i / 20) for i in range(21)], .065, 'Ink', arm_w)
    d = (wr - sh).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    side = Vector((-d.z, 0, d.x)) * sx
    tube('cuff', [wr - d * .04, wr + d * .1], .135, 'Cream', lambda t, s=s: {f'hand.{s}': 1}, 20)
    blob('palm', wr + d * .24, (.16, .12, .17), 'Cream', f'hand.{s}', q)
    for k in (-1, 0, 1):
        tube('finger', [wr + d * .27 + side * (.085 * k), wr + d * (.45 - .03 * abs(k)) + side * (.125 * k)], .056, 'Cream', lambda t, s=s: {f'hand.{s}': 1})
        blob('tip', wr + d * (.45 - .03 * abs(k)) + side * (.125 * k), (.056,) * 3, 'Cream', f'hand.{s}')
    thumb = wr + d * .3 - side * .2 * (1 if d.x * side.x + d.z * side.z < 1 else 1) + Vector((0, -.04, 0))
    tube('thumb', [wr + d * .18, thumb], .055, 'Cream', lambda t, s=s: {f'hand.{s}': 1})
    blob('thumbtip', thumb, (.055,) * 3, 'Cream', f'hand.{s}')
    hip, ankle = Vector((.38 * sx, 0, .9)), Vector((.43 * sx, 0, .22))
    def leg_w(t, s=s):
        return {'body': 1 - t, f'foot.{s}': t}
    tube('leg', [hip.lerp(ankle, i / 10) for i in range(11)], .08, 'Ink', leg_w)
    blob('shoe', (.47 * sx, -.1, .15), (.25, .34, .18), 'Shoe', f'foot.{s}', floor=.03)
    blob('sole', (.47 * sx, -.1, .045), (.265, .355, .045), 'Cream', f'foot.{s}', floor=0)

# ---------------------------------------------------------------- armature
arm_data = bpy.data.armatures.new('EmiRig')
rig = bpy.data.objects.new('EmiRig', arm_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')

def bone(name, head, tail=None, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head = head
    b.tail = tail if tail is not None else Vector(head) + Vector((0, 0, .15))
    b.roll = 0
    if parent:
        b.parent = arm_data.edit_bones[parent]

bone('root', (0, 0, 0))
bone('body', (0, 0, .9), (0, 0, 1.9), 'root')
for name, head, parent in FACE:
    bone(name, head, parent=parent)
for s, sx in (('L', -1), ('R', 1)):
    sh, el, wr = ARM[s]
    bone(f'arm1.{s}', sh, el, 'body')
    bone(f'arm2.{s}', el, wr, f'arm1.{s}')
    bone(f'hand.{s}', wr, wr + (wr - el).normalized() * .4, f'arm2.{s}')
    bone(f'foot.{s}', (.43 * sx, 0, .22), parent='root')
bone('tassel1', KNOT, (.8, 0, 3.12), 'body')
bone('tassel2', (.8, 0, 3.12), (1.2, 0, 2.3), 'tassel1')
bpy.ops.object.mode_set(mode='OBJECT')

for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active = coin
bpy.ops.object.join()
coin.name = 'Emi'
coin.parent = rig
coin.modifiers.new('rig', 'ARMATURE').object = rig

# ---------------------------------------------------------------- animation
def V(x, z, y=0):
    return Vector((x, y, z)).normalized()

def wave(t, freq=1, phase=0):
    return math.sin(TAU * (t * freq + phase))

REST = dict(lift=0, squash=0, lean=0, shake=0, eyes=1.0, wide=1.0, pupil=1.0, look=(0, 0), arc=(0, 0), lid=0,
            brow=(0, 0, 0, 0), mouth='smile', msize=1.0, tassel=(0, 0),
            L=(V(.6, -.8), V(.2, -1, -.1), None), R=(V(.6, -.8), V(.2, -1, -.1), None))

def mood_pose(mood, t):
    """t in [0, 1) over one loop. Brow tuple: (left dz, left angle, right dz, right angle)."""
    p = dict(REST)
    blink = 1 - .93 * max(0, 1 - abs(t - .82) / .045)
    p['eyes'] = blink
    breathe = wave(t)
    p.update(lift=.02 * breathe, squash=.015 * breathe, tassel=(.09 * wave(t, 1, -.15), .2 * wave(t, 1, -.3)))
    if mood == 'vui-ve':
        hop = abs(wave(t, 1))
        p.update(lift=.3 * hop, squash=.13 * hop - .08, arc=(1, 1), eyes=0, mouth='grin',
                 brow=(.07, -.05, .07, .05), tassel=(.35 * wave(t, 2, .2), .6 * wave(t, 2, .05)),
                 L=(V(.9, .25), V(.25 + .2 * wave(t, 2), 1), None), R=(V(.9, .25), V(.25 + .2 * wave(t, 2), 1), None))
    elif mood == 'gian-du':
        p.update(shake=.028 * wave(t, 12), squash=-.05 + .02 * wave(t, 6), mouth='teeth', msize=1 + .07 * wave(t, 6),
                 brow=(-.07, .42, -.07, -.42), pupil=.8, tassel=(.3 + .1 * wave(t, 12), .25 * wave(t, 12, .2)),
                 L=(V(1, -.3), V(.1, 1 + .12 * wave(t, 6), -.45), V(-.9, -.2, -.3)),
                 R=(V(1, -.3), V(.1, 1 - .12 * wave(t, 6), -.45), V(-.9, -.2, -.3)))
    elif mood == 'chan-ghet':
        p.update(lean=.09 + .02 * breathe, lid=1, look=(.07, -.01), mouth='smirk', brow=(-.02, -.1, .08, -.16),
                 L=(V(.75, -.65), V(-.75, -.2, -.3), V(-.6, -.5, -.6)), R=(V(.9, -.15), V(.3, .85, -.3), V(1, -.1)))
    elif mood == 'mong-doi':
        tap = max(0, wave(t, 3))
        p.update(lift=.05 * tap, lean=-.05 * wave(t), arc=(0, 1), mouth='grin', msize=.72, look=(0, .03),
                 brow=(.08, -.1, .02, .05), tassel=(.2 * wave(t, 3, -.1), .35 * wave(t, 3, -.25)),
                 L=(V(.65, -.75), V(-.8, -.05 + .06 * tap, -.45), None),
                 R=(V(1, .15), V(.3 + .35 * wave(t, 3), 1), None))
        p['eyes'] = 1
    elif mood == 'tin-tuong':
        p.update(lift=.03 * breathe, brow=(.02, -.06, .02, .06), mouth='smile', msize=1.05,
                 L=(V(.75, -.65), V(.1, -1), None), R=(V(.45, -.8, -.4), V(-1, -.45, -.5), V(-1, -.1, -.3)))
    elif mood == 'so-hai':
        p.update(shake=.018 * wave(t, 16), squash=-.09 + .012 * wave(t, 8), lean=-.07, wide=1.08, pupil=.52,
                 look=(-.045 if t < .5 else .045, 0), mouth='wavy', brow=(.05, -.38, .05, .38),
                 tassel=(-.25 + .07 * wave(t, 16), -.3 + .14 * wave(t, 16, .3)),
                 L=(V(.4, -.7, -.6), V(-.75, .1, -.4), V(-.5, 1, -.2)), R=(V(.4, -.7, -.6), V(-.75, .1, -.4), V(-.5, 1, -.2)))
    elif mood == 'bat-ngo':
        k = smooth01((t - .08) / .1) - smooth01((t - .7) / .25)
        anticip = max(0, 1 - abs(t - .06) / .06)
        p.update(lift=.26 * k, squash=.14 * k - .16 * anticip, wide=1 + .22 * k, pupil=1 - .45 * k, mouth='o',
                 msize=.65 + .55 * k, brow=(.02 + .12 * k, -.08, .02 + .12 * k, .08), eyes=1,
                 tassel=(.22 * k - .15 * anticip, .4 * k + .1 * wave(t, 4) * k))
        arm = (V(.8 + .2 * k, -.6 + .9 * k), V(.2 + .25 * k, -1 + 2 * k, -.1), None)
        p.update(L=arm, R=arm)
    elif mood == 'buon-ba':
        p.update(lift=-.05 + .015 * breathe, squash=-.07 + .025 * breathe, lean=.03 * wave(t), mouth='frown',
                 look=(0, -.06), lid=.55, brow=(.02, -.34, .02, .34), tassel=(-.12 + .04 * breathe, -.42),
                 L=(V(.3, -1), V(0, -1, -.15), None), R=(V(.3, -1), V(0, -1, -.15), None))
    return p

bones = rig.pose.bones
for pb in bones:
    pb.rotation_mode = 'QUATERNION'

def turn(pb, world_delta, parent_delta=Quaternion()):
    """Set a bone so its total rotation is `world_delta`, given its parent's."""
    r = pb.bone.matrix_local.to_quaternion()
    pb.rotation_quaternion = r.inverted() @ parent_delta.inverted() @ world_delta @ r

def move(pb, offset):
    pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ Vector(offset)

def apply(p):
    for pb in bones:
        pb.location, pb.scale, pb.rotation_quaternion = (0, 0, 0), (1, 1, 1), (1, 0, 0, 0)
    body = bones['body']
    move(body, (p['shake'], 0, p['lift']))
    body.scale = (1 - p['squash'] * .6, 1 + p['squash'], 1 - p['squash'] * .6)
    lean = Quaternion((0, 1, 0), p['lean'])
    turn(body, lean)
    for i, (s, sx) in enumerate((('L', -1), ('R', 1))):
        w = p['wide']
        openness = max(p['eyes'], .001) if not p['arc'][i] else .001
        bones[f'eye.{s}'].scale = (w, w * openness, 1) if not p['arc'][i] else (.001,) * 3
        bones[f'pupil.{s}'].scale = (p['pupil'] / w,) * 3
        move(bones[f'pupil.{s}'], (p['look'][0], 0, p['look'][1]))
        bones[f'arc.{s}'].scale = (1, 1, 1) if p['arc'][i] else (.001,) * 3
        bones[f'lid.{s}'].scale = (1, p['lid'], 1) if p['lid'] else (.001,) * 3
        dz, ang = p['brow'][i * 2], p['brow'][i * 2 + 1]
        move(bones[f'brow.{s}'], (0, 0, dz + (.05 if p['wide'] > 1.1 else 0)))
        turn(bones[f'brow.{s}'], Quaternion((0, 1, 0), ang))
        upper, lower, hand = p[s]
        deltas, parent = [], Quaternion()
        sh, el, wr = ARM[s]
        for name, rest, target in ((f'arm1.{s}', el - sh, upper), (f'arm2.{s}', wr - el, lower), (f'hand.{s}', wr - el, hand or lower)):
            aim = Vector((target.x * sx, target.y, target.z))
            delta = rest.normalized().rotation_difference(aim)
            turn(bones[name], delta, parent)
            parent = delta
    for k in ('smile', 'grin', 'frown', 'o', 'wavy', 'smirk', 'teeth'):
        bones[f'mouth.{k}'].scale = (p['msize'],) * 3 if p['mouth'] == k else (.001,) * 3
    turn(bones['tassel1'], Quaternion((0, 1, 0), -p['tassel'][0]))
    turn(bones['tassel2'], Quaternion((0, 1, 0), -sum(p['tassel'])), Quaternion((0, 1, 0), -p['tassel'][0]))

MOODS = ('vui-ve', 'gian-du', 'chan-ghet', 'mong-doi', 'tin-tuong', 'so-hai', 'bat-ngo', 'buon-ba')
FRAMES = 48
scene.render.fps = 24
rig.animation_data_create()
for mood in MOODS:
    action = bpy.data.actions.new(mood)
    rig.animation_data.action = action
    for frame in range(FRAMES + 1):
        apply(mood_pose(mood, (frame % FRAMES) / FRAMES))
        for pb in bones:
            for path in ('location', 'rotation_quaternion', 'scale'):
                pb.keyframe_insert(path, frame=frame)
    track = rig.animation_data.nla_tracks.new()
    track.name = mood
    slot = rig.animation_data.action_slot
    strip = track.strips.new(mood, 0, action)
    strip.action_slot = slot
    rig.animation_data.action = None

apply(REST)
bpy.ops.export_scene.gltf(filepath=args[0], export_format='GLB', export_animation_mode='NLA_TRACKS',
                          export_yup=True, export_apply=False, export_force_sampling=True)
if len(args) > 1:
    bpy.ops.wm.save_as_mainfile(filepath=args[1])
print('TRIS', sum(len(p.vertices) - 2 for p in coin.data.polygons))
