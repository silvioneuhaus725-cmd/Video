"""Moderator „Nick“ (warum eigentlich NICHt) – CC0-Mensch aus MPFB/MakeHuman.

build_host() baut die Figur in die aktuelle Szene und gibt (basemesh, rig) zurück.
Lippen: Microsoft-Viseme-Shapekeys (CC0-Paket visemes01), gesteuert über set_mouth().
"""
import os
import bpy

HAIR = os.environ.get("NICK_HAIR", "short02")
D = bpy.utils.extension_path_user("bl_ext.user_default.mpfb") + "/data"


def _mpfb():
    import importlib
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    return importlib.import_module("bl_ext.user_default.mpfb.services")


def build_host(loc=(0, 0, 0), rot_z=0.0):
    svc = _mpfb()
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    macro = TargetService.get_default_macro_info_dict()
    macro.update({"gender": 1.0, "age": 0.43, "muscle": 0.55, "weight": 0.45, "height": 0.55,
                  "race": {"caucasian": 0.9, "asian": 0.05, "african": 0.05}})
    body = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True)
    rig = HumanService.add_builtin_rig(body, "default", import_weights=True)
    HumanService.set_character_skin(f"{D}/skins/young_caucasian_male2/young_caucasian_male2.mhmat", body,
                                    skin_type="ENHANCED_SSS")
    for kind, f in [("Eyes", "eyes/high-poly/high-poly.mhclo"),
                    ("Eyebrows", "eyebrows/eyebrow001/eyebrow001.mhclo"),
                    ("Eyelashes", "eyelashes/eyelashes01/eyelashes01.mhclo"),
                    ("Teeth", "teeth/teeth_base/teeth_base.mhclo"),
                    ("Tongue", "tongue/tongue01/tongue01.mhclo"),
                    ("Hair", f"hair/{HAIR}/{HAIR}.mhclo"),
                    ("Clothes", "clothes/male_casualsuit05/male_casualsuit05.mhclo")]:
        p = f"{D}/{f}"
        if not os.path.exists(p):
            import glob
            cand = glob.glob(f"{D}/{f.split('/')[0]}/*/*.mhclo")
            p = cand[0] if cand else None
        if p:
            HumanService.add_mhclo_asset(p, body, asset_type=kind, subdiv_levels=1, set_up_rigging=True,
                                         material_type="PROCEDURAL_EYES" if kind == "Eyes" else "MAKESKIN")
    FaceService.load_targets(body, load_microsoft_visemes=True, load_arkit_faceunits=True)
    FaceService.interpolate_targets(body)
    for ob in bpy.data.objects:
        if ob.name.endswith(".short02"):  # nur die hellere Frisur abdunkeln
            _tint(ob, (0.16, 0.10, 0.06))
    _detail(body)
    _relax_pose(rig)
    root = rig if rig else body
    root.location = loc
    root.rotation_euler[2] = rot_z
    return root


def _detail(body):
    """Mehr Realismus: glatte Haut (Subdivision), sichtbare Poren, Bartschatten, Haar-Relief."""
    import numpy as np
    m = body.modifiers.new("Glatt", "SUBSURF")
    m.levels = 0; m.render_levels = 1; m.quality = 2
    grp_node = bpy.data.materials["Human.body"].node_tree.nodes.get("Human.body")
    if grp_node:
        for k, v in (("Pore strength", 0.45), ("Roughness", 0.5), ("colorMixInStrength", 0.07)):
            if k in grp_node.inputs:
                grp_node.inputs[k].default_value = v
    _stubble(body, np)
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ".short" in ob.name:
            _hair_normal(ob)


