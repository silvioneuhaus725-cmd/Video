"""Moderator „Nick“ (warum eigentlich NICHt) – CC0-Mensch aus MPFB/MakeHuman.

build_host() baut die Figur in die aktuelle Szene und gibt (basemesh, rig) zurück.
Lippen: Microsoft-Viseme-Shapekeys (CC0-Paket visemes01), gesteuert über set_mouth().
"""
import os
import bpy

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
                    ("Hair", "hair/short02/short02.mhclo"),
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
        if ob.name.endswith(".short02"):
            _tint(ob, (0.16, 0.10, 0.06))
    _relax_pose(rig)
    root = rig if rig else body
    root.location = loc
    root.rotation_euler[2] = rot_z
    return root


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
