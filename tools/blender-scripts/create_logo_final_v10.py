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

# Set background to deep space
for n in wn:
    if n.type == 'BACKGROUND':
        n.inputs['Color'].default_value = (0.0, 0.0, 0.01, 1.0)  # Deep space
        n.inputs['Strength'].default_value = 1.0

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
# CAMERA: L1 Observatory view
# ============================================================
bpy.ops.object.camera_add(location=(0, 0, -80))
cam = bpy.context.active_object
cam.name = "L1_Camera"
scene.camera = cam
cam.rotation_euler = (math.pi, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 200.0

# ============================================================
# LIGHTING: Fixed bright Sun for clear Day/Night terminator
# In CYCLES, SUN lights are directional - position doesn't matter, rotation does
# Fixed sun pointing at the sphere creates a static terminator that moves
# across the surface as the planet rotates on its Y axis
# ============================================================
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 50.0  # Very bright for strong day/night contrast
sun.color = (1.0, 0.95, 0.85)  # Warm daylight
sun_obj = bpy.data.objects.new("Sun", sun)
# Point sun at origin (0,0,0) from position (0, -60, 60)
sun_obj.location = (0, -60, 60)
sun_obj.rotation_euler = (math.radians(45), 0, 0)  # Point down at sphere
scene.collection.objects.link(sun_obj)

# Fill light for night side (soft, cool)
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 80.0
fill.color = (0.4, 0.5, 0.7)
fill.size = 80
fill_obj = bpy.data.objects.new("Fill", fill)
fill_obj.location = (0, 60, -30)
fill_obj.rotation_euler = (math.radians(-45), math.pi, 0)  # Point at sphere from opposite side
scene.collection.objects.link(fill_obj)

# ============================================================
# ANIMATION: Sphere Y-axis rotation (3 rotations over 6 seconds)
# ============================================================
# 3 full rotations = 1080° over animation
sphere_rot_speed = (2 * math.pi * 3) / (scene.frame_end - scene.frame_start)  # rad/frame

for frame in range(scene.frame_start, scene.frame_end + 1):
    # Sphere rotation (3 full rotations over animation)
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# Keyframes at start/end for smooth easing
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v10.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v10_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")