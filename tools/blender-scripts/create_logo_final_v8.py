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
# WORLD: Star field background (Pillars of Creation style)
# ============================================================
world = bpy.data.worlds.new("StarFieldWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()

# Background node
bg = wn.new(type='ShaderNodeBackground')
bg.name = "Background"
bg.location = (400, 0)
bg.inputs['Color'].default_value = (0.0, 0.0, 0.02, 1.0)  # Deep space black-blue
bg.inputs['Strength'].default_value = 1.0

# Output node
output = wn.new(type='ShaderNodeOutputWorld')
output.name = "World Output"
output.location = (800, 0)

# Noise texture for stars
noise = wn.new(type='ShaderNodeTexNoise')
noise.name = "StarNoise"
noise.location = (-600, 0)
noise.inputs['Scale'].default_value = 40.0  # Fine grain for stars
noise.inputs['Detail'].default_value = 8.0
noise.inputs['Roughness'].default_value = 0.4
noise.inputs['Distortion'].default_value = 0.0

# ColorRamp to create star dots from noise
ramp = wn.new(type='ShaderNodeValToRGB')
ramp.name = "StarRamp"
ramp.location = (-200, 0)
ramp.color_ramp.elements[0].position = 0.95
ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp.color_ramp.elements[1].position = 0.995
ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

# Connect: Noise -> ColorRamp -> Background Color
wl.new(noise.outputs['Fac'], ramp.inputs['Fac'])
wl.new(ramp.outputs['Color'], bg.inputs['Color'])
wl.new(bg.outputs['Background'], output.inputs['Surface'])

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
bsdf.inputs['Emission Strength'].default_value = 0.0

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
# LIGHTING: Bright Sun for clear Day/Night terminator
# ============================================================
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 35.0  # Increased for strong day/night contrast
sun.color = (1.0, 0.98, 0.95)
sun_obj = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_obj)

fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 60.0  # Softer fill for night side
fill.color = (0.5, 0.6, 0.8)
fill.size = 60
fill_obj = bpy.data.objects.new("Fill", fill)
scene.collection.objects.link(fill_obj)

# ============================================================
# ANIMATION: Sphere Y-axis rotation (faster) + Sun orbiting for day/night
# ============================================================
# 3 full rotations over 180 frames (6 seconds) = 1 rotation every 2 seconds
sphere_rot_speed = (2 * math.pi * 3) / (scene.frame_end - scene.frame_start)  # rad/frame

for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    
    # Sphere rotation (3 full rotations = 1080° over animation)
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    
    # Sun orbits around the planet for day/night cycle
    sun_angle = progress * (2 * math.pi)
    sun_radius = 60
    sun_x = sun_radius * math.sin(sun_angle)
    sun_y = sun_radius * math.cos(sun_angle)
    sun_z = 30
    sun_obj.location = (sun_x, sun_y, sun_z)
    sun_obj.keyframe_insert(data_path="location", frame=frame)
    
    # Fill light opposite the sun
    fill_obj.location = (-sun_x, -sun_y, -20)
    fill_obj.keyframe_insert(data_path="location", frame=frame)

# Keyframes at start/end for smooth easing
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v8.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)
    scene.render.filepath = f"/tmp/frame_v8_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")