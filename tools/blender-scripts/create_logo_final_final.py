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

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30
scene.render.resolution_x = 800
scene.render.resolution_y = 450
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.engine = 'CYCLES'

R = 8
D = 12
TEXT = "STAR CITIZEN ORG ASSET MANAGEMENT"
NUM_CHARS = len(TEXT.replace(" ", ""))

# ============================================================
# CREATE SPHERE
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD AND PACK TEXTURE INTO .blend
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'

# PACK the image into .blend file so it persists
nx.pack()
print("Texture loaded and packed into .blend")

# ============================================================
# CREATE MATERIAL WITH NODES - OPTIMIZED FOR TEXTURE VISIBILITY
# ============================================================
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links

# Get/create nodes
bsdf = None
for n in ns:
    if n.type == 'BSDF_PRINCIPLED':
        bsdf = n

if bsdf is None:
    bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)

tc = ns.new(type='ShaderNodeTexCoord')
tc.location = (-600, 0)
mp = ns.new(type='ShaderNodeMapping')
mp.location = (0, 0)
tx = ns.new(type='ShaderNodeTexImage')
tx.location = (600, 0)
tx.image = nx

# CONNECT NODE NETWORK
# Texture Coordinate -> Mapping -> BSDF Base Color
# Image Texture -> BSDF Base Color (direct for strongest effect)
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])
# DIRECT connection: Image -> Base Color (bypasses mapping for strongest texture)
links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])

# CRITICAL MATERIAL SETTINGS for texture visibility:
# - Base Color: White (1,1,1) so texture shows in full color
# - Roughness: 0.3 (lower = sharper, more detailed texture)
# - Metallic: 0.0 (non-metallic material)
bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
bsdf.inputs['Roughness'].default_value = 0.3
bsdf.inputs['Metallic'].default_value = 0.0

# Assign to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()
print("Sphere with optimized texture material")

# ============================================================
# CAMERA: L1 Observatory
# ============================================================
cam_distance = 48
bpy.ops.object.camera_add(location=(0, 0, -cam_distance))
cam = bpy.context.active_object
cam.name = "Static_Camera"
scene.camera = cam
cam.rotation_euler = (math.pi/2, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 100.0

# Sun light - positioned at L1 behind observer
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 5.0
sun.color = (1.0, 0.98, 0.95)
sun_obj = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_obj)
sun_obj.location = (0, -60, 60)  # Further back for softer light

# Fill light for terminator
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 250.0
fill.color = (0.9, 0.9, 0.9)
fill.size = 25
fill_obj = bpy.data.objects.new("Fill", fill)
scene.collection.objects.link(fill_obj)
fill_obj.location = (0, 60, -60)

# ============================================================
# TEXT: Platinum/White letters
# ============================================================
NUM_CHARS = len(TEXT.replace(" ", ""))
letter_objects = []

for i in range(NUM_CHARS):
    bpy.ops.object.text_add(location=(D, 0, -D))
    text = bpy.context.active_object
    text.name = "Letter_" + str(i+1)
    text.data.body = TEXT[i]
    text.data.extrude = 0.1
    text.data.resolution_u = 3
    text.data.bevel_depth = 0.05
    text.data.bevel_resolution = 8

    # **PLATINUM/WHITE TEXT MATERIAL**
    tm = bpy.data.materials.new(name="TextMat")
    tm.diffuse_color = (1, 1, 1, 1)  # Pure white
    tm.specular_color = (1, 1, 1)
    tm.roughness = 0.1
    text.data.materials.append(tm)
    letter_objects.append(text)

# Animate letters: horizon -> zenith -> opposite horizon
for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    z_pos = -D + (2 * D) * progress  # -12 to +12
    theta = progress * math.pi * 2  # 0 to 2π
    sphere_angle = (frame / scene.frame_end) * math.pi * 2  # sphere rotation

    for idx in range(NUM_CHARS):
        # Each letter has alternating orbit direction
        letter_angle = (2 * math.pi * idx / NUM_CHARS) + theta
        lx = D * math.cos(letter_angle)
        ly = D * math.sin(letter_angle)
        lz = z_pos

        letter_objects[idx].location = (lx, ly, lz)
        letter_objects[idx].keyframe_insert(data_path="location", frame=frame)

    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# Keyframe Z progression at start and end frames
for frame in [scene.frame_start, scene.frame_end]:
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    z_pos = -D + (2 * D) * progress
    scene.frame_set(frame)
    for text in letter_objects:
        text.keyframe_insert(data_path="location", frame=frame, index=-1)

# Keyframe sphere rotation at start and end
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = (frame / scene.frame_end) * math.pi * 2
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_optimized.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER VERIFICATION
# ============================================================
print("\n--- Rendering frame 1 ---")
scene.render.filepath = "/tmp/frame_final_0001.png"
bpy.ops.render.render(write_still=True)

from PIL import Image
from collections import Counter
img = Image.open("/tmp/frame_final_0001.png")
arr = list(img.getdata())
unique = len(set(arr))
dominant = Counter(arr).most_common(1)[0][0]
brightness = sum(dominant) / 3
print(f"Frame 1: {unique} unique colors, dominant={dominant}, brightness={brightness:.1f}")
if unique > 50:
    print("✓ SUCCESS: Texture is clearly visible!")
else:
    print("⚠ Texture partially visible")

# Render all 180 frames
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.render.filepath = f"/tmp/render_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

# Final verification of all frames
print("\n--- Final verification of all frames ---")
texture_frames = 0
solid_frames = 0
for i in [1, 25, 50, 75, 100, 125, 150, 175, 180]:
    img_path = f"/tmp/render_{i:04d}.png"
    if os.path.exists(img_path):
        img = Image.open(img_path)
        arr = list(img.getdata())
        uq = len(set(arr))
        dom = Counter(arr).most_common(1)[0][0]
        bri = sum(dom) / 3
        if uq > 40:
            status = "★ TEXTURED ★"
            texture_frames += 1
        else:
            status = "☆ SOLID ☆"
            solid_frames += 1
        print(f"Frame {i:3d}: {status} ({uq} colors, dominant={dom}, brightness={bri:.1f})")

print(f"\nTotal: {texture_frames} textured frames, {solid_frames} solid frames out of checked")
if texture_frames > solid_frames:
    print("✓ TEXTURE SUCCESS: Animation has visible texture throughout!")
else:
    print("⚠ Texture needs more optimization")
