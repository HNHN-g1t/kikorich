import bpy,time
bpy.ops.wm.read_factory_settings(use_empty=False)
s=bpy.context.scene
s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.device='CPU'
s.render.resolution_x=360; s.render.resolution_y=640
s.render.filepath='/tmp/claude-0/s/848311852463/scratchpad/t_cycles.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('CYCLES_OK',round(time.time()-t,2))
