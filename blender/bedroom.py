"""Fotorealistisches Schlafzimmer (Blender/Cycles), Ich-Perspektive.

Beat-Felder: shot (bed, clock, desk, calendar, window, wide, morning, notes), w.clock ("03:47"), w.cal ("TAG 3").
Ereignisse: drunk (Schwanken + Unschärfe), blink (Augen fallen zu), day (Morgensonne), nausea (starkes Kippen),
notes (Klebezettel tauchen auf).
Raum: x -2.25..2.25, y -2..2, Höhe 2.6. Fenster in der Rückwand (y = 2).
"""
import math
import random
import bpy
from mathutils import Vector

from common import M, cube, cyl, look_at, wood_floor, paint_mat, glass_mat, steel_mat, node_mat, ease, smooth, lerp, lerp3

R = random.Random(11)


def fabric(name, color, scale=180, strength=.25):
    m, N, L, b = node_mat(name)
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = .9
    b.inputs['Sheen Weight'].default_value = .6
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = scale; ns.inputs['Detail'].default_value = 4
    wv = N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 3; wv.inputs['Detail'].default_value = 2
    mx = N.new('ShaderNodeMath'); mx.operation = 'ADD'; L.new(ns.outputs['Fac'], mx.inputs[0]); L.new(wv.outputs['Fac'], mx.inputs[1])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength
    L.new(mx.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def emit_mat(name, color, strength):
    m, N, L, b = node_mat(name)
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def text(name, body, loc, rot, size, mat, extrude=.002, align='CENTER'):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.object; t.name = name; t.data.body = body; t.data.size = size; t.data.extrude = extrude
    t.data.align_x = align; t.data.align_y = 'CENTER'; t.data.materials.append(mat)
    return t


def build(S):
    o = {}
    W2, D2, HH = 2.25, 2.0, 2.6
    cube('floor', (0, 0, -.05), (6, 6, .1), wood_floor('oak'), 0)
    wall = paint_mat('bwall', (.62, .66, .70), .7)
    # Rückwand mit Fenster (x .1..1.3, z .95..2.15)
    cube('bk_l', (-1.075, D2 + .05, HH / 2), (2.35, .1, HH), wall, 0)
    cube('bk_r', (1.775, D2 + .05, HH / 2), (.95, .1, HH), wall, 0)
    cube('bk_b', (.7, D2 + .05, .475), (1.2, .1, .95), wall, 0)
    cube('bk_t', (.7, D2 + .05, 2.375), (1.2, .1, .45), wall, 0)
    cube('left', (-W2 - .05, 0, HH / 2), (.1, 5, HH), wall, 0)
    cube('right', (W2 + .05, 0, HH / 2), (.1, 5, HH), wall, 0)
    cube('front', (0, -D2 - .05, HH / 2), (5, .1, HH), wall, 0)
    cube('ceil', (0, 0, HH + .05), (6, 6, .1), paint_mat('bceil', (.85, .85, .83)), 0)
    frame = paint_mat('bframe', (.93, .93, .92), .35)
    for (x, z, w, h) in [(.1, 1.55, .06, 1.24), (1.3, 1.55, .06, 1.24), (.7, .95, 1.26, .06), (.7, 2.15, 1.26, .06), (.7, 1.55, .04, 1.2)]:
        cube('bwf', (x, D2, z), (w, .1, h), frame, .005)
    cube('bsill', (.7, D2 - .1, .93), (1.4, .22, .03), paint_mat('bsill', (.9, .9, .9), .3), .004)
    # Draußen: Himmel (Nacht/Tag) als leuchtende Fläche mit Mond, Häuser-Silhouetten
    sky_m, N, L, b = node_mat('outside')
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.name = 'daymix'
    night = N.new('ShaderNodeValToRGB'); night.color_ramp.elements[0].color = (.004, .008, .03, 1); night.color_ramp.elements[1].color = (.02, .04, .12, 1)
    day = N.new('ShaderNodeValToRGB'); day.color_ramp.elements[0].color = (1, .75, .45, 1); day.color_ramp.elements[1].color = (.45, .65, 1, 1)
    L.new(sep.outputs['Z'], night.inputs['Fac']); L.new(sep.outputs['Z'], day.inputs['Fac'])
    L.new(night.outputs['Color'], mixc.inputs[6]); L.new(day.outputs['Color'], mixc.inputs[7])
    L.new(mixc.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=1, location=(.7, D2 + 3, 2.2), rotation=(math.pi / 2, 0, 0))
    sky = bpy.context.object; sky.scale = (14, 8, 1); sky.data.materials.append(sky_m)
    bpy.ops.mesh.primitive_circle_add(radius=.35, fill_type='NGON', location=(2.0, D2 + 2.9, 3.6), rotation=(math.pi / 2, 0, 0))
    moon = bpy.context.object; moon.data.materials.append(emit_mat('moon', (.85, .9, 1), 6)); o['moon'] = moon
    sil = M('sil', (.005, .005, .01), .9)
    for i in range(6):
        hgt = R.uniform(1.5, 3.8)
        cube('house%d' % i, (-3.5 + i * 1.6, D2 + 2.5, hgt / 2 - .6), (1.3, .5, hgt), sil, 0)
        for k in range(3):
            if R.random() < .45:
                cube('lw', (-3.8 + i * 1.6 + k * .35, D2 + 2.24, hgt - 1.4 - R.uniform(0, .6)), (.18, .02, .22), emit_mat('lw', (1, .75, .4), 3), 0)
    # Bett an der linken Wand, Kopfende hinten
    bx, by = -1.35, .7
    cube('bedframe', (bx, by, .17), (1.5, 2.15, .34), wood_floor('bedwood'), .02)
    cube('headboard', (bx, by + 1.12, .6), (1.55, .08, 1.2), fabric('head', (.25, .28, .33), 120, .15), .03)
    cube('mattress', (bx, by, .42), (1.42, 2.05, .2), fabric('matt', (.9, .9, .88)), .06)
    duv = cube('duvet', (bx + .02, by - .25, .56), (1.5, 1.55, .14), fabric('duvet', (.55, .62, .72), 140, .35), .07)
    duv.rotation_euler = (0, .02, .015)
    for dx in (-.36, .36):
        p = cube('pillow', (bx + dx, by + .82, .6), (.62, .4, .16), fabric('pillow', (.93, .93, .91), 160, .3), .07)
        p.rotation_euler = (math.radians(-12), 0, R.uniform(-.05, .05))
    # Nachttisch mit Wecker und Lampe
    nt = wood_floor('ntwood')
    cube('nightstand', (-.25, 1.6, .27), (.5, .42, .54), nt, .01)
    cube('clockbody', (-.3, 1.55, .615), (.24, .09, .11), M('clockb', (.02, .02, .022), .35), .015)
    clk = text('clock', '03:47', (-.3, 1.502, .617), (math.pi / 2, 0, 0), .075, emit_mat('led', (1, .12, .05), 8), .0005)
    o['clock'] = clk
    cyl('lampbase', (-.1, 1.68, .57), .06, .04, steel_mat(.3))
    cyl('lamprod', (-.1, 1.68, .75), .008, .34, steel_mat(.3))
    bpy.ops.mesh.primitive_cone_add(radius1=.15, radius2=.1, depth=.18, location=(-.1, 1.68, .96), end_fill_type='NOTHING')
    sh = bpy.context.object; lm, N2, L2, b2 = node_mat('lampshade')
    b2.inputs['Base Color'].default_value = (.95, .88, .75, 1); b2.inputs['Transmission Weight'].default_value = .4; b2.inputs['Roughness'].default_value = .8
    sh.data.materials.append(lm)
    bpy.ops.object.light_add(type='POINT', location=(-.1, 1.68, .93)); lamp = bpy.context.object
    lamp.data.energy = 18; lamp.data.color = (1, .78, .5); lamp.data.shadow_soft_size = .05; o['lamp'] = lamp
    cube('phone', (-.38, 1.72, .545), (.08, .16, .008), M('phone', (.01, .01, .01), .15), .004)
    # Schreibtisch an der rechten Wand mit Laptop, Kalender, Klebezettel
    dw = wood_floor('deskwood')
    cube('desktop', (1.85, -.4, .74), (.7, 1.4, .035), dw, .006)
    for (dx, dy) in [(-.3, -.65), (.3, -.65), (-.3, .65), (.3, .65)]:
        cube('dleg', (1.85 + dx, -.4 + dy, .37), (.04, .04, .74), steel_mat(.35), .005)
    cube('lapbase', (1.85, -.4, .767), (.24, .34, .015), steel_mat(.25), .005)
    scr = cube('lapscreen', (1.97, -.4, .88), (.012, .34, .22), M('lapback', (.6, .6, .62), .3, 1), .004)
    scr.rotation_euler = (0, math.radians(-12), 0)
    disp = cube('lapdisp', (1.958, -.4, .885), (.002, .31, .19), emit_mat('display', (.55, .68, .95), .9), 0)
    disp.rotation_euler = (0, math.radians(-12), 0)
    bpy.ops.object.light_add(type='AREA', location=(1.9, -.4, .9), rotation=(0, math.radians(-100), 0)); ll = bpy.context.object
    ll.data.size = .3; ll.data.energy = 6; ll.data.color = (.7, .8, 1)
    cube('mug', (1.7, -.95, .8), (.08, .08, .1), paint_mat('mug', (.85, .3, .2), .3), .03)
    for i in range(3):
        b = cube('book%d' % i, (1.95, .1, .775 + i * .03), (.22, .3, .028), M('book%d' % i, [(.6, .1, .1), (.1, .25, .5), (.8, .7, .3)][i], .6), .003)
        b.rotation_euler = (0, 0, R.uniform(-.15, .15))
    cube('chair_s', (1.3, -.4, .48), (.45, .45, .05), fabric('chair', (.15, .15, .17)), .02)
    cube('chair_b', (1.06, -.4, .8), (.05, .45, .6), fabric('chair', (.15, .15, .17)), .02)
    # Wandkalender über dem Schreibtisch
    cube('calpaper', (W2 - .01, -.4, 1.55), (.01, .42, .55), M('paper', (.95, .95, .93), .8), 0)
    cube('calhead', (W2 - .016, -.4, 1.75), (.008, .42, .12), M('calred', (.75, .1, .1), .6), 0)
    cal = text('cal', 'TAG 1', (W2 - .025, -.4, 1.55), (math.pi / 2, 0, -math.pi / 2), .1, M('ink', (.05, .05, .05), .7), .001)
    o['cal'] = cal
    for gx in range(5):
        for gy in range(3):
            cube('calcell', (W2 - .0105, -.57 + gx * .085, 1.42 - gy * .07), (.001, .07, .055), M('cell', (.85, .85, .83), .8), 0)
    # Klebezettel (tauchen beim Ereignis "notes" nach und nach auf)
    notes = []
    for i in range(14):
        c = [(1, .9, .3), (1, .6, .7), (.5, .9, .6), (.5, .8, 1)][i % 4]
        n = cube('note%d' % i, (W2 - .012, -.95 + R.uniform(0, 1.2), 1.05 + R.uniform(0, .9)), (.003, .075, .075), M('note%d' % (i % 4), c, .8), 0)
        n.rotation_euler = (R.uniform(-.2, .2), 0, 0); n.hide_render = True; notes.append(n)
    o['notes'] = notes
    # Teppich, Poster, Wäsche
    cube('rug', (.3, .2, .005), (1.6, 1.1, .01), fabric('rug', (.45, .35, .3), 90, .5), .005)
    cube('poster', (-W2 + .01, -.9, 1.5), (.01, .6, .8), paint_mat('poster', (.15, .3, .45), .6), 0)
    cube('hoodie', (.4, -.4, .03), (.45, .35, .06), fabric('hoodie', (.2, .22, .3)), .03)
    # Licht: Nacht (Mond) / Tag (Sonne), Grundaufhellung
    w = bpy.data.worlds.new('bw'); S.world = w
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (.01, .015, .04, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3; o['world'] = w
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(60), 0, math.radians(200))); sun = bpy.context.object
    sun.data.angle = math.radians(1.5); o['sun'] = sun
    bpy.ops.object.light_add(type='AREA', location=(.7, D2 - .1, 1.55), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
    wl.data.shape = 'RECTANGLE'; wl.data.size, wl.data.size_y = 1.15, 1.15; o['winlight'] = wl
    bpy.ops.object.light_add(type='AREA', location=(0, -.5, HH - .05)); fill = bpy.context.object; fill.data.size = 2.5; o['fill'] = fill
    return o


SHOTS = {
    # Ich-Perspektive: (von, nach, Ziel, Brennweite)
    'bed': ((-1.25, 1.25, .78), (-1.2, 1.2, .8), (-.3, 1.55, .63), 24),
    'clock': ((-.55, 1.15, .72), (-.5, 1.22, .7), (-.3, 1.55, .615), 40),
    'desk': ((1.3, -.4, 1.18), (1.38, -.42, 1.15), (2.1, -.4, .95), 26),
    'calendar': ((1.45, -.35, 1.45), (1.6, -.38, 1.5), (2.25, -.4, 1.55), 30),
    'window': ((.3, .3, 1.5), (.4, .5, 1.52), (.7, 2.0, 1.6), 24),
    'wide': ((1.6, -1.7, 1.62), (1.45, -1.5, 1.6), (-.9, 1.2, .6), 18),
    'morning': ((-1.6, .1, .75), (-1.5, .2, .78), (.7, 2.0, 1.3), 20),
    'notes': ((1.35, -.4, 1.45), (1.45, -.45, 1.45), (2.25, -.4, 1.4), 22),
}


def update(S, o, cam, T, t, fps):
    b = T.beat(t)
    s = SHOTS.get(b.get('shot', 'wide'), SHOTS['wide'])
    k = smooth((t - b['start']) / max(.5, b['end'] - b['start'] + .3))
    p = lerp3(s[0], s[1], k)
    drunk = T.k('drunk', t, .6); naus = T.k('nausea', t, .6)
    sway = drunk * .05 + naus * .09
    hx = math.sin(t * 1.7) * .006 + math.sin(t * .9) * sway
    hz = math.sin(t * 2.3) * .005 + math.sin(t * .7 + 1) * sway * .6
    cam.location = (p[0] + hx, p[1], p[2] + hz)
    look_at(cam, Vector(s[2]) + Vector((math.sin(t * .8) * sway * 1.5, 0, math.cos(t * .6) * sway)))
    cam.rotation_euler[1] += math.sin(t * .75) * (drunk * .06 + naus * .14)
    cam.data.lens = s[3]
    # Unschärfe beim Schwanken
    cam.data.dof.use_dof = drunk + naus > .05
    cam.data.dof.focus_distance = 3.0; cam.data.dof.aperture_fstop = max(.5, 6 - 5 * min(1, drunk + naus))
    # Augen fallen zu (Sekundenschlaf): Belichtung pulsiert nach unten
    bl = T.k('blink', t, .2)
    close = 0
    if bl > 0:
        close = bl * max(0, math.sin(min(1, (T.since('blink', t) % 2.2) / 1.6) * math.pi)) ** .7
    S.view_settings.exposure = -0.9 - 7 * close
    # Tag/Nacht
    day = T.k('day', t, 1.2)
    o['sun'].data.energy = lerp(.15, 4.0, day); o['sun'].data.color = (lerp(.6, 1, day), lerp(.7, .88, day), lerp(1, .7, day))
    o['sun'].rotation_euler = (math.radians(lerp(40, 70, day)), 0, math.radians(lerp(190, 200, day)))
    o['winlight'].data.energy = lerp(3, 45, day); o['winlight'].data.color = (lerp(.5, 1, day), lerp(.6, .9, day), 1)
    o['fill'].data.energy = lerp(2, 25, day); o['fill'].data.color = (lerp(.6, 1, day), lerp(.7, .95, day), lerp(1, .9, day))
    o['lamp'].data.energy = lerp(18, 0, day)
    bpy.data.materials['outside'].node_tree.nodes['daymix'].inputs['Factor'].default_value = day
    bpy.data.materials['outside'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = lerp(1, 3, day)
    o['moon'].hide_render = day > .5
    o['world'].node_tree.nodes['Background'].inputs['Strength'].default_value = lerp(.3, 1.2, day)
    # Uhr / Kalender aus dem Beat
    wv = b.get('w') or {}
    if wv.get('clock') and o['clock'].data.body != wv['clock']:
        o['clock'].data.body = wv['clock']
    if wv.get('cal') and o['cal'].data.body != wv['cal']:
        o['cal'].data.body = wv['cal']
    nk = T.since('notes', t)
    for i, n in enumerate(o['notes']):
        n.hide_render = not (nk >= 0 and nk > i * .18)
