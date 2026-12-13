"""Rendert Nick, wie er in die Kamera spricht (Brustbild in einer Welt).

python3 blender/host_clip.py <welt> <mouth.json> <fps> <ausgabe-ordner> [samples] [breite] [höhe]
Vorhandene Bilder werden übersprungen (Fortsetzen möglich).
"""
import importlib, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from common import look_at  # noqa: E402
from host import build_host  # noqa: E402

# Standplatz je Welt: (Figur-Position, Blickrichtung z-Rotation, Kamera, Blickziel, Brennweite)
SPOTS = {
    'kitchen': ((0.55, 1.95, 0), 0.0, (0.5, 0.95, 1.6), (0.55, 1.95, 1.5), 35),
    'bedroom': ((0.0, 0.8, 0), 0.0, (-0.05, -0.2, 1.6), (0.0, 0.8, 1.5), 35),
}


def keys_of(objs):
    out = []
    for ob in objs:
        if ob.type == 'MESH' and ob.data.shape_keys:
            out.append(ob.data.shape_keys.key_blocks)
    return out


def setk(kbs, name, v):
    for kb in kbs:
        if name in kb:
            kb[name].value = v


def main():
    a = sys.argv[1:]
    world, mpath, fps, out = a[0], a[1], float(a[2]), a[3]
    samples = int(a[4]) if len(a) > 4 else 16
    w = int(a[5]) if len(a) > 5 else 540
    h = int(a[6]) if len(a) > 6 else 960
    mouth = json.load(open(mpath))
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'
    S.cycles.samples = samples; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .04
    S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
    S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2
    S.cycles.transparent_max_bounces = 8
    S.render.use_persistent_data = True
    S.render.resolution_x, S.render.resolution_y = w, h
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = -0.9
    S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 92
    mod = importlib.import_module(world)
    mod.build(S)
    for nm in ('fire', 'smoke'):  # Effekte aus anderen Folgen ausblenden
        for ob in bpy.data.objects:
            if ob.name.startswith(nm):
                ob.hide_render = True
    loc, rz, cpos, ctgt, lens = SPOTS.get(world, SPOTS['kitchen'])
    body = build_host(loc=loc, rot_z=rz)
    parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys and 'aa_02' in o.data.shape_keys.key_blocks]
    kbs = keys_of(parts)
    # weiches Gesichtslicht (wie ein Fenster schräg vorne)
    bpy.ops.object.light_add(type='AREA', location=(loc[0] - 0.9, loc[1] - 1.1, 2.1))
    key = bpy.context.object; key.data.energy = 90; key.data.size = 1.0; key.data.color = (1.0, 0.92, 0.82)
    look_at(key, Vector((loc[0], loc[1], 1.55)))
    # Gegenlicht von hinten oben: trennt Haare/Schultern vom Hintergrund, zeigt Strähnen
    bpy.ops.object.light_add(type='AREA', location=(loc[0] + 0.7, loc[1] + 0.8, 2.2))
    rim = bpy.context.object; rim.data.energy = 60; rim.data.size = 0.6; rim.data.color = (0.9, 0.95, 1.0)
    look_at(rim, Vector((loc[0], loc[1], 1.6)))
    bpy.ops.object.camera_add(); cam = bpy.context.object; S.camera = cam
    cam.data.sensor_width = 36; cam.data.lens = lens
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
    cam.data.dof.focus_distance = (Vector(cpos) - Vector(ctgt)).length
    setk(kbs, 'mouthSmileLeft', 0.22); setk(kbs, 'mouthSmileRight', 0.22)
    vis_names = sorted({k for f in mouth if f for k in f})
    n = len(mouth); t0 = time.time(); done = 0
    todo = sum(1 for f in mouth if f is not None)
    for i in range(n):
        fp = os.path.join(out, '%05d.jpg' % i)
        if mouth[i] is None or os.path.exists(fp):
            continue  # None = an dieser Stelle kein Nick (Welt-Bild bleibt)
        t = i / fps
        for v in vis_names:
            setk(kbs, v, mouth[i].get(v, 0.0))
        # Kiefer mitöffnen: Vokale weit, Konsonanten wenig, m/b/p/f geschlossen
        jaw = sum(v for k, v in mouth[i].items() if k not in ('p_b_m_21', 'f_v_18'))
        setk(kbs, 'jawOpen', min(0.55, 0.45 * jaw))
        # Blinzeln alle ~3,3 s (0,2 s lang)
        ph = (t + 0.7) % 3.3
        bl = math.sin(min(1, ph / 0.2) * math.pi) if ph < 0.2 else 0
        setk(kbs, 'eyeBlinkLeft', bl); setk(kbs, 'eyeBlinkRight', bl)
        # Brauen gehen beim Betonen leicht hoch
        en = sum(mouth[i].values())
        setk(kbs, 'browInnerUp', min(0.35, 0.15 + 0.15 * en))
        # leichtes Wiegen von Körper und Kamera (lebendig, nicht starr)
        body.rotation_euler[2] = rz + math.sin(t * 0.9) * 0.035
        body.rotation_euler[0] = math.sin(t * 1.3 + 1) * 0.012
        cam.location = (cpos[0] + math.sin(t * 1.7) * .004, cpos[1], cpos[2] + math.sin(t * 2.3) * .003)
        look_at(cam, Vector(ctgt))
        S.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        done += 1
        if done % 10 == 1:
            print('NICK %d/%d  %.1fs/Bild' % (done, todo, (time.time() - t0) / done), file=sys.stderr, flush=True)


if __name__ == '__main__':
    main()
