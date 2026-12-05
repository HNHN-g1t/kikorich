#!/bin/bash
# Full low-res preview: every scene, global frame numbering, resumable.
OUT=/home/user/kikorich/render/preview
export SKIP_EXISTING=1
cd /home/user/kikorich/scripts
python3 render.py ../blender/s01_s02.blend $OUT 25 16 0-419
python3 render.py ../blender/s03.blend $OUT 25 16 420-629
python3 render.py ../blender/s04.blend $OUT 25 16 630-899
python3 render.py ../blender/s05.blend $OUT 25 16 900-1304
python3 render.py ../blender/s06.blend $OUT 25 16 1305-1499
python3 render.py ../blender/s07.blend $OUT 25 16 1500-1799
echo ALL_DONE
