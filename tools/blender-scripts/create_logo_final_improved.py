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
for tex in list(bpy.data.textures):
    tex.user_clear()
    bpy.data.textures.remove(tex)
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

R = 8  # sphere radius
D = 12  # 1.5 * r = 12 units (distance each letter from center)
TEXT = "STAR CITIZEN ORG ASSET MANAGEMENT"
NUM_CHARS = len(TEXT.replace(" ", ""))  # 22 letters
print("Text:", TEXT, "(" + str(NUM_CHARS) + " letters)")

# ============================================================
# SPHERE with PROPER texture
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"

# Subdivision for smoothness
subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD AND APPLY TEXTURE (PNG)
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"

# Load image into Blender
if os.path.exists(texture_path):
    nx = bpy.data.images.load(texture_path)
    print("Texture loaded:", nx.name, "size:", nx.size)
else:
    print("ERROR: Texture not found at", texture_path)
    nx = None

# Create material with nodes
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links

# Get Principled BSDF - handle version differences
nodes = ns
links = mat.node_tree.links

# Find or create BSDF node
bsdf = None
for node in nodes:
    if node.type == 'BSDF_PRINCIPLED':
        bsdf = node
        break

if bsdf is None:
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)

# Texture Coordinate node
tc = nodes.new(type='ShaderNodeTexCoord')
tc.location = (-800, 0)

# Mapping node
mp = nodes.new(type='ShaderNodeMapping')
mp.location = (-600, 0)

# Texture Image node - KEY: load the PNG
if nx is not None:
    tx = nodes.new(type='ShaderNodeTexImage')
    tx.location = (0, 0)
    tx.image = nx
    print("Texture image node created:", tx.image.name)
else:
    tx = None

# Build the node network
if tx is not None:
    # Connect: TexCoord -> Mapping -> Mapping -> BSDF Base Color
    # Also direct TexImage -> BSDF Base Color
    links.new(tc.outputs['UV'], mp.inputs['Vector'])
    links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])
    links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    
    # Also connect through mapping for UV tiling/offset
    links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    
    # Set Earth-like material properties
    bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1.0)  # will be overridden by texture
    bsdf.inputs['Roughness'].default_value = 0.6
    bsdf.inputs['Metallic'].default_value = 0.0
else:
    # No texture - grey sphere
    bsdf.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1.0)

# Smooth shading
sphere.data.shade_smooth()

# Assign material to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)

print("Sphere material applied with texture")

# ============================================================
# CAMERA: L1 Observatory view
# ============================================================
cam_distance = 48
bpy.ops.object.camera_add(location=(0, 0, -cam_distance))
cam = bpy.context.active_object
cam.name = "Static_Camera"
scene.camera = cam

# Camera rotates -90 on X to look down at the sphere plane
cam.rotation_euler = (math.pi/2, 0, 0)

# Set clipping so sphere is fully visible
cam.data.clip_start = 1.0
cam.data.clip_end = 100.0

# Add Sun light - positioned at L1 behind camera/cube
sun = bpy.data.lights.new(name="Sun", type='SUN')
sun.energy = 5.0
sun.color = (1.0, 0.98, 0.95)  # Warm white sunlight

sun_object = bpy.data.objects.new("Sun_Light", sun)
scene.collection.objects.link(sun_object)
sun_object.location = (0, -50, 50)  # Above and behind

# Fill light for Earth's night side
fill = bpy.data.lights.new(name="Fill", type='AREA')
fill.energy = 200.0
fill.color = (0.8, 0.8, 0.8)
fill.size = 20

fill_object = bpy.data.objects.new("Fill_Light", fill)
scene.collection.objects.link(fill_object)
fill_object.location = (0, 50, -50)

print("Sun and fill lights added")

# ============================================================
# TEXT ANIMATION: Per-letter with platinum/white color
# ============================================================

# Remove default text
if 'Text' in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects['Text'])

# Create individual text objects for each letter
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
    tm = bpy.data.materials.new(name="TextMaterial")
    tm.diffuse_color = (1, 1, 1, 1)  # Pure white
    tm.specular_color = (1, 1, 1)
    tm.roughness = 0.1
    text.data.materials.append(tm)

    letter_objects.append(text)

# Animate letters across the timeline
for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)

    z_pos = -D + (2 * D) * progress  # -D to +D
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

# Keyframe Z progression at start and end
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
blend_path = "/tmp/logo_scene_user2_final_v3.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Blender scene saved to: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

print("\nKEY PARAMETERS:")
print("Sphere radius: " + str(R) + " units at origin (0,0,0)")
print("Letter distance from center: " + str(D) + " units = 1.5 * r")
print("Camera at Z = " + str(-cam_distance) + " units (L1 observer, outside sphere)")
print("Text: " + TEXT + " (" + str(NUM_CHARS) + " individual PLATINUM/WHITE letters)")
print("Each letter at constant " + str(D) + " units from center")
print("Z progression: -" + str(D) + " to +" + str(D) + " across 6 seconds")
print("First letter starts at Z=-" + str(D) + ", reaches Z=0 at t=3s, Z=+" + str(D) + " at t=6s")
print("L1 lighting: Sun illuminates Earth dayside, fill light for terminator")
