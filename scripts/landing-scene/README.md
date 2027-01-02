# The home page's 3D street

Everything in the pictures is modelled here for VizinhoAlert; no outside footage or photos.

```bash
pip install "bpy==4.5.*"                     # Python 3.11
(cd backend && PYTHONPATH=. python ../scripts/landing-scene/textures.py /tmp/pics)
python scripts/landing-scene/scene.py cards /tmp/pics /tmp/cards 560 700 32
python scripts/landing-scene/scene.py walk /tmp/pics /tmp/wide 1280 720 18 49
python scripts/landing-scene/scene.py walk /tmp/pics /tmp/phone 576 1024 18 49
python scripts/landing-scene/scene.py walk /tmp/pics /tmp/wide-between 1280 720 18 97 39 2
python scripts/landing-scene/scene.py walk /tmp/pics /tmp/phone-between 576 1024 18 97 39 2
python scripts/landing-scene/pack.py /tmp/cards /tmp/wide /tmp/phone    # needs ffmpeg and Pillow
```

The walk has 97 pictures. Every second one in the first part is worked out by ffmpeg instead of rendered, to save time.
`pack.py` does that, saves everything as WebP in
`backend/app/web/static`, and prints where the sticker ends up. Put those numbers in `CODE_AT` in
`backend/app/web/landing.py` if the last picture changed. Allow about fifty minutes on four cores.
