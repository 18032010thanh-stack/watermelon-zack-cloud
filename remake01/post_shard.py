"""Native author captions and flash, applied per shard with global frame numbers."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('engine/bounce/tools').resolve()))
import post
# Keep the hook away from faces, using the native outlined title renderer.
post.STYLES['title']['base']=.065
post.STYLES['title']['cap']=.035
post.STYLES['title']['fonts'] += [('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',None)]
post.captions(sys.argv[2],json.load(open(sys.argv[1])))
