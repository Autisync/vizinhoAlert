"""
The home page's 3D street, made for VizinhoAlert. Needs `pip install bpy==4.5.*` (Python 3.11) and the
pictures from textures.py. Usage:
  python scene.py walk  <pictures> <out> <width> <height> <samples> <frames> [first] [step]
  python scene.py track <pictures> <out> <width> <height> 1      (where the sticker is in each picture)
  python scene.py cards <pictures> <out> <width> <height> <samples> [name ...]
"""
import json, math, os, random, sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

MODE, PICS, OUT = sys.argv[1:4]
WIDTH, HEIGHT, SAMPLES = map(int, sys.argv[4:7])
REST = sys.argv[7:]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def rgb(h):
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,)


def mat(name, color="#808080", rough=.5, metal=0, glow=0, coat=0, image=None, scale=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .05
    if glow:
        b.inputs["Emission Color"].default_value = rgb(color)
        b.inputs["Emission Strength"].default_value = glow
    if image:
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(PICS, image))
        l.new(t.outputs[0], b.inputs["Base Color"])
        if scale:
            c, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (scale,) * 3
            l.new(c.outputs["Object"], mp.inputs[0])
            # Walls face the street, so the picture lies on X and Z.
            s, j = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeCombineXYZ")
            l.new(mp.outputs[0], s.inputs[0]); l.new(s.outputs[0], j.inputs[0]); l.new(s.outputs[2], j.inputs[1])
            l.new(j.outputs[0], t.inputs[0])
    return m


