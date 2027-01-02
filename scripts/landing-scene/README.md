# The home page's 3D street

Everything in the pictures is modelled here for VizinhoAlert; no outside footage or photos.

```bash
pip install "bpy==4.5.*" "pillow>=11.3"      # Python 3.11
(cd backend && PYTHONPATH=. python ../scripts/landing-scene/textures.py /tmp/pics)
S="python scripts/landing-scene/scene.py"
$S cards /tmp/pics /tmp/cards 560 700 32
for size in "wide 1280 720" "phone 576 1024"; do set -- $size
  $S walk  /tmp/pics /tmp/$1 $2 $3 18 97 0 2        # every second step
  $S walk  /tmp/pics /tmp/$1 $2 $3 18 97 61 2       # and the ones between, close to the car
  $S track /tmp/pics /tmp/$1 $2 $3 1
done
python scripts/landing-scene/pack.py /tmp/cards /tmp/wide /tmp/phone
```

`pack.py` puts each walk in one file, `backend/app/web/static/walk/*.bin`, with the pictures in an order that lets the
walk start after the first few. `track` says where the sticker is in every picture, which the page uses to move
smoothly between them. Allow about 45 minutes on four cores.
