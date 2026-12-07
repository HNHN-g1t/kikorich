"""Usage: python3 render.py scene.blend OUTDIR PCT SAMPLES frames
frames: '120-419' or '150,200,350' (global frame numbers; output named f_####.png)."""
import sys, os, time
import bpy

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]   # also works via blender -b -P render.py -- ...
blend, outdir, pct, spp, frames = ARGV[:5]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_percentage = int(pct)
sc.cycles.samples = int(spp)
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.render.threads_mode = 'AUTO'
os.makedirs(outdir, exist_ok=True)
if '-' in frames:
    a, b = map(int, frames.split('-'))
    fl = list(range(a, b + 1))
else:
    fl = [int(x) for x in frames.split(',')]
t0 = time.time()
for f in fl:
    out = os.path.join(outdir, f'f_{f:04d}.png')
    if os.path.exists(out) and os.environ.get('SKIP_EXISTING'):
        continue
    sc.frame_set(f)
    # camera markers: frame_set updates scene.camera from markers
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f'RENDERED {f} {time.time() - t0:.1f}s', flush=True)
