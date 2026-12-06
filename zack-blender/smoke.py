import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add()
cube = bpy.context.object
bpy.ops.object.camera_add(location=(4,-6,3))
cam = bpy.context.object
cam.rotation_euler = (-cam.location).to_track_quat('-Z','Y').to_euler()
scene = bpy.context.scene
scene.camera = cam
bpy.ops.object.light_add(type='AREA', location=(2,-3,5))
bpy.context.object.data.energy = 1000
bpy.context.object.data.shape = 'DISK'
bpy.context.object.data.size = 4
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.render.resolution_x = 180
scene.render.resolution_y = 320
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = sys.argv[sys.argv.index('--')+1]
bpy.ops.render.render(write_still=True)
