"""Bausteine für fotorealistische Welten in Blender (Cycles): Materialien, Formen, Zeitleiste."""
import math
import bpy
from mathutils import Vector


def ease(t):
    t = max(0., min(1., t)); return 1 - (1 - t) ** 3


def smooth(t):
    t = max(0., min(1., t)); return t * t * (3 - 2 * t)


def lerp(a, b, k):
    return a + (b - a) * k


def lerp3(a, b, k):
    return tuple(lerp(a[i], b[i], k) for i in range(3))


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


# ---------------------------------------------------------------- Formen
def cube(name, loc, size, mat, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        m = o.modifiers.new('b', 'BEVEL'); m.width = min(bevel, min(size) / 2.2); m.segments = 3
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def cyl(name, loc, r, h, mat, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    m = o.modifiers.new('b', 'BEVEL'); m.width = min(.004, r / 3, h / 3); m.segments = 2
    bpy.ops.object.shade_smooth()
    return o


# ---------------------------------------------------------------- Materialien
def M(name, color, rough=.5, metal=0.):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def node_mat(name):
    m = bpy.data.materials.new(name)
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']


def _math(N, op, a=None, b=None, name=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    if name:
        n.name = name
    if a is not None and not hasattr(a, 'is_linked'):
        n.inputs[0].default_value = a
    if b is not None and not hasattr(b, 'is_linked'):
        n.inputs[1].default_value = b
    return n


def paint_mat(name, color, rough=.55):
    """Wandfarbe/Lack mit feiner Unregelmäßigkeit."""
    m, N, L, b = node_mat(name)
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 300
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .03
    L.new(ns.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def wood_floor(name='wood'):
    m, N, L, b = node_mat(name)
    tc = N.new('ShaderNodeTexCoord')
    br = N.new('ShaderNodeTexBrick'); br.offset = .5; br.offset_frequency = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = .003
    br.inputs['Brick Width'].default_value = 1.2; br.inputs['Row Height'].default_value = .16
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (.72, .72, .72, 1)
    br.inputs['Mortar'].default_value = (.25, .25, .25, 1); br.inputs['Bias'].default_value = 0
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 14, 1)
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 2.5; ns.inputs['Detail'].default_value = 8; ns.inputs['Distortion'].default_value = 3
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (.20, .10, .045, 1); cr.color_ramp.elements[1].color = (.48, .29, .15, 1)
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], ns.inputs['Vector']); L.new(ns.outputs['Fac'], cr.inputs['Fac'])
    L.new(tc.outputs['Object'], br.inputs['Vector'])
    L.new(cr.outputs['Color'], mix.inputs[6]); L.new(br.outputs['Color'], mix.inputs[7]); L.new(mix.outputs[2], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .28; rr.inputs['To Max'].default_value = .5
    L.new(ns.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .25
    L.new(br.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = .5
    return m


def tiles_mat():
    m, N, L, b = node_mat('tiles')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
    br = N.new('ShaderNodeTexBrick'); br.offset = .5
    br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .004; br.inputs['Mortar Smooth'].default_value = .3
    br.inputs['Brick Width'].default_value = .15; br.inputs['Row Height'].default_value = .075
    br.inputs['Color1'].default_value = (.92, .93, .92, 1); br.inputs['Color2'].default_value = (.88, .9, .89, 1)
    br.inputs['Mortar'].default_value = (.5, .49, .46, 1)
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], br.inputs['Vector'])
    L.new(br.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .6; bump.inputs['Distance'].default_value = .002
    L.new(br.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .08; b.inputs['Coat Weight'].default_value = .3
    return m


def stone_mat(name, color):
    m, N, L, b = node_mat(name)
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 60; ns.inputs['Detail'].default_value = 10
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (color[0] * .8, color[1] * .8, color[2] * .8, 1); cr.color_ramp.elements[1].color = (*color, 1)
    L.new(ns.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .18
    return m


def steel_mat(rough=.28):
    name = 'steel%.2f' % rough
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    m, N, L, b = node_mat(name)
    b.inputs['Base Color'].default_value = (.78, .78, .8, 1); b.inputs['Metallic'].default_value = 1
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 400
    mp = N.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = rough * .8; mp.inputs['To Max'].default_value = rough * 1.2
    L.new(ns.outputs['Fac'], mp.inputs['Value']); L.new(mp.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Anisotropic'].default_value = .4
    return m


def glass_mat():
    m = bpy.data.materials.get('glass')
    if m:
        return m
    m, N, L, b = node_mat('glass')
    b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.45
    return m


def _gen_coords(N, L):
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    dx = _math(N, 'SUBTRACT', None, .5); L.new(sep.outputs['X'], dx.inputs[0])
    dy = _math(N, 'SUBTRACT', None, .5); L.new(sep.outputs['Y'], dy.inputs[0])
    cx = N.new('ShaderNodeCombineXYZ'); L.new(dx.outputs[0], cx.inputs['X']); L.new(dy.outputs[0], cx.inputs['Y'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(cx.outputs[0], ln.inputs[0])
    r = _math(N, 'MULTIPLY', None, 2); L.new(ln.outputs['Value'], r.inputs[0])     # 0 Mitte .. 1 Rand
    return tc, sep, r


def fire_mat():
    """Volumetrische Flamme: Kegelform × animiertes 4D-Rauschen, Farbe von weiß-gelb bis dunkelrot."""
    m = bpy.data.materials.new('fire'); N = m.node_tree.nodes; L = m.node_tree.links; N.remove(N['Principled BSDF'])
    tc, sep, r = _gen_coords(N, L)
    h = sep.outputs['Z']
    inv = _math(N, 'SUBTRACT', 1.0); L.new(h, inv.inputs[1])
    wid = _math(N, 'POWER', None, .8); L.new(inv.outputs[0], wid.inputs[0])
    wid2 = _math(N, 'MULTIPLY', None, .95); L.new(wid.outputs[0], wid2.inputs[0])
    ratio = _math(N, 'DIVIDE'); L.new(r.outputs[0], ratio.inputs[0]); L.new(wid2.outputs[0], ratio.inputs[1])
    shape = _math(N, 'SUBTRACT', 1.0); L.new(ratio.outputs[0], shape.inputs[1]); shape.use_clamp = True
    mp = N.new('ShaderNodeMapping'); mp.name = 'map'; mp.inputs['Scale'].default_value = (5.0, 5.0, 1.8)
    L.new(tc.outputs['Generated'], mp.inputs['Vector'])
    ns = N.new('ShaderNodeTexNoise'); ns.name = 'noise'; ns.noise_dimensions = '4D'
    ns.inputs['Scale'].default_value = 1.6; ns.inputs['Detail'].default_value = 3; ns.inputs['Roughness'].default_value = .6; ns.inputs['Distortion'].default_value = 1.2
    L.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nn = N.new('ShaderNodeMapRange'); nn.inputs['From Min'].default_value = .38; nn.inputs['From Max'].default_value = .66
    L.new(ns.outputs['Fac'], nn.inputs['Value'])
    shp = _math(N, 'POWER', None, .6); L.new(shape.outputs[0], shp.inputs[0])
    fl = _math(N, 'MULTIPLY'); L.new(shp.outputs[0], fl.inputs[0]); L.new(nn.outputs[0], fl.inputs[1])
    hf = _math(N, 'MULTIPLY', None, .35); L.new(h, hf.inputs[0])
    fl2 = _math(N, 'SUBTRACT'); L.new(fl.outputs[0], fl2.inputs[0]); L.new(hf.outputs[0], fl2.inputs[1]); fl2.use_clamp = True
    sharp = N.new('ShaderNodeMapRange'); sharp.inputs['From Min'].default_value = .05; sharp.inputs['From Max'].default_value = .8
    L.new(fl2.outputs[0], sharp.inputs['Value']); fl2 = sharp
    cr = N.new('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position = .08; el[0].color = (0, 0, 0, 1); el[1].position = .75; el[1].color = (1, .85, .45, 1)
    e = el.new(.22); e.color = (.7, .08, .01, 1); e = el.new(.42); e.color = (1, .32, .03, 1)
    L.new(fl2.outputs[0], cr.inputs['Fac'])
    st = _math(N, 'MULTIPLY', None, 90, name='strength'); L.new(fl2.outputs[0], st.inputs[0])
    em = N.new('ShaderNodeEmission'); L.new(cr.outputs['Color'], em.inputs['Color']); L.new(st.outputs[0], em.inputs['Strength'])
    L.new(em.outputs[0], N['Material Output'].inputs['Volume'])
    return m


def smoke_mat():
    m = bpy.data.materials.new('smoke'); N = m.node_tree.nodes; L = m.node_tree.links; N.remove(N['Principled BSDF'])
    tc, sep, r = _gen_coords(N, L)
    edge = _math(N, 'SUBTRACT', 1.0); L.new(r.outputs[0], edge.inputs[1]); edge.use_clamp = True
    top = _math(N, 'SUBTRACT', 1.0); L.new(sep.outputs['Z'], top.inputs[1]); top.use_clamp = True
    sh = _math(N, 'MULTIPLY'); L.new(edge.outputs[0], sh.inputs[0]); L.new(top.outputs[0], sh.inputs[1])
    mp = N.new('ShaderNodeMapping'); mp.name = 'map'; mp.inputs['Scale'].default_value = (2, 1.6, 1.4)
    L.new(tc.outputs['Generated'], mp.inputs['Vector'])
    ns = N.new('ShaderNodeTexNoise'); ns.name = 'noise'; ns.noise_dimensions = '4D'
    ns.inputs['Scale'].default_value = 2.5; ns.inputs['Detail'].default_value = 2
    L.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nr = N.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = .42; nr.inputs['From Max'].default_value = .75
    L.new(ns.outputs['Fac'], nr.inputs['Value'])
    d = _math(N, 'MULTIPLY'); L.new(sh.outputs[0], d.inputs[0]); L.new(nr.outputs['Result'], d.inputs[1])
    dens = _math(N, 'MULTIPLY', None, 3.5, name='dens'); L.new(d.outputs[0], dens.inputs[0])
    # nur Absorption (kein Streulicht) – sieht bei dunklem Rauch fast gleich aus und ist viel schneller
    pv = N.new('ShaderNodeVolumeAbsorption'); pv.inputs['Color'].default_value = (.12, .11, .11, 1)
    L.new(dens.outputs[0], pv.inputs['Density']); L.new(pv.outputs[0], N['Material Output'].inputs['Volume'])
    return m


# ---------------------------------------------------------------- Zeitleiste (wie world/common.js)
class Timeline:
    def __init__(self, tl):
        self.beats = tl; self.ev = {}
        for b in tl:
            for k, v in (b.get('ev') or {}).items():
                on, off = (v if isinstance(v, list) else [v, None])
                a = b['start'] + ((b['end'] - b['start']) if on == 'end' else on)
                e = b['end'] if off is None else b['start'] + off
                L = self.ev.setdefault(k, [])
                if L and a <= L[-1][1] + .5:
                    L[-1][1] = max(L[-1][1], e)
                else:
                    L.append([a, e])

    def beat(self, t):
        cur = self.beats[0]
        for b in self.beats:
            if t >= b['start']:
                cur = b
        return cur

    def k(self, name, t, dur=.4):
        v = 0.
        for on, off in self.ev.get(name, []):
            v = max(v, ease((t - on) / dur) * (1 - ease((t - off) / dur)))
        return v

    def on(self, name, t):
        return any(a <= t < e for a, e in self.ev.get(name, []))

    def since(self, name, t):
        s = -1.
        for on, _ in self.ev.get(name, []):
            if t >= on:
                s = t - on
        return s
