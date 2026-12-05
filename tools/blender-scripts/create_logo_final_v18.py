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
scene.frame_end = 180  # 6 seconds at 30fps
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
# CAMERA: L1 Observatory view - positioned behind light source
# Camera at Z=-80 looking toward origin (+Z direction)
# Light source positioned closer to camera plane for tighter terminator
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
tc.location = (-800, 0)

mp = ns.new(type='ShaderNodeMapping')
mp.location = (-600, 0)

tx = ns.new(type='ShaderNodeTexImage')
tx.location = (-200, 0)
tx.image = nx

bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (200, 0)
bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
bsdf.inputs['Roughness'].default_value = 0.3
bsdf.inputs['Metallic'].default_value = 0.0

output = ns.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], tx.inputs['Vector'])
links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()

# ============================================================
# LIGHTING: Sun positioned to the side for terminator control
# ============================================================
# Sun at (70, 0, 0) - to the side of camera, creating natural side-lighting
# Rotation (0, pi/2, 0): local -Z → (-1, 0, 0) → light comes from world +X
# This illuminates viewer's right side, leaving viewer's left side in night
# Reduced energy from 40 → 5 (50%+ reduction) for dimmer overall brightness
# ============================================================
SUN_ENERGY = 8
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = SUN_ENERGY
sun.color = (1.0, 0.95, 0.85)
sun_obj = bpy.data.objects.new("Sun", sun)
sun_obj.location = (0, 0, -110)  # Behind camera
# Rotation pi/2 + 0.6: light from front-right
sun_rot_y = math.pi/2 + 0.6
sun_obj.rotation_euler = (0, sun_rot_y, 0)
scene.collection.objects.link(sun_obj)

# Fill light: subtle dusk/dawn on viewer's left
FILL_ENERGY = 2
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = FILL_ENERGY
fill.color = (0.18, 0.22, 0.3)
fill.size = 200
fill_obj = bpy.data.objects.new("Fill", fill)
fill_obj.location = (-70, 0, 0)
fill_obj.rotation_euler = (0, -(math.pi/2 + 0.6), 0)
scene.collection.objects.link(fill_obj)

# Minimal ambient world light
for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Strength'].default_value = 0.005

print(f"Sun energy: {SUN_ENERGY}, Fill energy: {FILL_ENERGY}")
print(f"Sun at (70, 0, 0), rotation (0, pi/2, 0) -> side-lighting for terminator")
print(f"Fill at (-70, 0, 0), rotation (0, -pi/2, 0) -> subtle dusk/dawn fade")
print(f"Rotation: 1 full turn per 30 seconds (walking pace)")

# ============================================================
# ANIMATION: Sphere Y-axis rotation - walking pace
# ============================================================
# 1 full rotation over 30 seconds = 900 frames at 30fps
# For 180 frames (6 seconds): sphere rotates 180/900 = 0.2 rotations = 72°
sphere_rot_speed = (2 * math.pi * 0.2) / (scene.frame_end - scene.frame_start)

for frame in range(scene.frame_start, scene.frame_end + 1):
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

blend_path = "/tmp/logo_final_v18.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)

print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v18_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")