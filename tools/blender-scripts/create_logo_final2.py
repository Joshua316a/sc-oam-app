import bpy
import os
import math
import subprocess

# Clean state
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
# Render as PNG sequence
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = "/tmp/logo_frame_"

# Load Nyx texture (equirectangular map)
texture_path = "/Users/colin/Development/sc-oam-app/web/public/blender-assets/nyx-i_albedo.png"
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
    
    # Render this frame to file
    scene.frame_set(frame)
    scene.render.filepath = os.path.join("/tmp", f"logo_frame_{frame:03d}.png")
    bpy.ops.render.render(write_still=True)
    if 'Render Result' in bpy.data.images:
        rendered = bpy.data.images['Render Result']
        rendered.filepath = os.path.join("/tmp", f"logo_frame_{frame:03d}.png")
        rendered.save()

# CREATE VIDEO WITH FFMPEG
print("Creating video with FFMPEG...")
result = subprocess.run([
    'ffmpeg', '-framerate', '30',
    '-i', '/tmp/logo_frame_%03d.png',
    '-c:v', 'libx264',
    '-pix_fmt', 'yuv420p',
    '-y', '/tmp/logo_animation_final.mp4'
], capture_output=True, text=True)

if result.returncode == 0:
    print("Video created successfully!")
    print(f"Video size: {os.path.getsize('/tmp/logo_animation_final.mp4'):,} bytes")
else:
    print(f"FFmpeg error: {result.stderr[-500:]}")

print("Done! 180 frames rendered")
