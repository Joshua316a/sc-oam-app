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
# LOAD TEXTURE
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'
print("Texture loaded:", nx.name)

# ============================================================
# CREATE MATERIAL WITH NODES
# ============================================================
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links

# Get nodes
bsdf = None
for n in ns:
    if n.type == 'BSDF_PRINCIPLED':
        bsdf = n

tc = ns.new(type='ShaderNodeTexCoord')
tc.location = (-600, 0)
mp = ns.new(type='ShaderNodeMapping')
mp.location = (0, 0)
tx = ns.new(type='ShaderNodeTexImage')
tx.location = (600, 0)
tx.image = nx

# Connect node network
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])
links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])

# Material settings
if bsdf:
    bsdf.inputs['Roughness'].default_value = 0.6
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)

# Assign to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()
print("Sphere with texture applied")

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

# Sun light
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 5.0
sun.color = (1.0, 0.98, 0.95)
sun_obj = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_obj)
sun_obj.location = (0, -50, 50)

# Fill light
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 200.0
fill.color = (0.8, 0.8, 0.8)
fill.size = 20
fill_obj = bpy.data.objects.new("Fill", fill)
scene.collection.objects.link(fill_obj)
fill_obj.location = (0, 50, -50)

# ============================================================
# TEXT: Platinum/White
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

    tm = bpy.data.materials.new(name="TextMat")
    tm.diffuse_color = (1, 1, 1, 1)
    text.data.materials.append(tm)
    letter_objects.append(text)

# Animate letters
for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    z_pos = -D + (2 * D) * progress
    theta = progress * math.pi * 2
    sphere_angle = (frame / scene.frame_end) * math.pi * 2

    for idx in range(NUM_CHARS):
        letter_angle = (2 * math.pi * idx / NUM_CHARS) + theta
        lx = D * math.cos(letter_angle)
        ly = D * math.sin(letter_angle)
        lz = z_pos

        letter_objects[idx].location = (lx, ly, lz)
        letter_objects[idx].keyframe_insert(data_path="location", frame=frame)

    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# Keyframe Z at start/end
for frame in [scene.frame_start, scene.frame_end]:
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    z_pos = -D + (2 * D) * progress
    scene.frame_set(frame)
    for text in letter_objects:
        text.keyframe_insert(data_path="location", frame=frame, index=-1)

# Keyframe sphere rotation at start/end
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = (frame / scene.frame_end) * math.pi * 2
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_v4_test.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved blend file to:", blend_path)

# ============================================================
# RENDER VERIFICATION
# ============================================================
print("\n--- Rendering frame 1 ---")
scene.render.filepath = "/tmp/frame_v4_0001.png"
bpy.ops.render.render(write_still=True)

from PIL import Image
from collections import Counter
img = Image.open("/tmp/frame_v4_0001.png")
arr = list(img.getdata())
unique = len(set(arr))
dominant = Counter(arr).most_common(1)[0][0]
brightness = sum(dominant) / 3
print(f"Frame 1: {unique} unique colors, dominant={dominant}, brightness={brightness:.1f}")
if unique > 50:
    print("✓ SUCCESS: Texture is showing!")
else:
    print("✗ FAILURE: Still solid color")

# Render all frames
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.render.filepath = f"/tmp/render_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

# Final verification
print("\n--- Final verification ---")
for i in [1, 50, 100, 180]:
    img_path = f"/tmp/render_{i:04d}.png"
    if os.path.exists(img_path):
        img = Image.open(img_path)
        arr = list(img.getdata())
        uq = len(set(arr))
        dom = Counter(arr).most_common(1)[0][0]
        bright = sum(dom) / 3
        status = "★ TEXTURED ★" if uq > 50 else "☆ SOLID ☆"
        print(f"Frame {i:3d}: {status} ({uq} colors, dominant={dom}, brightness={bright:.1f})")
