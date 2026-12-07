"""Rendert eine fotorealistische Blender-Welt Bild für Bild.

python3 blender/render_world.py <welt> <timeline.json> <fps> <sekunden> <ausgabe-ordner> [samples] [breite] [höhe]
Beispiel: python3 blender/render_world.py kitchen /tmp/tl.json 15 68 /tmp/frames
Bereits vorhandene Bilder werden übersprungen (Abbruch und Fortsetzen möglich).
"""
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from common import Timeline  # noqa: E402


def main():
    a = sys.argv[1:]
    world, tlp, fps, secs, out = a[0], a[1], float(a[2]), float(a[3]), a[4]
    samples = int(a[5]) if len(a) > 5 else 12
    w = int(a[6]) if len(a) > 6 else 540
    h = int(a[7]) if len(a) > 7 else 960
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'
    S.cycles.samples = samples; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .04
    S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
    S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2
    S.cycles.transmission_bounces = 4; S.cycles.volume_bounces = 0; S.cycles.transparent_max_bounces = 4
    S.cycles.volume_step_rate = 4.0; S.cycles.volume_max_steps = 128
    S.render.use_persistent_data = True
    S.render.resolution_x, S.render.resolution_y = w, h
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = -0.9
    S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 92
    mod = importlib.import_module(world)
    o = mod.build(S)
    bpy.ops.object.camera_add(); cam = bpy.context.object; S.camera = cam
    cam.data.sensor_width = 36
    T = Timeline(json.load(open(tlp)))
    n = int(round(fps * secs)); t0 = time.time(); done = 0
    for i in range(n):
        fp = os.path.join(out, '%05d.jpg' % i)
        if os.path.exists(fp):
            continue
        t = i / fps + float(os.environ.get('T_OFFSET', '0'))
        mod.update(S, o, cam, T, t, fps)
        S.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        done += 1
        if done % 25 == 1 or os.environ.get('VERBOSE'):
            el = time.time() - t0
            print('BLENDER %d/%d  %.1fs/Bild' % (i + 1, n, el / done), file=sys.stderr, flush=True)


if __name__ == '__main__':
    main()