def _stubble(body, np):
    """Bartschatten: Gewicht pro Vertex rund um Kinn/Oberlippe, im Hautshader als feine dunkle Punkte."""
    me = body.data
    n = len(me.vertices)
    co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    if me.shape_keys:
        kb = me.shape_keys.key_blocks
        base = co.copy()
        for k in kb[1:]:
            if k.value and not k.mute:
                c = np.zeros(n * 3); k.data.foreach_get("co", c)
                co += k.value * (c.reshape(n, 3) - base)
    lips = [i for i, s in enumerate(body.material_slots) if s.material and s.material.name.endswith("lips")]
    if not lips:
        return
    li = lips[0]
    lipv = set()
    for p in me.polygons:
        if p.material_index == li:
            lipv.update(p.vertices)
    lc = co[list(lipv)].mean(0)
    x, y, z = co[:, 0] - lc[0], co[:, 1] - lc[1], co[:, 2] - lc[2]
    # Bereich: Oberlippe bis unters Kinn, Wangen seitlich bis zum Kieferwinkel, nur vorne/seitlich
    ax = np.abs(x)
    ztop = 0.028 - 0.3 * np.clip(ax - 0.03, 0, None)            # Oberkante: Oberlippe, seitlich etwas tiefer
    up = np.clip((ztop - z) / 0.012, 0, 1)
    down = np.clip((z + 0.12) / 0.03, 0, 1)                    # am Hals auslaufen
    side = np.clip((0.09 - ax) / 0.02, 0, 1)
    back = np.clip((0.09 - y) / 0.03, 0, 1)                    # hinter dem Kiefer aus
    w = up * down * side * back
    w[list(lipv)] = 0
    a = me.attributes.new("stubble", "FLOAT", "POINT")
    a.data.foreach_set("value", w.astype(np.float32))
    g = bpy.data.materials["Human.body"].node_tree.nodes["Human.body"].node_tree
    bc = g.nodes["Bright/Contrast"]
    bsdf = next(n for n in g.nodes if n.type == "BSDF_PRINCIPLED")
    att = g.nodes.new("ShaderNodeAttribute"); att.attribute_name = "stubble"
    tc = g.nodes["Texture Coordinate"]
    nz = g.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 700; nz.inputs["Detail"].default_value = 1
    g.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    ramp = g.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.62
    g.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    mul = g.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    g.links.new(att.outputs["Fac"], mul.inputs[0])
    dots = g.nodes.new("ShaderNodeMath"); dots.operation = "MULTIPLY_ADD"
    g.links.new(ramp.outputs["Color"], dots.inputs[0]); dots.inputs[1].default_value = 0.5; dots.inputs[2].default_value = 0.5
    g.links.new(dots.outputs[0], mul.inputs[1])
    mix = g.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[7].default_value = (0.3, 0.27, 0.27, 1)
    g.links.new(mul.outputs[0], mix.inputs[0])
    g.links.new(bc.outputs[0], mix.inputs[6])
    g.links.new(mix.outputs[2], bsdf.inputs["Base Color"])


def _hair_normal(ob):
    """Strähnen-Relief: vorhandene Normal-Map der Frisur anschließen."""
    import glob
    name = ob.name.split(".")[-1]
    f = glob.glob(f"{D}/hair/{name}/*normal*.png")
    if not f:
        return
    for slot in ob.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf or bsdf.inputs["Normal"].is_linked:
            continue
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f[0], check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.6
        nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = 0.62


def _tint(ob, rgb):
    """Haarfarbe abdunkeln: Textur-Farbe mit Ton multiplizieren."""
    for slot in ob.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf or not bsdf.inputs["Base Color"].is_linked:
            continue
        link = bsdf.inputs["Base Color"].links[0]
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[7].default_value = (*rgb, 1)
        nt.links.new(link.from_socket, mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])


def _relax_pose(rig, arm_down=0.85):
    """Arme aus der A-Pose locker nach unten, Ellbogen leicht gebeugt."""
    if not rig:
        return
    import math
    pb = rig.pose.bones
    for side, sgn in (("L", -1), ("R", 1)):
        for name, ang in ((f"upperarm01.{side}", arm_down), (f"lowerarm01.{side}", 0.0)):
            if name in pb:
                b = pb[name]
                b.rotation_mode = "XYZ"
                b.rotation_euler = (0, 0, 0)
        if f"upperarm01.{side}" in pb:
            pb[f"upperarm01.{side}"].rotation_euler[2] = sgn * arm_down
        if f"lowerarm01.{side}" in pb:
            pb[f"lowerarm01.{side}"].rotation_euler[0] = 0.25
    bpy.context.view_layer.update()
