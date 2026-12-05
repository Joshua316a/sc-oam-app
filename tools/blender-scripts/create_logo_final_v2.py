#!/usr/bin/env python3
import bpy
import os
import math

# Clean state completely
for obj in list(bpy.data.objects):
    obj.user_clear()
    bpy.data.objects.remove(obj)
for mat in list(bpy.data.materials):
    mat.user_clear()
    bpy.data.materials.remove(mat)
for tex in list(bpy.data.textures):
    tex.user_clear()
    bpy.data.textures.remove(tex)
for img in list(bpy.data.images):
    img.user_clear()
    bpy.data.images.remove(img)

# Scene setup
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30
scene.render.resolution_x = 800
scene.render.resolution_y = 450
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'

# IMPORTANT: Set render engine early
scene.render.engine = 'CYCLES'

R = 8  # sphere radius
D = 12  # 1.5 * r = 12 units

print("Text: STAR CITIZEN ORG ASSET MANAGEMENT (" + str(len(TEXT := "STAR CITIZEN ORG ASSET MANAGEMENT".replace(" ", ""))) + " letters)")

# ============================================================
# CREATE SPHERE WITH UV MAP
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"

# Subdivision for smoothness
subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD TEXTURE with Non-Color space
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"

# Load image and set to Non-Color (critical for albedo map)
nx = bpy.data.images.load(texture_path)
nx.colorspace_settings.name = 'Non-Color'
print("Texture loaded:", nx.name, "colorspace: Non-Color, size:", nx.size)

# ============================================================
# CREATE MATERIAL WITH TEXTURE NODES
# ============================================================
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links

# Find or create nodes
bsdf = None
tc = None
mp = None
tx = None

for node in ns:
    if node.type == 'BSDF_PRINCIPLED':
        bsdf = node
    if node.type == 'TEX_COORD':
        tc = node
    if node.type == 'MAPPING':
        mp = node

# If nodes don't exist, create them
if bsdf is None:
    bsdf = ns.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)
if tc is None:
    tc = ns.new(type='ShaderNodeTexCoord')
    tc.location = (-800, 0)
if mp is None:
    mp = ns.new(type='ShaderNodeMapping')
    mp.location = (-600, 0)

# CRITICAL: Set Texture Coordinate to use UV coordinates
# The input 'UV' must be connected from the object's UV layer
# But first, let's ensure the sphere has UVs
if sphere.data.uv_layers:
    # Use the active UV layer
    tc.inputs['UV'].default_value = sphere.data.uv_layers.active.data[0].uv if sphere.data.uv_layers.active else (0, 0)
    
    # Also try setting the coordinate space
    if hasattr(tc, 'interpolation'):
        tc.interpolation = 'Linear'

# Create Texture Image node
tx = ns.new(type='ShaderNodeTexImage')
tx.location = (0, 0)
tx.image = nx
# CRITICAL: Ensure Non-Color is maintained
if tx.image:
    tx.image.colorspace_settings.name = 'Non-Color'

print("Texture Image node created:", tx.image.name)

# ============================================================
# CONNECT THE NODE NETWORK
# ============================================================
# Connect: TexCoord -> Mapping -> BSDF Base Color
# Connect: Image -> Mapping (optional) or direct to BSDF

# Option 1: Direct connection (simpler)
links.new(tc.outputs['UV'], bsdf.inputs['Base Color'])

# Option 2: Through Mapping (more control)
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])

# Also connect the image texture color
if tx.image:
    links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])

# Set material properties for best texture results
if bsdf:
    bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.6
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Subsurface'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Subsurface Weight'].default_value = 0.5

# Assign material to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

sphere.data.shade_smooth()

print("Material applied to sphere with texture nodes")

# ============================================================
# CAMERA: L1 Observatory view
# ============================================================
cam_distance = 48
bpy.ops.object.camera_add(location=(0, 0, -cam_distance))
cam = bpy.context.active_object
cam.name = "Static_Camera"
scene.camera = cam

cam.rotation_euler = (math.pi/2, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 100.0

# Sun light - L1 position
sun = bpy.data.lights.new(name="Sun", type='SUN')
sun.energy = 5.0
sun.color = (1.0, 0.98, 0.95)
sun_object = bpy.data.objects.new("Sun_Light", sun)
scene.collection.objects.link(sun_object)
sun_object.location = (0, -50, 50)

# Fill light
fill = bpy.data.lights.new(name="Fill", type='AREA')
fill.energy = 200.0
fill.color = (0.8, 0.8, 0.8)
fill.size = 20
fill_object = bpy.data.objects.new("Fill_Light", fill)
scene.collection.objects.link(fill_object)
fill_object.location = (0, 50, -50)

print("L1 lighting set up")

# ============================================================
# TEXT ANIMATION: Platinum/White letters
# ============================================================

# Remove default text
if 'Text' in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects['Text'])

NUM_CHARS = len("STAR CITIZEN ORG ASSET MANAGEMENT".replace(" ", ""))
letter_objects = []

for i in range(NUM_CHARS):
    bpy.ops.object.text_add(location=(D, 0, -D))
    text = bpy.context.active_object
    text.name = "Letter_" + str(i+1)
    text.data.body = "STAR CITIZEN ORG ASSET MANAGEMENT"[i]
    text.data.extrude = 0.1
    text.data.resolution_u = 3
    text.data.bevel_depth = 0.05
    text.data.bevel_resolution = 8

    # **PLATINUM/WHITE TEXT MATERIAL**
    tm = bpy.data.materials.new(name="TextMaterial")
    tm.diffuse_color = (1, 1, 1, 1)  # Pure white
    tm.specular_color = (1, 1, 1)
    tm.roughness = 0.1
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
        letter_x = D * math.cos(letter_angle)
        letter_y = D * math.sin(letter_angle)
        letter_z = z_pos

        letter_objects[idx].location = (letter_x, letter_y, letter_z)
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
blend_path = "/tmp/logo_scene_v2_test.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)

# ============================================================
# RENDER VERIFICATION
# ============================================================
print("\n--- RENDERING FRAME 1 ---")
scene.render.filepath = "/tmp/frame_test_0001.png"
bpy.ops.render.render(write_still=True)

from PIL import Image
img = Image.open("/tmp/frame_test_0001.png")
arr = list(img.getdata())
unique_colors = len(set(arr))
print(f"Frame 1: {img.size[0]}x{img.size[1]}, {unique_colors} unique colors, dominant RGB={Counter(arr).most_common(1)[0][0]}")

# Render all frames
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.render.filepath = f"/tmp/render_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  Rendered {i}/180 frames")

print("\nAll frames rendered. Checking texture...")

# Check texture in rendered frames
for i in [1, 50, 100, 180]:
    img_path = f"/tmp/render_{i:04d}.png"
    if os.path.exists(img_path):
        img = Image.open(img_path)
        arr = list(img.getdata())
        unique_colors = len(set(arr))
        counter = Counter(arr)
        dominant = counter.most_common(1)[0][0]
        brightness = sum(dominant) / 3
        if unique_colors > 50:
            status = "★ TEXTURED ★"
        else:
            status = "☆ SOLID ☆"
        print(f"Frame {i:3d}: {status} ({unique_colors} colors, dominant={dominant}, brightness={brightness:.1f})")
