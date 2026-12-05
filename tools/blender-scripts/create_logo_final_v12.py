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
        n.inputs['Color'].default_value = (0.0, 0.0, 0.01, 1.0)  # Deep space
        n.inputs['Strength'].default_value = 1.0

# ============================================================
# CAMERA: L1 Observatory view - looking toward origin (+Z direction)
# Camera at Z=-80, rotation (pi, 0, 0) makes camera look in +Z direction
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
R = 12  # Sphere radius
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_I"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD TEXTURE (Nyx albedo) and PACK into .blend
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/tools/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'
nx.pack()  # Pack into .blend file
print(f"Texture loaded and packed, size: {nx.size}")

# Create material with proper node setup
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links
ns.clear()

tc = ns.new(type='ShaderNodeTexCoord')
tc.name = "TexCoord"
tc.location = (-800, 0)

mp = ns.new(type='ShaderNodeMapping')
mp.name = "Mapping"
mp.location = (-600, 0)

tx = ns.new(type='ShaderNodeTexImage')
tx.name = "TextureImage"
tx.location = (-200, 0)
tx.image = nx

bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
bsdf.name = "Principled BSDF"
bsdf.location = (200, 0)
bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
bsdf.inputs['Roughness'].default_value = 0.3
bsdf.inputs['Metallic'].default_value = 0.0

output = ns.new(type='ShaderNodeOutputMaterial')
output.name = "Material Output"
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
print(f"Sphere radius: {R}, texture applied via nodes")

# ============================================================
# LIGHTING: Day/Night terminator with gradual dusk/dawn
# ============================================================
# Camera looks +Z (toward origin). Viewer's right = world +X, viewer's left = world -X.
# We want night side (25-33%) on viewer's LEFT = world -X side.
# Day side on viewer's RIGHT = world +X side.
# Sun should illuminate from world +X direction, pointing at origin.
# Terminator runs top-to-bottom (N-S), separating day (right) from night (left).

# Sun: positioned to the right side, slightly offset toward viewer
# Target: 10-15% night on viewer's left (smaller crescent)
# Camera at (0, 0, -80) looking +Z. Sun at (72, 0, -4) - more directly from side, less behind camera
# This reduces night portion compared to (60, 0, -10) which gave 32%

SUN_ENERGY = 38
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = SUN_ENERGY
sun.color = (1.0, 0.95, 0.85)  # Warm daylight
sun_obj = bpy.data.objects.new("Sun", sun)
sun_obj.location = (72, 0, -4)  # Right side, more directly from side (less behind camera)
# Point sun at origin: direction from sun to origin = (-72, 0, 4)
# Normalized: approx (-0.997, 0, 0.055)
# Local -Z must point in world (-0.997, 0, 0.055)
# -sin(θ) = -0.997 → sin(θ) = 0.997
# -cos(θ) = 0.055 → cos(θ) = -0.055
# θ ≈ 1.62 rad (~93°)
sun_rot_y = 1.62
sun_obj.rotation_euler = (0, sun_rot_y, 0)
scene.collection.objects.link(sun_obj)

# Fill light: on viewer's left for subtle dusk/dawn - reduced energy
FILL_ENERGY = 8
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = FILL_ENERGY
fill.color = (0.3, 0.35, 0.45)
fill.size = 120
fill_obj = bpy.data.objects.new("Fill", fill)
fill_obj.location = (-72, 0, -20)  # Left side, toward camera
# Point fill at origin: direction from fill to origin = (72, 0, 20)
# Normalized: (0.961, 0, 0.267)
# Local -Z must point in world (0.961, 0, 0.267)
# -sin(θ) = 0.961 → sin(θ) = -0.961
# -cos(θ) = 0.267 → cos(θ) = -0.267
# θ ≈ 3.67 rad (~210°) or -2.61 rad (~−149°)
fill_rot_y = -2.61
fill_obj.rotation_euler = (0, fill_rot_y, 0)
scene.collection.objects.link(fill_obj)

# Minimal ambient world light
for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Strength'].default_value = 0.015

print(f"Sun energy: {SUN_ENERGY}, Fill energy: {FILL_ENERGY}")
print(f"Sun at (72, 0, -4), rotation (0, 1.62, 0) -> target 10-15% night crescent")
print(f"Fill at (-72, 0, -20), rotation (0, -2.61, 0) -> subtle dusk/dawn on viewer's left")

print(f"Sun energy: {SUN_ENERGY}, Fill energy: {FILL_ENERGY}")
print(f"Sun at (70, 0, 0) pointing at origin (day on viewer's right)")
print(f"Fill at (-70, 0, 0) pointing at origin (night fill on viewer's left)")

# ============================================================
# ANIMATION: Sphere Y-axis rotation (3 rotations over 6 seconds)
# ============================================================
sphere_rot_speed = (2 * math.pi * 3) / (scene.frame_end - scene.frame_start)  # rad/frame

for frame in range(scene.frame_start, scene.frame_end + 1):
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v12.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v12_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")