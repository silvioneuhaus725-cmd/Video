import bpy, math, time, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'
S.cycles.samples = int(sys.argv[-2]) if len(sys.argv) > 2 else 32
S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.render.resolution_x, S.render.resolution_y = 540, 960
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
S.cycles.max_bounces = 6

def M(name, color, rough=.5, metal=0., **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m

def wood():
    m = bpy.data.materials.new('wood'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 6, 1)
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 4
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 40
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.32, .17, .08, 1); cr.color_ramp.elements[1].color = (.62, .40, .22, 1)
    br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 2.5; br.inputs['Mortar Size'].default_value = .004; br.offset = .5; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = .18
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (.8, .8, .8, 1); br.inputs['Mortar'].default_value = (.15, .15, .15, 1)
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], wv.inputs['Vector']); L.new(wv.outputs['Fac'], cr.inputs['Fac'])
    L.new(cr.outputs['Color'], mix.inputs[6]); L.new(tc.outputs['Object'], br.inputs['Vector']); L.new(br.outputs['Color'], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .35
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .15; L.new(ns.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def tiles():
    m = bpy.data.materials.new('tiles'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.inputs['Scale'].default_value = 6; br.inputs['Mortar Size'].default_value = .01
    br.inputs['Brick Width'].default_value = .5; br.inputs['Row Height'].default_value = .25
    br.inputs['Color1'].default_value = (.93, .95, .95, 1); br.inputs['Color2'].default_value = (.9, .93, .93, 1); br.inputs['Mortar'].default_value = (.55, .55, .52, 1)
    tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], br.inputs['Vector']); L.new(br.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .4; L.new(br.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .12; return m

def cube(name, loc, size, mat, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name; o.scale = (size[0]/2, size[1]/2, size[2]/2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel: mod = o.modifiers.new('b', 'BEVEL'); mod.width = bevel; mod.segments = 3
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

# Raum (Z oben). Rückwand bei y=3
wall = M('wall', (.86, .82, .76), .85); cube('floor', (0, 0, -.05), (12, 12, .1), wood(), 0)
cube('back', (0, 3.05, 1.5), (12, .1, 4), wall, 0); cube('left', (-3.5, 0, 1.5), (.1, 12, 4), wall, 0)
# Fenster (Loch durch zwei Wandstücke vortäuschen: Fensterrahmen + Glas, Licht von außen)
cube('winframe', (-1.6, 2.98, 1.9), (1.4, .08, 1.1), M('frame', (.95, .95, .95), .4), .01)
glass = M('glass', (1, 1, 1), 0); glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1
cube('glass', (-1.6, 2.94, 1.9), (1.25, .02, .95), glass, 0)
# Küchenzeile
cab = M('cab', (.30, .45, .42), .35); top = M('top', (.92, .9, .86), .25)
cube('cab', (.6, 2.65, .43), (4.6, .65, .86), cab, .01); cube('top', (.6, 2.62, .88), (4.7, .72, .04), top, .005)
tl = cube('tiles', (.6, 2.99, 1.25), (4.7, .02, .7), tiles(), 0)
for i in range(4): cube(f'h{i}', (-1.2 + i * 1.2, 2.31, .7), (.3, .02, .02), M('steel', (.8, .8, .8), .25, 1), .005)
cube('hob', (1.0, 2.62, .905), (.7, .5, .01), M('hob', (.02, .02, .02), .08), .003)
# Pfanne
steel_dark = M('pan', (.05, .05, .055), .3, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=.16, depth=.05, location=(1.0, 2.6, .94)); pan = bpy.context.object; pan.data.materials.append(steel_dark)
bpy.ops.mesh.primitive_cylinder_add(radius=.15, depth=.005, location=(1.0, 2.6, .962)); oil = bpy.context.object; oil.data.materials.append(M('oil', (.55, .35, .05), .05))
bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=.28, location=(1.27, 2.6, .95), rotation=(0, math.pi/2, 0)); bpy.context.object.data.materials.append(steel_dark)
# Feuer: Volumen mit Rauschen, Emission
bpy.ops.mesh.primitive_cone_add(radius1=.17, radius2=.02, depth=.55, location=(1.0, 2.6, 1.24)); fire = bpy.context.object
fm = bpy.data.materials.new('fire'); fm.use_nodes = True; N = fm.node_tree.nodes; L = fm.node_tree.links; N.remove(N['Principled BSDF'])
pv = N.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = 0
ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 6; ns.inputs['Detail'].default_value = 6
grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], ns.inputs['Vector'])
mt = N.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; L.new(ns.outputs['Fac'], mt.inputs[0]); mt.inputs[1].default_value = 1
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .45; cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1)
L.new(ns.outputs['Fac'], cr.inputs['Fac']); em = N.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = 40
L.new(cr.outputs['Color'], em.inputs[0]); L.new(em.outputs[0], pv.inputs['Emission Strength']); pv.inputs['Emission Color'].default_value = (1, .35, .05, 1)
pv.inputs['Blackbody Intensity'].default_value = 0
L.new(pv.outputs[0], N['Material Output'].inputs['Volume']); fire.data.materials.append(fm)
bpy.ops.object.light_add(type='POINT', location=(1.0, 2.45, 1.2)); fl = bpy.context.object; fl.data.energy = 120; fl.data.color = (1, .5, .15); fl.data.shadow_soft_size = .15
# Himmel + Sonne durchs Fenster
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; sky = w.node_tree.nodes.new('ShaderNodeTexSky')
w.node_tree.links.new(sky.outputs['Color'], w.node_tree.nodes['Background'].inputs['Color']); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .4
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(200))); sun = bpy.context.object; sun.data.energy = 3; sun.data.angle = math.radians(3)
bpy.ops.object.light_add(type='AREA', location=(0, -2, 3.2)); a = bpy.context.object; a.data.energy = 250; a.data.size = 3; a.data.color = (1, .95, .88)
# Kamera
bpy.ops.object.camera_add(location=(1.7, .6, 1.45)); cam = bpy.context.object; S.camera = cam; cam.data.lens = 26
d = Vector((0.9, 2.6, 1.05)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
S.render.use_persistent_data = True; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .05
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2; S.cycles.transmission_bounces = 2; S.cycles.volume_bounces = 0
S.frame_start, S.frame_end = 1, 4
cam.keyframe_insert('location', frame=1); cam.location.x -= .1; cam.keyframe_insert('location', frame=4)
S.render.filepath = sys.argv[-1]; S.render.image_settings.file_format = 'JPEG'
for f in range(1, 5):
    S.frame_set(f); S.render.filepath = sys.argv[-1] + f'_{f}.jpg'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', f, round(time.time() - t0, 1), 's')
