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
# SPHERE (Earth) with texture
# ============================================================
R = 12  # Sphere radius
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Earth"

subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# ============================================================
# LOAD TEXTURE (Nyx albedo) and PACK into .blend
# ============================================================
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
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
bsdf.inputs['Roughness'].default_value = 0.6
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
# CAMERA: L1 Observatory view - positioned to see full sphere + letter orbit
# ============================================================
# Camera at Z=-80 looking toward origin (full sphere + 360° letter orbit visible)
# Rotation (pi, 0, 0) makes camera look in +Z direction toward origin
bpy.ops.object.camera_add(location=(0, 0, -80))
cam = bpy.context.active_object
cam.name = "L1_Camera"
scene.camera = cam

cam.rotation_euler = (math.pi, 0, 0)
cam.data.clip_start = 1.0
cam.data.clip_end = 200.0

# Sun light - L1 position (behind camera, illuminating Earth dayside)
sun = bpy.data.lights.new("Sun", 'SUN')
sun.energy = 5.0
sun.color = (1.0, 0.98, 0.95)
sun_obj = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_obj)
sun_obj.location = (0, -60, 60)

# Fill light for terminator
fill = bpy.data.lights.new("Fill", 'AREA')
fill.energy = 250.0
fill.color = (0.9, 0.9, 0.9)
fill.size = 30
fill_obj = bpy.data.objects.new("Fill", fill)
scene.collection.objects.link(fill_obj)
fill_obj.location = (0, 60, -50)

# ============================================================
# TEXT: 22 Letters (STAR CITIZEN ORG ASSET MANAGEMENT), 360° Full Orbit
# ============================================================
TEXT = "STAR CITIZEN ORG ASSET MANAGEMENT"
VISIBLE_TEXT = TEXT.replace(" ", "")
NUM_CHARS = len(VISIBLE_TEXT)  # 29 letters

print(f"Text: '{TEXT}' -> {NUM_CHARS} visible letters")

# Create individual text objects for each letter
letter_objects = []

for i in range(NUM_CHARS):
    bpy.ops.object.text_add(location=(18, 0, 0))  # D=18 from center
    text = bpy.context.active_object
    text.name = "Letter_" + str(i+1)
    text.data.body = VISIBLE_TEXT[i]
    text.data.extrude = 0.1
    text.data.resolution_u = 3
    text.data.bevel_depth = 0.05
    text.data.bevel_resolution = 8

    # PLATINUM/WHITE TEXT MATERIAL
    tm = bpy.data.materials.new(name="TextMat")
    tm.diffuse_color = (1, 1, 1, 1)  # Pure white
    tm.specular_color = (1, 1, 1)
    tm.roughness = 0.1
    text.data.materials.append(tm)
    letter_objects.append(text)

# ============================================================
# ANIMATION: Text orbits full 360° around sphere, counter to sphere rotation, facing camera tangentially
# ============================================================

# Sphere rotation: full 360° over 180 frames (2π radians)
sphere_rot_speed = (2 * math.pi) / (scene.frame_end - scene.frame_start)  # rad/frame

# Animate letters
for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)  # 0 to 1
    
    # Sphere rotation (360° over the animation)
    sphere_angle = sphere_rot_speed * (frame - scene.frame_start)
    sphere.rotation_euler[1] = sphere_angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    
    # Text orbit: move across FULL 360° circle
    # Formula: absolute_angle = progress * 2π + idx * spacing
    # where spacing = 2π / NUM_CHARS
    # Each letter completes one full 360° orbit during the animation
    
    spacing = (2 * math.pi) / NUM_CHARS if NUM_CHARS > 1 else 0
    
    for idx in range(NUM_CHARS):
        # Letter's absolute angle around the full 360° circle, progressing during animation
        absolute_angle = progress * (2 * math.pi) + idx * spacing
        
        # Position on circle at letter_radius (D=18), at letter_angle
        # In equatorial plane (Z=0), full 360° around the sphere
        lx = 18 * math.cos(absolute_angle)
        ly = 18 * math.sin(absolute_angle)
        lz = 0  # Fixed in equatorial plane
        
        letter_objects[idx].location = (lx, ly, lz)
        letter_objects[idx].keyframe_insert(data_path="location", frame=frame)
        
        # Rotate letter tangentially (along the circular path),
        # so the typeface presents toward the direction of motion
        # "circular patch with text running around the border" effect
        # Tangential direction: atan2(ly, lx) + π/2 (90° CCW from radial)
        letter_rotation = math.atan2(ly, lx) + math.pi/2
        letter_objects[idx].rotation_euler[2] = letter_rotation
        letter_objects[idx].keyframe_insert(data_path="rotation_euler", frame=frame, index=2)

# Keyframe at start and end for smooth easing
for frame in [scene.frame_start, scene.frame_end]:
    scene.frame_set(frame)
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    spacing = (2 * math.pi) / NUM_CHARS if NUM_CHARS > 1 else 0
    
    for idx in range(NUM_CHARS):
        absolute_angle = progress * (2 * math.pi) + idx * spacing
        lx = 18 * math.cos(absolute_angle)
        ly = 18 * math.sin(absolute_angle)
        lz = 0
        letter_objects[idx].location = (lx, ly, lz)
        letter_objects[idx].keyframe_insert(data_path="location", frame=frame, index=-1)
        
        # Tangential orientation at end frame too
        letter_rotation = math.atan2(ly, lx) + math.pi/2
        letter_objects[idx].rotation_euler[2] = letter_rotation
        letter_objects[idx].keyframe_insert(data_path="rotation_euler", frame=frame, index=2)

# Sphere rotation keyframes at start/end
for frame in [scene.frame_start, scene.frame_end]:
    sphere_angle = (2 * math.pi) / (scene.frame_end - scene.frame_start) * (frame - scene.frame_start)
    scene.frame_set(frame)
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)

# ============================================================
# SAVE .blend FILE
# ============================================================
blend_path = "/tmp/logo_final_v5_updated.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("Saved: " + blend_path)
print("File size: " + str(os.path.getsize(blend_path)) + " bytes")

# ============================================================
# RENDER ALL FRAMES
# ============================================================
print("\nRendering all 180 frames...")
for i in range(1, 181):
    scene.render.filepath = f"/tmp/frame_v5_final_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
    if i % 30 == 0:
        print(f"  {i}/180 frames rendered")

print("\nDone!")