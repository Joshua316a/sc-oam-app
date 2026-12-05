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
# SPHERE (Planet) with texture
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

# Clear default nodes
ns.clear()

# Create nodes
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
bsdf.inputs['Roughness'].default_value = 0.4
bsdf.inputs['Metallic'].default_value = 0.0

output = ns.new(type='ShaderNodeOutputMaterial')
output.name = "Material Output"
output.location = (600, 0)

# Connect nodes: TexCoord -> Mapping -> TextureImage -> BSDF -> Output
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], tx.inputs['Vector'])
links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Assign to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()
print(f"Sphere radius: {R}, texture applied via nodes")

# ============================================================
# CAMERA: L1 Observatory view - positioned to see full sphere
# ============================================================
bpy.ops.object.camera_add(location=(0, 0, -80))
cam = bpy.context.active_object
cam.name = "L1_Camera"
scene.camera = cam

cam.rotation_euler = (math.pi, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 200.0

# ============================================================
# LIGHTING: Day/Night cycle
# Sun orbits the planet to create day/night as sphere rotates
# ============================================================
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 8.0
sun.color = (1.0, 0.98, 0.95)
sun_obj = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_obj)

# Fill light (softer, for night side)
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 100.0
fill.color = (0.6, 0.7, 0.9)
fill.size = 50
fill_obj = bpy.data.objects.new("Fill", fill)
scene.collection.objects.link(fill_obj)

# ============================================================
# ANIMATION: Sphere Y-axis rotation + Sun orbiting for day/night cycle
# ============================================================
sphere_rot_speed = (2 * math.pi) / (scene.frame_end - scene.frame_start)  # rad/frame

for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    
    # Sphere rotation (360° Y-axis spin over animation)
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    
    # Sun orbits around the planet in the XY plane to create day/night
    # Sun moves in a circle: starts at front (-Y), goes to right (+X), back (+Y), left (-X)
    sun_angle = progress * (2 * math.pi)
    sun_radius = 60
    sun_x = sun_radius * math.sin(sun_angle)
    sun_y = sun_radius * math.cos(sun_angle)
    sun_z = 30  # Slightly elevated for proper illumination angle
    sun_obj.location = (sun_x, sun_y, sun_z)
    sun_obj.keyframe_insert(data_path="location", frame=frame)
    
    # Fill light stays opposite the sun for night-side fill
    fill_x = -sun_x
    fill_y = -sun_y
    fill_z = -20
    fill_obj.location = (fill_x, fill_y, fill_z)
    fill_obj.keyframe_insert(data_path="location", frame=frame)

# Keyframes at start/end for smooth easing
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v7.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.frame_set(i)  # Evaluate animation at this frame
    scene.render.filepath = f"/tmp/frame_v7_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")