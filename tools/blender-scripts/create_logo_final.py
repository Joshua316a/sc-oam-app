import bpy
import os
import math

# Clean state - remove everything
for obj in list(bpy.data.objects):
    obj.select_set(True)
bpy.ops.object.delete()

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
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.audio_channels = 'STEREO'
scene.render.ffmpeg.bitrate = 8000
scene.render.filepath = "/tmp/logo_animation_final.mp4"

# Load Nyx texture (equirectangular map)
texture_path = "/Users/colin/Downloads/Nyx_I-raw_textures/nyx-i_albedo.png"
nx = bpy.data.images.load(texture_path, flip_y=True)
print(f"Loaded texture: {nx.name}, size: {nx.size}")

# Planet material with equirectangular mapping using ShaderNodes
mat = bpy.data.materials.new(name="PlanetMaterial")
mat.use_nodes = True
ns = mat.node_tree.nodes
links = mat.node_tree.links
bsdf = ns.get("Principled BSDF")

# Texture Coordinate node
tc = ns.new(type='ShaderNodeTexCoord')
tc.location = (-800, 0)

# Mapping node
mp = ns.new(type='ShaderNodeMapping')
mp.location = (-600, 0)

# Image Texture node
tx = ns.new(type='ShaderNodeTexImage')
tx.location = (0, 0)
tx.image = nx
if tx.image:
    tx.image.colorspace_settings.name = 'Non-Color'

# Mapping input
links.new(tc.outputs['UV'], mp.inputs['Vector'])
links.new(mp.outputs['Vector'], bsdf.inputs['Base Color'])
links.new(tx.outputs['Color'], mp.inputs['Vector'])

# Add UV Sphere with subdivision for smooth surface
bpy.ops.mesh.primitive_uv_sphere_add(radius=8, location=(0, 0, 0))
sphere = bpy.context.active_object
sphere.name = "Nyx_Planet"
sphere.data.shade_smooth()

# Add subdivision surface for smoothness
subsurf = sphere.modifiers.new(name="Subdivision", type='SUBSURF')
subsurf.levels = 4
subsurf.render_levels = 4

# Add Material to sphere
if sphere.data.materials:
    sphere.data.materials[0] = mat
else:
    sphere.data.materials.append(mat)
sphere.data.shade_smooth()

# --- TEXT ANIMATION ---
text_body = "STAR CITIZEN ORG ASSET MANAGEMENT"

bpy.ops.object.text_add(location=(0, 0, 8))
text = bpy.context.active_object
text.name = "Scrolling_Text"
text.data.body = text_body
text.data.extrude = 0.1
text.data.resolution_u = 3
text.data.bevel_depth = 0.05
text.data.bevel_resolution = 8

# White text material
tm = bpy.data.materials.new(name="TextMaterial")
tm.diffuse_color = (1, 1, 1, 1)
text.data.materials.append(tm)

# --- ANIMATION: Planet rotation + Text scrolling ---
for frame in range(scene.frame_start, scene.frame_end + 1):
    # Planet rotation: left-to-right
    angle = (frame / scene.frame_end) * math.pi * 2  # Full rotation
    sphere.rotation_euler[2] = angle
    sphere.keyframe_insert(data_path="rotation_euler", frame=frame, index=2)
    
    # Text scrolling: right-to-left along equator
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    lon_start = math.radians(170)   # Right edge
    lon_end = math.radians(-170)    # Left edge
    lon = lon_start + (lon_end - lon_start) * progress
    
    # Position on equator (radius 8)
    text_x = 8 * math.cos(lon)
    text_z = 8 * math.sin(lon)
    text.location = (text_x, 0, text_z)
    
    # Scale: dot -> legible -> dot
    if progress < 0.5:
        sp = progress * 2
        scale = 0.1 + (2.0 - 0.1) * sp * sp  # ease-out
    else:
        sp = (1 - progress) * 2
        scale = 2.0 - (2.0 - 0.1) * (1 - sp * sp)  # ease-in
    
    text.scale = (scale, scale, scale)
    
    # Keyframe location and scale
    text.keyframe_insert(data_path="location", frame=frame)
    text.keyframe_insert(data_path="scale", frame=frame)

# --- CAMERA: Positioned further back to show full sphere ---
bpy.ops.object.camera_add(location=(0, -20, 0))
cam = bpy.context.active_object
cam.name = "Planet_Camera"
scene.camera = cam

for frame in range(scene.frame_start, scene.frame_end + 1):
    progress = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start)
    cam_angle = progress * math.pi  # 180 degree sweep
    cam.location = (15 * math.sin(cam_angle), -15 * math.cos(cam_angle), 0)
    # Point camera at origin (sphere center)
    to_middle = (-cam.location.x, -cam.location.y, -cam.location.z)
    cam.rotation_euler = (math.pi/2, 0, math.atan2(to_middle[1], to_middle[0]) + math.pi/2)
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)

# --- LIGHTING ---
# Key light
if 'Sun' in bpy.data.lights:
    bpy.data.lights['Sun'].energy = 5.0
# Fill light
light_data = bpy.data.lights.new(name="FillLight", type='AREA')
light_data.energy = 200
light_obj = bpy.data.objects.new("FillLightObj", light_data)
scene.collection.objects.link(light_obj)
light_obj.location = (10, -10, 10)

# --- RENDER ANIMATION ---
print("Starting render animation...")
try:
    bpy.ops.render.render_animation(write_still=False)
    print(f"Render complete! Video saved to: {scene.render.filepath}")
    
    # Verify video
    if os.path.exists(scene.render.filepath):
        size = os.path.getsize(scene.render.filepath)
        print(f"Video file size: {size:,} bytes ({size/1024:.1f} KB)")
        print(f"Video duration: {scene.frame_end / scene.render.fps:.1f} seconds")
    else:
        print("ERROR: Video file was not created!")
except Exception as e:
    print(f"Render error: {e}")
    import traceback
    traceback.print_exc()

print("Done!")