def obj(name, verts, faces, material, bevel=0, seg=4, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    me.materials.append(material)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method, b.harden_normals = bevel, seg, "ANGLE", True
    o.parent = parent
    return o


def box(name, c, s, material, bevel=0, parent=None):
    x, y, z = (v / 2 for v in s)
    v = [(c[0] + i * x, c[1] + j * y, c[2] + k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    return obj(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material, bevel, parent=parent, smooth=bool(bevel))


def cyl(name, c, r, d, material, axis="Y", bevel=0, seg=48, parent=None, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d, location=c,
                                    rotation={"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis])
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments = bevel, 3
    o.parent = parent
    return o


def ball(name, c, s, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=c)
    o = bpy.context.object
    o.name, o.scale = name, s
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    o.parent = parent
    return o


def curve(points, x):
    """Smooth value at x through (x, value) points."""
    for (a, va), (b, vb) in zip(points, points[1:]):
        if x <= b:
            t = max(0, (x - a) / (b - a))
            t = t * t * (3 - 2 * t)
            return va + (vb - va) * t
    return points[-1][1]


GLASS = mat("glass", "#0c1218", .04, 0, coat=1)
TRIM = mat("trim", "#101216", .45)
TYRE = mat("tyre", "#0b0c0e", .8)
CHROME = mat("chrome", "#cfd3d8", .15, 1)
LAMP_OFF = mat("lamp off", "#9aa3ab", .08, .3, coat=1)
LAMP_ON = mat("lamp on", "#ffd9a0", .2, glow=20)
AMBER = mat("amber", "#ff7a00", .3, glow=11)
AMBER_OFF = mat("amber off", "#8a4a08", .3)
RED = mat("rear", "#7c0f12", .2, glow=.6)
PLATE = mat("plate", "#eceae2", .4)
BLUE = mat("plate blue", "#123f9c", .4)
STICKER = mat("sticker", "#ffffff", .5, image="sticker.png")
b = STICKER.node_tree.nodes["Principled BSDF"]
STICKER.node_tree.links.new(STICKER.node_tree.nodes["Image Texture"].outputs[0], b.inputs["Emission Color"])
b.inputs["Emission Strength"].default_value = .32


def panel(name, quad, material, inset=.06, lift=.006, radius=.07, parent=None, uv=False):
    """A flat rounded panel just above a four-cornered surface: windows and the sticker."""
    q = [Vector(p) for p in quad]
    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    mid = sum(q, Vector()) / 4
    q = [p + (mid - p).normalized() * inset * 1.4 + n * lift for p in q]
    pts = []
    for i in range(4):
        p, a, c = q[i], q[i - 1], q[(i + 1) % 4]
        ra, rc = min(radius, (a - p).length / 2.2), min(radius, (c - p).length / 2.2)
        s, e = p + (a - p).normalized() * ra, p + (c - p).normalized() * rc
        pts += [(1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e for t in [k / 8 for k in range(9)]] if radius else [p]
    o = obj(name, [tuple(p) for p in pts], [tuple(range(len(pts)))], material, parent=parent, smooth=False)
    if uv:
        layer = o.data.uv_layers.new()
        for loop, c in zip(o.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            layer.data[loop.index].uv = c
    return o


def car(x, y, color, lights=False, sticker=False, turn=0, hazards=False, window_open=False, damaged=False):
    root = bpy.data.objects.new("car", None)
    scene.collection.objects.link(root)
    root.location, root.rotation_euler = (x, y, 0), (0, 0, turn)
    paint = mat("paint", color, .28, .15, coat=1)
    top = [(-1.96, .60), (-1.84, .74), (-1.5, .84), (-.9, .93), (0, .96), (1.6, .97), (1.86, .88), (1.95, .7)]
    wide = [(-1.96, .60), (-1.82, .78), (-1.45, .855), (-.8, .875), (1.1, .875), (1.7, .84), (1.95, .68)]
    low = [(-1.96, .36), (-1.7, .25), (1.6, .25), (1.95, .38)]
    ys = [-1.96 + 3.91 * (.5 - .5 * math.cos(math.pi * k / 44)) for k in range(45)]
    ring, verts, faces = 40, [], []
    for yy in ys:
        t, w, lo = curve(top, yy), curve(wide, yy), curve(low, yy)
        for k in range(ring):
            a = 2 * math.pi * k / ring
            c, s = math.cos(a), math.sin(a)
            px = math.copysign(abs(c) ** (2 / 5.5), c) * w
            pz = math.copysign(abs(s) ** (2 / 4.2), s)
            z = (t + lo) / 2 + pz * (t - lo) / 2
            if pz > 0:
                px *= 1 - .07 * pz
            verts.append((px, yy, z))
    for i in range(len(ys) - 1):
        for k in range(ring):
            a, c = i * ring + k, i * ring + (k + 1) % ring
            faces.append((a, c, c + ring, a + ring))
    faces += [tuple(range(ring)), tuple(reversed(range(len(verts) - ring, len(verts))))]
    body = obj("body", verts, faces, paint, parent=root)
    for wy in (-1.22, 1.22):
        cut = cyl("arch", (0, wy, .32), .37, 3, TRIM, "X")
        m = body.modifiers.new("arch", "BOOLEAN"); m.object, m.operation = cut, "DIFFERENCE"
        cut.hide_render = True; cut.parent = root
        box("well", (0, wy, .42), (1.5, .78, .5), TRIM, parent=root)
        for sx in (-1, 1):
            cyl("tyre", (sx * .76, wy, .315), .315, .2, TYRE, "X", .035, parent=root)
            cyl("rim", (sx * .857, wy, .315), .205, .02, CHROME, "X", .006, parent=root)
            cyl("hub", (sx * .87, wy, .315), .06, .02, TRIM, "X", parent=root)
            for k in range(5):
                a = k * 2 * math.pi / 5
                cyl("gap", (sx * .868, wy + .13 * math.cos(a), .315 + .13 * math.sin(a)), .038, .008, TRIM, "X", seg=20, parent=root)
    # Cabin
    fb, ft, rt, rb = ((.755, -.98, .90), (.60, -.30, 1.44), (.59, 1.15, 1.45), (.73, 1.72, .92))
    L = [(-p[0], p[1], p[2]) for p in (fb, ft, rt, rb)]; R = [fb, ft, rt, rb]
    v = L + R
    obj("cabin", v, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (0, 1, 2, 3), (7, 6, 5, 4), (3, 7, 4, 0)], paint, .09, 8, parent=root)
    screen = (L[0], R[0], R[1], L[1])
    panel("windscreen", screen, GLASS, .075, .004, .09, root)
    panel("rear glass", (R[3], L[3], L[2], R[2]), GLASS, .09, .004, .08, root)
    lerp = lambda a, c, t: tuple(a[i] + (c[i] - a[i]) * t for i in range(3))
    for side, s in ((L, -1), (R, 1)):
        bm, tm = lerp(side[0], side[3], .47), lerp(side[1], side[2], .40)
        for n, q in (("front", (side[0], bm, tm, side[1])), ("back", (bm, side[3], side[2], tm))):
            q = q if s > 0 else (q[1], q[0], q[3], q[2])
            if window_open and s < 0 and n == "front":
                dark = panel("opening", q, mat("inside", "#ffb35c", .9, glow=.35), .075, .004, .05, root)
                half = (q[0], q[1], lerp(q[1], q[2], .36), lerp(q[0], q[3], .36))
                panel("window", half, GLASS, .03, .012, .02, root)
            else:
                panel("window", q, GLASS, .075, .004, .05, root)
        box("handle", (s * .885, .42, .80), (.03, .17, .03), CHROME, .01, root)
        box("door line", (s * .872, .12, .62), (.012, .008, .5), TRIM, parent=root)
        if not (damaged and s > 0):
            box("mirror arm", (s * .84, -.72, .96), (.16, .04, .03), TRIM, .01, root)
            ball("mirror", (s * .96, -.72, 1.0), (.10, .06, .075), paint, root)
    # Face
    for s in (-1, 1):
        broken = damaged and s > 0
        cyl("lamp ring", (s * .56, -1.86, .64), .155, .16, CHROME, "Y", .02, parent=root)
        lamp = ball("lamp", (s * .56, -1.925, .64), (.13, .05, .13), TRIM if broken else LAMP_ON if lights else LAMP_OFF, root)
        cyl("indicator", (s * .56, -1.90, .435), .045, .1, AMBER if hazards else AMBER_OFF, "Y", .01, parent=root)
        if hazards:
            box("flash", (s * .60, -1.95, .435), (.2, .05, .085), AMBER, .02, root)
            box("side flash", (s * .875, -1.02, .80), (.02, .11, .05), AMBER, .008, root)
        if lights:
            d = bpy.data.lights.new("beam", "SPOT")
            d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = 420, (1, .80, .52), 1.15, .9, .09
            o = bpy.data.objects.new("beam", d); scene.collection.objects.link(o)
            o.location, o.parent = (s * .56, -2.03, .64), root
            o.rotation_euler = Vector((0, -1, -.16)).to_track_quat("-Z", "Y").to_euler()
        if hazards:
            d = bpy.data.lights.new("blink", "POINT"); d.energy, d.color = 95, (1, .38, .03)
            o = bpy.data.objects.new("blink", d); scene.collection.objects.link(o); o.location, o.parent = (s * .62, -2.1, .45), root
    box("grille", (0, -1.945, .58), (.58, .05, .085), TRIM, .03, root)
    box("bumper", (0, -1.93, .37), (1.16, .12, .11), TRIM, .04, root)
    box("plate", (0, -2.0, .385), (.44, .015, .1), PLATE, .005, root)
    box("plate eu", (-.2, -2.009, .385), (.035, .004, .095), BLUE, parent=root)
    bpy.ops.object.text_add(location=(.015, -2.012, .353), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.data.body, t.data.size, t.data.align_x, t.data.extrude = "VIZINHO", .085, "CENTER", .001
    t.data.materials.append(TRIM); t.parent = root
    for s in (-1, 1):
        box("wiper", (s * .3 - .1, -.96, .945), (.5, .012, .012), TRIM, parent=root).rotation_euler = (0, 0, 0)
        box("rear lamp", (s * .66, 1.9, .74), (.16, .08, .16), RED, .03, root)
    if sticker:
        lo, hi = Vector(fb), Vector(ft)
        up = Vector((0, hi.y - lo.y, hi.z - lo.z)).normalized()
        w, h = .215, .285
        o = Vector((.27, lo.y, lo.z)) + up * .17
        q = [o, o + Vector((w, 0, 0)), o + Vector((w, 0, 0)) + up * h, o + up * h]
        panel("sticker", [tuple(p) for p in q], STICKER, 0, .009, 0, root, uv=True)
        root["sticker"] = tuple(sum(q, Vector()) / 4 + Vector((x, y, 0)))
        root["corners"] = [c for p in q for c in p + Vector((x, y, 0))]
        root["normal"] = tuple(Vector((1, 0, 0)).cross(up))
    return root


# Street -----------------------------------------------------------------------------------------
def ground(name, size, c, kind):
    m = mat(name, "#3a3d42", .35)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    co, no, ramp, bump = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeBump")
    if kind == "road":
        no.inputs["Scale"].default_value = .55
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .42, .62
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.09,) * 3 + (1,), (.5,) * 3 + (1,)
        l.new(co.outputs["Object"], no.inputs[0]); l.new(no.outputs[0], ramp.inputs[0]); l.new(ramp.outputs[0], b.inputs["Roughness"])
        fine = n.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 90
        l.new(co.outputs["Object"], fine.inputs[0]); l.new(fine.outputs[0], bump.inputs["Height"])
        bump.inputs["Strength"].default_value = .12
        b.inputs["Base Color"].default_value = rgb("#33363c")
    else:  # calcada: pale stones with a dark wave
        vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 11; vo.inputs["Randomness"].default_value = .45
        wa = n.new("ShaderNodeTexWave"); wa.inputs["Scale"].default_value = .32; wa.inputs["Distortion"].default_value = 0; wa.bands_direction = "Y"
        sep, comb, sin, add = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeCombineXYZ"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
        mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 3.2
        amp = n.new("ShaderNodeMath"); amp.operation = "MULTIPLY"; amp.inputs[1].default_value = .22
        sin.operation, add.operation = "SINE", "ADD"
        l.new(co.outputs["Object"], sep.inputs[0]); l.new(sep.outputs[0], mul.inputs[0]); l.new(mul.outputs[0], sin.inputs[0]); l.new(sin.outputs[0], amp.inputs[0])
        l.new(amp.outputs[0], add.inputs[0]); l.new(sep.outputs[1], add.inputs[1]); l.new(add.outputs[0], comb.inputs[1]); l.new(comb.outputs[0], wa.inputs[0])
        ramp.color_ramp.interpolation = "CONSTANT"; ramp.color_ramp.elements[1].position = .62
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb("#b9b4a6"), rgb("#33363b")
        l.new(wa.outputs[0], ramp.inputs[0]); l.new(ramp.outputs[0], b.inputs["Base Color"])
        l.new(co.outputs["Object"], vo.inputs[0]); cl = n.new("ShaderNodeClamp"); cl.inputs[2].default_value = .06
        l.new(vo.outputs[0], cl.inputs[0]); l.new(cl.outputs[0], bump.inputs["Height"]); bump.inputs["Strength"].default_value = 1; bump.inputs["Distance"].default_value = .25
    l.new(bump.outputs[0], b.inputs["Normal"])
    return box(name, c, size, m)


ground("road", (60, 24, .2), (0, -10.0, -.1), "road")
ground("pavement", (60, 2.6, .32), (0, 3.45, -.02), "stone")
box("kerb", (0, 2.1, .07), (60, .16, .17), mat("kerb", "#8f8c84", .7), .02)
LINE = mat("line", "#d9d7cf", .6)
for k in range(-6, 7):
    box("bay", (k * 2.55 + 1.275, -.1, .003), (.1, 4.3, .008), LINE)

STONE = mat("stone", "#b7ae9c", .75)
WARM = [mat(f"warm{i}", c, .6, glow=g) for i, (c, g) in enumerate((("#ffa94f", 1.5), ("#ffbd78", 1.05), ("#ff943c", 1.15)))]
DARK = mat("window dark", "#0e1620", .08, coat=1)
FRAME = mat("frame", "#e8e4d8", .5)
IRON = mat("iron", "#15171a", .5, .6)
WALLS = [mat("tile", image="tile.png", rough=.16, scale=3.4), mat("ochre", "#b9853f", .85), mat("rose", "#a8665b", .85), mat("white", "#b9bcc0", .85), mat("green", "#4f7467", .85)]
Y = 4.8
x = -19.5
for i, (w, wall, lit) in enumerate(((6.5, 3, 0), (6.5, 1, 1), (6.4, 4, 0), (7.2, 0, 1), (6.4, 2, 1), (6.5, 3, 0))):
    cx = x + w / 2; x += w
    h = 9.5 + (i % 3) * .8
    box("house", (cx, Y + 2, h / 2), (w, 4, h), WALLS[wall])
    box("plinth", (cx, Y - .03, .42), (w, .1, .7), STONE, .01)
    for z in (3.55, 6.6):
        box("band", (cx, Y - .05, z), (w, .14, .16), STONE, .02)
    for c in range(3):
        wx = cx + (c - 1) * w / 3.15
        for floor, (z, hh) in enumerate(((1.75, 2.1), (5.0, 2.0), (8.0, 1.8))):
            door = floor == 0 and c == (i % 3)
            hh2, z2 = (2.75, 1.5) if door else (hh, z)
            box("surround", (wx, Y - .03, z2), (1.34, .12, hh2 + .28), STONE, .02)
            on = (i * 5 + c * 3 + floor * 2) % 4 == 0 if not lit else (i + c * 2 + floor) % 3 != 1
            if door:
                box("door", (wx, Y - .08, z2), (1.06, .08, hh2), mat("door", ("#23513f", "#6d2323", "#274a6b")[i % 3], .35, coat=.5), .02)
                box("fanlight", (wx, Y - .125, z2 + hh2 / 2 - .28), (.9, .02, .36), WARM[0])
                continue
            box("pane", (wx, Y - .085, z2), (1.06, .04, hh2), WARM[(i + c + floor) % 3] if on else DARK)
            box("mullion", (wx, Y - .12, z2), (.06, .05, hh2), FRAME)
            for zz in (-.5, .5, .17):
                box("bar", (wx, Y - .12, z2 + zz * hh2), (1.1, .05, .06), FRAME)
            if floor == 1:
                box("slab", (wx, Y - .3, z2 - hh2 / 2 - .1), (1.6, .6, .09), STONE, .02)
                for k in range(13):
                    box("rail", (wx - .74 + k * .1233, Y - .56, z2 - hh2 / 2 + .38), (.018, .018, .85), IRON)
                box("rail top", (wx, Y - .56, z2 - hh2 / 2 + .82), (1.54, .04, .035), IRON)


def light(kind, c, energy, color, size=1, aim=None):
    d = bpy.data.lights.new(kind, kind); d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(kind, d); scene.collection.objects.link(o); o.location = c
    o.visible_glossy = kind != "AREA"     # no big rectangles mirrored in the glass
    if aim:
        o.rotation_euler = (Vector(aim) - Vector(c)).to_track_quat("-Z", "Y").to_euler()
    return o


for lx in (-7.2, 3.95, 12.5):
    cyl("post", (lx, 2.55, 2.0), .05, 4, IRON, "Z", r2=.035)
    cyl("foot", (lx, 2.55, .25), .12, .5, IRON, "Z", r2=.07)
    cyl("lantern", (lx, 2.55, 4.15), .11, .38, mat("lantern", "#ffc27a", .4, glow=12), "Z", r2=.17, seg=6)
    cyl("cap", (lx, 2.55, 4.42), .22, .16, IRON, "Z", r2=.02, seg=6)
    light("POINT", (lx, 2.45, 3.85), 230, (1, .62, .30), .16)
light("AREA", (-7, -13, 11), 620, (.36, .56, 1), 9, (0, 0, 0))     # moonlight
light("AREA", (4, -9, 5), 70, (.55, .75, 1), 5, (0, -1, .8))        # soft fill on the cars

world = bpy.data.worlds.new("night"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = rgb("#16263f"); world.node_tree.nodes["Background"].inputs[1].default_value = .55

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
r = scene.render
r.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .03; scene.cycles.max_bounces = 5; scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
scene.cycles.sample_clamp_indirect = 4
r.resolution_x, r.resolution_y, r.use_persistent_data = WIDTH, HEIGHT, True
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"; scene.view_settings.exposure = .6
# A little glow round the lamps.
scene.use_nodes = True
n, l = scene.node_tree.nodes, scene.node_tree.links
n.clear()
rl, gl, co = n.new("CompositorNodeRLayers"), n.new("CompositorNodeGlare"), n.new("CompositorNodeComposite")
gl.glare_type = "BLOOM"; gl.quality = "HIGH"
gl.inputs["Threshold"].default_value = 1.6; gl.inputs["Strength"].default_value = .32; gl.inputs["Size"].default_value = .5
l.new(rl.outputs[0], gl.inputs[0]); l.new(gl.outputs[0], co.inputs[0])


def aim(pos, target, lens):
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def shoot(path):
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print("DONE", path, flush=True)


OURS = "#efece4"
if MODE in ("walk", "track"):
    frames, first, step = (97, 0, 1) if MODE == "track" else (int(REST[0]), int(REST[1]) if len(REST) > 1 else 0, int(REST[2]) if len(REST) > 2 else 1)
    ours = car(0, 0, OURS, lights=True, sticker=True)
    for k, c, t in ((-3, "#3b5b7d", .01), (-2, "#7a2f2b", 0), (-1, "#2c3138", -.015), (1, "#4d6b5d", .012), (2, "#94989d", 0), (4, "#2b3f5c", 0)):
        car(k * 2.55, .05, c, turn=t)
    st, nn = Vector(ours["sticker"]), Vector(ours["normal"])
    tall = HEIGHT > WIDTH
    a, az = Vector((0, -12.2, 1.6)), Vector((0, 1.5, 3.1) if tall else (-2.7, 1.5, 2.1))
    bpos = st + nn * (.62 if tall else .60) + (Vector() if tall else Vector((-.19, 0, 0)))
    end = st + Vector((0, 0, .09) if tall else (-.19, 0, .01))     # leaves room for the words on the page
    track = []
    for f in range(first, frames, step):
        p = f / (frames - 1)
        q = 1 - (1 - p) ** 1.25                       # steady walk that slows at the glass
        pos = a.lerp(bpos, q)
        pos.z += .28 * math.sin(math.pi * q) + .018 * math.sin(p * 26) * (1 - p)   # over the bonnet, with a walking sway
        look = az.lerp(end, min(1, q * 1.12) ** (1.6 if tall else 1.1))
        aim(pos, look, 24 if tall else 30)
        if MODE == "track":
            bpy.context.view_layer.update()
            c = list(ours["corners"])
            at = [world_to_camera_view(scene, cam, Vector(c[i:i + 3])) for i in range(0, 12, 3)]
            xs, ys = [v.x for v in at], [1 - v.y for v in at]
            track.append([round(v, 4) for v in (min(xs), min(ys), max(xs), max(ys))])
            continue
        shoot(f"{OUT}/f_{f + 1:04d}.png")
    if track:
        with open(f"{OUT}/track.json", "w") as file:
            json.dump(track, file)
else:
    views = {
        "lights_on": dict(car=dict(lights=True), pos=(-1.9, -6.2, 1.15), look=(0, -.6, .85)),
        "window_open": dict(car=dict(window_open=True), pos=(-4.6, -3.2, 1.75), look=(-.1, -.1, .9)),
        "alarm": dict(car=dict(hazards=True), pos=(2.1, -5.0, 1.2), look=(0, -.4, .85)),
        "damage_spotted": dict(car=dict(damaged=True), pos=(2.6, -4.4, 1.25), look=(.42, -1.2, .72)),
        "towing_risk": dict(car={}, pos=(-2.6, -5.9, 1.35), look=(-.35, -.4, 1.05), prop="sign"),
        "obstruction": dict(car=dict(turn=math.pi / 2), at=(.2, -4.0), pos=(1.9, -10.4, 1.9), look=(.1, -3.0, 1.0)),
        "parking_issue": dict(car=dict(turn=.42), at=(-.95, -.5), pos=(-1.2, -7.0, 2.7), look=(-.4, -.5, .55)),
        "general": dict(car={}, pos=(-2.2, -5.0, 1.75), look=(0, -.3, 1.15), prop="cat"),
    }
    BLACK = mat("cat", "#17181b", .7)
    EYES = mat("eyes", "#ffd24a", .3, glow=5)

    def sign():
        cyl("pole", (-1.45, -2.0, 1.15), .03, 2.3, CHROME, "Z")
        cyl("disc", (-1.45, -2.05, 2.05), .3, .02, mat("sign red", "#c3161c", .4), "Y")
        cyl("disc in", (-1.45, -2.065, 2.05), .24, .02, mat("sign blue", "#1746a8", .4), "Y")
        for a in (math.pi / 4, -math.pi / 4):
            o = box("cross", (0, 0, 0), (.5, .012, .06), bpy.data.materials["sign red"])
            o.location, o.rotation_euler = (-1.45, -2.08, 2.05), (0, a, 0)
        light("SPOT", (-2.6, -5.2, 2.6), 60, (1, .9, .8), .2, (-1.45, -2, 2.05))

    def cat():
        ball("cat body", (.12, -.02, 1.60), (.13, .17, .19), BLACK)
        ball("cat chest", (.12, -.10, 1.66), (.095, .10, .15), BLACK)
        ball("cat head", (.10, -.16, 1.86), (.10, .095, .088), BLACK)
        for s in (-1, 1):
            cyl("ear", (.10 + s * .058, -.15, 1.95), .04, .09, BLACK, "Z", r2=.004, seg=14)
            ball("eye", (.095 + s * .038, -.245, 1.87), (.016, .01, .02), EYES)
            ball("paw", (.12 + s * .05, -.19, 1.485), (.035, .06, .028), BLACK)
        for k in range(40):
            t = k / 39
            ball("tail", (.2 + .34 * t, .08 - .1 * t, 1.5 + .2 * t ** 3), (.03 - .008 * t,) * 3, BLACK)
    for name in REST or views:
        v = views[name]
        o = car(*v.get("at", (0, 0)), OURS, **v["car"])
        before = set(bpy.data.objects)
        if "prop" in v:
            {"sign": sign, "cat": cat}[v["prop"]]()
        props = set(bpy.data.objects) - before
        others = [car(k * 2.55 if k > 0 else k * 2.55 - (1.6 if name in ("window_open", "parking_issue") else 0), .05, c) for k, c in ((-1, "#2c3138"), (1, "#4d6b5d"), (2, "#7a2f2b"))]
        if name == "obstruction":
            others.append(car(0, .05, "#2b3f5c"))
        aim(v["pos"], v["look"], 34)
        shoot(f"{OUT}/{name}.png")
        for root in [o] + others:
            for c in list(root.children):
                bpy.data.objects.remove(c)
        for c in props:
            bpy.data.objects.remove(c)
