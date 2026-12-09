"""Fotorealistische Küche (Blender/Cycles) aus der Ich-Perspektive.

Ereignisse (wie in der three.js-Welt): quake, under, run, sizzle, fire, smoke, lid, water, scared, turn.
Shots: wide, stove, hood, table, door, shelf, guy (=Blick auf Herd über die Schulter), run.
Alle Maße in Metern, Z ist oben. Rückwand bei y = 3.
"""
import math
import random
import bpy
from mathutils import Vector

from common import (M, cube, cyl, node_mat, look_at, wood_floor, tiles_mat, stone_mat, steel_mat, paint_mat,
                    glass_mat, fire_mat, smoke_mat, ease, smooth, lerp, lerp3)

R = random.Random(4)


def build(S):
    o = {}
    # ---------------------------------------------------------------- Raum
    cube('floor', (0, 0, -.05), (14, 14, .1), wood_floor(), 0)
    wall = paint_mat('wall', (.83, .79, .72))
    # Rückwand mit Fensteröffnung (x -2.3..-0.9, z 1.35..2.45)
    cube('back_l', (-4.15, 3.05, 1.5), (3.7, .1, 4), wall, 0)
    cube('back_r', (2.75, 3.05, 1.5), (7.3, .1, 4), wall, 0)
    cube('back_b', (-1.6, 3.05, .675), (1.4, .1, 1.35), wall, 0)
    cube('back_t', (-1.6, 3.05, 3.225), (1.4, .1, 1.55), wall, 0)
    cube('left', (-4.5, 0, 1.5), (.1, 14, 4), paint_mat('wall2', (.80, .76, .70)), 0)
    cube('ceiling', (0, 0, 3.05), (14, 14, .1), paint_mat('ceil', (.9, .9, .88)), 0)
    frame = paint_mat('frame', (.95, .95, .94), .35)
    for (x, z, w, h) in [(-2.3, 1.9, .06, 1.2), (-.9, 1.9, .06, 1.2), (-1.6, 1.33, 1.46, .06), (-1.6, 2.47, 1.46, .06), (-1.6, 1.9, .04, 1.1)]:
        cube('wf', (x, 3.0, z), (w, .12, h), frame, .005)
    cube('sill', (-1.6, 2.9, 1.31), (1.6, .25, .04), stone_mat('sill', (.85, .85, .83)), .005)
    # Garten draußen: Wiese + Bäume (unscharf durchs Fenster)
    cube('lawn', (-1.6, 14, -.2), (40, 20, .2), M('grass', (.18, .32, .09), .9), 0)
    for i in range(7):
        x, y = -8 + i * 2.6 + R.uniform(-.5, .5), 9 + R.uniform(0, 6)
        cyl('trunk', (x, y, 1.2), .18, 2.4, M('bark', (.2, .13, .08), .9))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.6 + R.uniform(0, .6), location=(x, y, 3.2))
        t = bpy.context.object; t.data.materials.append(M('leaf%d' % i, (.12 + R.uniform(0, .05), .3 + R.uniform(0, .08), .08), .8))
    # Tür links (Türrahmen) zum Flur
    for (y, w) in [(-.3, .08), (1.1, .08)]:
        cube('door_j', (-4.43, y, 1.05), (.12, w, 2.1), frame, .01)
    cube('door_h', (-4.43, .4, 2.12), (.12, 1.48, .08), frame, .01)
    cube('hall', (-5.2, .4, 1.05), (.1, 1.4, 2.1), paint_mat('hall', (.7, .62, .5)), 0)
    # ---------------------------------------------------------------- Küchenzeile
    cab = paint_mat('cab', (.22, .36, .34), .38)
    cube('cab', (.9, 2.66, .43), (5.6, .64, .86), cab, .008)
    for i in range(5):
        cube('gap%d' % i, (-1.6 + i * 1.12, 2.335, .43), (.006, .01, .8), M('gap', (.02, .02, .02), .9), 0)
        cube('hdl%d' % i, (-1.33 + i * 1.12, 2.31, .74), (.32, .025, .02), steel_mat(), .006)
    cube('kick', (.9, 2.72, .05), (5.6, .5, .1), M('kick', (.05, .05, .05), .6), 0)
    cube('top', (.9, 2.62, .885), (5.7, .70, .04), stone_mat('top', (.86, .84, .80)), .004)
    cube('tiles', (.9, 2.995, 1.24), (5.7, .01, .66), tiles_mat(), 0)
    cube('hob', (1.1, 2.64, .907), (.76, .52, .008), M('hob', (.01, .01, .012), .06), .003)
    for (dx, dy, r) in [(-.17, -.1, .1), (.17, -.1, .08), (-.17, .12, .08), (.17, .12, .1)]:
        cyl('ring', (1.1 + dx, 2.64 + dy, .9115), r, .001, M('ring', (.035, .035, .037), .25))
    # Spüle
    cube('sink', (-.6, 2.62, .884), (.6, .45, .05), M('sinkm', (.62, .63, .65), .3, 0.), .01)
    # Glas Wasser neben der Spüle
    cyl('wglass', (-.25, 2.45, .972), .036, .134, glass_mat())
    cyl('tap', (-.6, 2.88, 1.05), .015, .3, steel_mat(.15))
    # Hängeschränke + Dunstabzug
    for x in (-1.0 + 2.9 * k for k in range(2)):
        pass
    cube('ucab1', (2.75, 2.8, 2.2), (1.6, .38, .75), cab, .008)
    cube('hood', (1.1, 2.75, 1.78), (.9, .5, .14), steel_mat(.3), .01)
    cube('hood_c', (1.1, 2.88, 2.4), (.32, .26, 1.1), steel_mat(.3), .01)
    # Kühlschrank rechts
    cube('fridge', (4.15, 2.6, 1.0), (.75, .72, 2.0), steel_mat(.35), .02)
    cube('fh', (3.82, 2.22, 1.25), (.03, .03, .5), M('fh', (.05, .05, .05), .4), .01)
    # Regal mit Gläsern links vom Fenster
    cube('shelf', (-3.3, 2.88, 1.75), (1.2, .22, .03), wood_floor('shelfwood'), .004)
    jars = []
    for i, c in enumerate([(.9, .6, .1), (.55, .1, .1), (.25, .45, .2), (.85, .8, .6)]):
        j = cyl('jar%d' % i, (-3.75 + i * .3, 2.88, 1.85), .06, .17, glass_mat())
        cyl('jarc%d' % i, (-3.75 + i * .3, 2.88, 1.83), .055, .12, M('cont%d' % i, c, .7)).parent = j
        j['p0'] = tuple(j.location); jars.append(j)
    o['jars'] = jars
    # Pfanne mit Öl auf dem Herd
    pan_m = M('pan', (.03, .03, .032), .35, 1.)
    pan = cyl('pan', (1.1 - .17, 2.54, .935), .14, .05, pan_m)
    cyl('oil', (1.1 - .17, 2.54, .9635), .128, .002, M('oil', (.45, .28, .03), .04))
    h = cyl('handle', (1.1 - .17 - .27, 2.54, .95), .012, .26, pan_m); h.rotation_euler = (0, math.pi / 2, 0)
    o['oil'] = bpy.data.materials['oil']
    # Schneidebrett mit Pommes (rohe Kartoffelstäbchen)
    cube('board', (.2, 2.55, .915), (.38, .26, .02), wood_floor('boardwood'), .004)
    for i in range(16):
        f = cube('fry%d' % i, (.08 + (i % 8) * .03, 2.55 + R.uniform(-.06, .06), .93 + (i // 8) * .012), (.012, .1, .012),
                 M('fry', (.85, .72, .42), .6), .002)
        f.rotation_euler = (0, 0, R.uniform(-.2, .2))
    # Deckel (Metall) – wird beim Ereignis "lid" auf die Pfanne gesetzt
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=(.55, 2.5, .95), segments=48, ring_count=24)
    lid = bpy.context.object; lid.scale = (1, 1, .28); lid.data.materials.append(steel_mat(.2)); bpy.ops.object.shade_smooth()
    o['lid'] = lid; o['lid_p0'] = (.55, 2.5, .93)
    # Feuer + Rauch (Volumen, Rauschen wird pro Bild verschoben)
    fire_dom = cube('fire', (1.1 - .17, 2.54, 1.25), (.5, .5, .62), fire_mat(), 0)
    smoke_dom = cube('smoke', (1.1 - .17, 2.6, 1.95), (1.4, 1.0, 1.3), smoke_mat(), 0)
    o['fire'], o['smoke'] = fire_dom, smoke_dom
    bpy.ops.object.light_add(type='POINT', location=(1.1 - .17, 2.35, 1.15)); fl = bpy.context.object
    fl.data.color = (1, .45, .12); fl.data.shadow_soft_size = .2; fl.data.energy = 0; o['fire_light'] = fl
    # Tisch + Stühle mitten im Raum
    tw = wood_floor('tablewood')
    cube('table', (-1.4, .4, .76), (1.4, .85, .04), tw, .008)
    for dx in (-.62, .62):
        for dy in (-.35, .35):
            cube('leg', (-1.4 + dx, .4 + dy, .37), (.05, .05, .74), tw, .005)
    chm = paint_mat('chair', (.55, .2, .12), .5)
    for (x, ry) in [(-2.35, 0), (-.45, math.pi)]:
        c = cube('seat', (x, .4, .45), (.42, .42, .04), chm, .01)
        cube('back', (x + (-.19 if ry == 0 else .19), .4, .7), (.04, .42, .5), chm, .01)
    # Hängelampe über dem Tisch
    bpy.ops.object.empty_add(location=(-1.4, .4, 3.0)); piv = bpy.context.object; o['lamp'] = piv
    w = cyl('wire', (-1.4, .4, 2.55), .004, .9, M('wire', (.02, .02, .02), .5)); w.parent = piv; w.matrix_parent_inverse = piv.matrix_world.inverted()
    bpy.ops.mesh.primitive_cone_add(radius1=.22, radius2=.05, depth=.2, location=(-1.4, .4, 2.0), end_fill_type='NOTHING')
    sh = bpy.context.object; sh.data.materials.append(paint_mat('shade', (.9, .75, .3), .4)); sh.parent = piv; sh.matrix_parent_inverse = piv.matrix_world.inverted()
    bpy.ops.object.light_add(type='POINT', location=(-1.4, .4, 1.93)); lb = bpy.context.object; lb.data.energy = 25; lb.data.color = (1, .85, .6)
    lb.data.shadow_soft_size = .05; lb.parent = piv; lb.matrix_parent_inverse = piv.matrix_world.inverted()
    # Wasserkocher, Pflanze
    cyl('kettle', (2.3, 2.7, .99), .08, .2, steel_mat(.15))
    cyl('pot', (-1.25, 2.85, 1.42), .07, .14, paint_mat('pot', (.75, .38, .25), .7))
    for i in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.06, location=(-1.25 + R.uniform(-.06, .06), 2.85 + R.uniform(-.05, .05), 1.55 + R.uniform(0, .12)))
        lf = bpy.context.object; lf.scale = (.4, .25, 1.2); lf.rotation_euler = (R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(0, 3))
        lf.data.materials.append(M('plant', (.08, .25, .07), .6))
    # ---------------------------------------------------------------- Licht
    w = bpy.data.worlds.new('w'); S.world = w
    nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(160)
    except Exception:
        pass
    nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = .25
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(62), 0, math.radians(195))); sun = bpy.context.object
    sun.data.energy = 3.2; sun.data.angle = math.radians(2); sun.data.color = (1, .93, .82)
    # Fensterlicht (Portal-artig weich) + Raumaufhellung
    bpy.ops.object.light_add(type='AREA', location=(-1.6, 2.9, 1.9), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
    wl.data.shape = 'RECTANGLE'; wl.data.size, wl.data.size_y = 1.3, 1.05; wl.data.energy = 30; wl.data.color = (.85, .92, 1.0)
    bpy.ops.object.light_add(type='AREA', location=(.5, -.5, 2.95)); cl = bpy.context.object; cl.data.size = 2.5; cl.data.energy = 30; cl.data.color = (1, .92, .82)
    return o


# Kamerapositionen: Augenhöhe ca. 1.65 m (Ich-Perspektive)
SHOTS = {
    'wide': ((1.6, -2.2, 1.68), (1.3, -1.8, 1.65), (0.2, 2.6, 1.15), 22),
    'stove': ((1.25, 1.45, 1.62), (1.18, 1.62, 1.58), (0.95, 2.6, .98), 24),
    'hood': ((1.05, 1.55, 1.25), (1.02, 1.65, 1.3), (0.95, 2.6, 1.65), 22),
    'guy': ((0.15, 1.4, 1.65), (0.25, 1.5, 1.62), (1.0, 2.6, 1.0), 26),
    'table': ((-.6, -1.1, .55), (-.75, -.9, .5), (-1.4, .4, .55), 20),
    'door': ((-2.0, -1.6, 1.6), (-2.2, -1.4, 1.6), (-4.4, .4, 1.2), 22),
    'shelf': ((-2.6, 1.3, 1.7), (-2.75, 1.45, 1.68), (-3.3, 2.88, 1.75), 24),
    'run': ((-1.0, 1.4, 1.65), (-2.6, 1.0, 1.4), (-4.4, .4, 1.1), 22),
    'sink': ((-.3, 1.55, 1.5), (-.35, 1.75, 1.42), (-.3, 2.6, .92), 28),
}


def update(S, o, cam, T, t, fps):
    b = T.beat(t)
    s = SHOTS.get(b.get('shot', 'wide'), SHOTS['wide'])
    k = smooth((t - b['start']) / max(.5, b['end'] - b['start'] + .3))
    p = lerp3(s[0], s[1], k)
    quake = T.k('quake', t, .2)
    under = T.k('under', t, .5)
    run = T.k('run', t, .1)
    # Ich-Perspektive: leichtes Handkamera-Wackeln, starkes Wackeln beim Beben
    hx = math.sin(t * 1.7) * .006 + math.sin(t * 2.9) * .004
    hz = math.sin(t * 2.3) * .005
    qx = (math.sin(t * 37) + math.sin(t * 53)) * .025 * quake
    qz = (math.sin(t * 41) + math.cos(t * 29)) * .018 * quake
    if under > 0 and b.get('shot') in ('table',):
        p = lerp3(p, (-1.25, .1, .45), under)
    if run > 0:
        rs = T.since('run', t); p = lerp3(p, (-3.6, .3, 1.45 + math.sin(rs * 14) * .04), min(1, rs / 1.4))
        fall = ease((rs - 1.4) / .35); p = (p[0], p[1], lerp(p[2], .35, fall))
    cam.location = (p[0] + hx + qx, p[1], p[2] + hz + qz)
    look_at(cam, Vector(s[2]) + Vector((qx * .5, 0, qz * .5)))
    cam.data.lens = s[3]
    # Schwindel/Übelkeit: Schwanken + Unschärfe, Sekundenschwarz (wie im Schlafzimmer)
    drunk = T.k('drunk', t, .6); naus = T.k('nausea', t, .6)
    sway = drunk * .05 + naus * .09
    if sway > 0:
        cam.location = (cam.location[0] + math.sin(t * .9) * sway, cam.location[1], cam.location[2] + math.sin(t * .7 + 1) * sway * .6)
        cam.rotation_euler[1] += math.sin(t * .75) * (drunk * .06 + naus * .14)
    cam.data.dof.use_dof = drunk + naus > .05
    cam.data.dof.focus_distance = 2.5; cam.data.dof.aperture_fstop = max(.5, 6 - 5 * min(1, drunk + naus))
    bl = T.k('blink', t, .2); close = 0
    if bl > 0:
        close = bl * max(0, math.sin(min(1, (T.since('blink', t) % 2.2) / 1.6) * math.pi)) ** .7
    S.view_settings.exposure = -0.9 - 7 * close
    if run > 0:
        cam.rotation_euler[1] += ease((T.since('run', t) - 1.4) / .35) * .9
    # Beben: Lampe schwingt, Gläser fallen
    o['lamp'].rotation_euler = (math.cos(t * 4.3) * .25 * quake, math.sin(t * 5) * .3 * quake, 0)
    qs = T.since('quake', t)
    for i, j in enumerate(o['jars']):
        x0, y0, z0 = j['p0']; ft = qs - .5 - i * .25
        if qs >= 0 and ft > 0:
            j.location = (x0, y0 - min(ft, .45) * .9, max(.06, z0 - 4.9 * ft * ft)); j.rotation_euler = (min(ft * 5, math.pi / 2), 0, 0)
        else:
            j.location = (x0 + math.sin(t * 30 + i) * .004 * quake, y0, z0); j.rotation_euler = (0, 0, 0)
    # Feuer / Rauch / Deckel / Wasser
    lid = T.k('lid', t, .5)
    fk = T.k('fire', t, .35) * (1 - .97 * lid)
    ws = T.since('water', t)
    if 0 <= ws < 1.5:
        fk = max(fk, 2.4 * math.sin(min(ws, 1) * math.pi) + fk)
    sm = max(T.k('smoke', t, 1.0), fk * .4) * (1 - .6 * lid)
    fm = bpy.data.materials['fire'].node_tree.nodes
    fm['noise'].inputs['W'].default_value = t * 1.6
    fm['map'].inputs['Location'].default_value[2] = -t * .9
    fm['strength'].inputs[1].default_value = 160 * min(fk, 2.4)
    fd = o['fire']; fd.scale = (1 + .6 * max(0, fk - 1), 1 + .6 * max(0, fk - 1), max(.02, min(fk, 1)) * (1 + .8 * max(0, fk - 1)))
    fd.location[2] = .96 + .31 * fd.scale[2]
    fd.hide_render = fk < .02
    o['fire_light'].data.energy = 90 * min(fk, 2.4) * (1 + .15 * math.sin(t * 23) + .1 * math.sin(t * 37))
    smn = bpy.data.materials['smoke'].node_tree.nodes
    smn['noise'].inputs['W'].default_value = t * .4
    smn['map'].inputs['Location'].default_value[2] = -t * .35
    smn['dens'].inputs[1].default_value = 14 * sm
    o['smoke'].hide_render = sm < .02
    lp = o['lid_p0']
    o['lid'].location = (lerp(lp[0], .93, lid), lerp(lp[1], 2.54, lid), lerp(lp[2], .975, lid) + math.sin(math.pi * lid) * .15)
    oil = o['oil'].node_tree.nodes['Principled BSDF']
    oil.inputs['Emission Strength'].default_value = T.k('sizzle', t, 1) * .15
