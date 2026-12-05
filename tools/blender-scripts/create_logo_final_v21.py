#!/usr/bin/env python3
import bpy
import os
import math

# Clean state
for obj in list(bpy.data.objects):
    obj.user_clear()
    bpy.data.objects.remove(obj)
for mat in list(bpy.data.materials):
    mat.user_clear()
    bpy.data.materials.remove(mat)
for img in list(bpy.data.images):
    img.user_clear()
    bpy.data.images.remove(img)

# Scene setup
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 900  # 30 seconds at 30fps - full rotation for seamless loop
scene.render.fps = 30
scene.render.resolution_x = 800
scene.render.resolution_y = 450
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.engine = 'CYCLES'

# ============================================================
# WORLD: Deep space background
# ============================================================
world = scene.world
world.use_nodes = True
wn = world.node_tree.nodes

for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Color'].default_value = (0.0, 0.0, 0.01, 1.0)
        n.inputs['Strength'].default_value = 0.005

# ============================================================
# CAMERA: L1 Observatory view
# ============================================================
CAM_DIST = 80
bpy.ops.object.camera_add(location=(0, 0, -CAM_DIST))
cam = bpy.context.active_object
cam.name = "L1_Camera"
scene.camera = cam
cam.rotation_euler = (math.pi, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 200.0

# ============================================================
# SPHERE (Planet Nyx I) with texture
# ============================================================
R = 12
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_I"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD TEXTURE
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/tools/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'
nx.pack()

mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links
ns.clear()

tc = ns.new(type='ShaderNodeTexCoord')
tc.location = (-1000, 0)

mp = ns.new(type='ShaderNodeMapping')
mp.location = (-800, 0)

tx = ns.new(type='ShaderNodeTexImage')
tx.location = (-600, 0)
tx.image = nx

# CONTRAST BOOST: Aggressive ColorRamp for texture pop
cr = ns.new(type='ShaderNodeValToRGB')
cr.location = (-300, 0)
cr.name = "TextureContrast"
cr.color_ramp.elements[0].position = 0.0
cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
cr.color_ramp.elements.new(0.25)
cr.color_ramp.elements[1].color = (0.05, 0.05, 0.05, 1.0)
cr.color_ramp.elements.new(0.75)
cr.color_ramp.elements[2].color = (0.95, 0.95, 0.95, 1.0)
cr.color_ramp.elements.new(1.0)
cr.color_ramp.elements[3].color = (1.0, 1.0, 1.0, 1.0)

# GAMMA: Brighten midtones without washing out highlights
gamma = ns.new(type='ShaderNodeGamma')
gamma.location = (-100, 0)
gamma.name = "TextureGamma"
gamma.inputs['Gamma'].default_value = 0.85  # < 1.0 = brighter midtones

bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (100, 0)
bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
bsdf.inputs['Roughness'].default_value = 0.2  # Sharper texture detail
bsdf.inputs['Metallic'].default_value = 0.0

output = ns.new(type='ShaderNodeOutputMaterial')
output.location = (400, 0)

# Connect: TexCoord -> Mapping -> TextureImage -> ColorRamp -> Gamma -> BSDF -> Output
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], tx.inputs['Vector'])
links.new(tx.outputs['Color'], cr.inputs['Fac'])
links.new(cr.outputs['Color'], gamma.inputs['Color'])
links.new(gamma.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()

# ============================================================
# LIGHTING: Front-right side lighting for terminator control
# ============================================================
SUN_ENERGY = 15
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = SUN_ENERGY
sun.color = (1.0, 0.95, 0.85)
sun_obj = bpy.data.objects.new("Sun", sun)
sun_obj.location = (70, 0, 0)
sun_rot_y = math.pi/2 + 0.35
sun_obj.rotation_euler = (0, sun_rot_y, 0)
scene.collection.objects.link(sun_obj)

# Fill light: subtle dusk/dawn on viewer's left
FILL_ENERGY = 6
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = FILL_ENERGY
fill.color = (0.18, 0.22, 0.3)
fill.size = 200
fill_obj = bpy.data.objects.new("Fill", fill)
fill_obj.location = (-70, 0, 0)
fill_obj.rotation_euler = (0, -(math.pi/2 + 0.35), 0)
scene.collection.objects.link(fill_obj)

# Minimal ambient world light
for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Strength'].default_value = 0.005

print(f"Sun energy: {SUN_ENERGY}, Fill energy: {FILL_ENERGY}")
print(f"Sun at (70, 0, 0), rotation (0, pi/2+0.35, 0) -> front-right lighting")
print(f"Fill at (-70, 0, 0), rotation (0, -(pi/2+0.35), 0) -> subtle dusk/dawn")
print(f"Texture contrast: ColorRamp stops at 0.00/0.25/0.75/1.00, Gamma=0.85")
print(f"Rotation: 1 full turn per 30 seconds (walking pace, seamless loop)")

# ============================================================
# ANIMATION: Sphere Y-axis rotation - walking pace, seamless loop
# ============================================================
# 1 full rotation (2π radians) over 900 frames (30 seconds)
# Frame 901 would equal Frame 1 = seamless loop
sphere_rot_speed = (2 * math.pi) / (scene.frame_end - scene.frame_start)

for frame in range(scene.frame_start, scene.frame_end + 1):
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# Keyframes at start and end for smooth easing
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

blend_path = "/tmp/logo_final_v21.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)

print("\nRendering all 900 frames...")
for i in range(1, 901):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v21_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 90 == 0:
        print(f"  {i}/900 frames rendered")

print("\nDone!")