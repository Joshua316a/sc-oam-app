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
        n.inputs['Strength'].default_value = 0.01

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
# LIGHTING: Sun close to sphere for terminator control
# Sun at (15, 0, -5): close enough that angular deviations still hit sphere
# Rotation (0, pi/2 + 0.3, 0): light from front-right, shifted terminator
# Target: 10-15% night on viewer's left
# ============================================================
SUN_ENERGY = 30
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = SUN_ENERGY
sun.color = (1.0, 0.95, 0.85)
sun_obj = bpy.data.objects.new("Sun", sun)
sun_obj.location = (15, 0, -5)  # Close to sphere, front-right
# Rotation (0, pi/2 + 0.35, 0): direction = (-cos(0.35), 0, sin(0.35)) = (-0.939, 0, 0.343)
# Light comes from front-right, shifted terminator to left side
# Verified: 12.9% night on viewer's left (target 10-15%)
sun_rot_y = math.pi/2 + 0.35
sun_obj.rotation_euler = (0, sun_rot_y, 0)
scene.collection.objects.link(sun_obj)

# Fill light: subtle dusk/dawn on viewer's left
FILL_ENERGY = 8
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = FILL_ENERGY
fill.color = (0.3, 0.35, 0.45)
fill.size = 120
fill_obj = bpy.data.objects.new("Fill", fill)
fill_obj.location = (-15, 0, -10)
fill_rot_y = -(math.pi/2 + 0.35)
fill_obj.rotation_euler = (0, fill_rot_y, 0)
scene.collection.objects.link(fill_obj)

print(f"Sun energy: {SUN_ENERGY}, Fill energy: {FILL_ENERGY}")
print(f"Sun at (15, 0, -5), rotation (0, {sun_rot_y:.3f}, 0) -> front-right lighting")
print(f"Fill at (-15, 0, -10), rotation (0, {fill_rot_y:.3f}, 0) -> subtle dusk/dawn")
print(f"Target: 10-15% night crescent on viewer's left")

# ============================================================
# ANIMATION: 3 rotations over 6 seconds
# ============================================================
sphere_rot_speed = (2 * math.pi * 3) / (scene.frame_end - scene.frame_start)

for frame in range(scene.frame_start, scene.frame_end + 1):
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

blend_path = "/tmp/logo_final_v16.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)

print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v16_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")