# the station

The homepage (`/`) is a 3D metro station drawn over the regular page. This folder makes its pictures; `static/station` shows them.

- `station.py`, `lib.py`: the model. Three places: `dead` (flooded), `live` (the same station, open) and `ride` (inside the train).
- `render.py`, `panos.py`: lights, camera spots, and a path-traced 360 from every spot. `_e` is standing there. `_m` is the same spot mirrored below the water, which is what the *other* station's water reflects.
- `patch.py`: a second pass with many more samples over the parts of each 360 people look at first.
- `masks.py`: where water is visible from each spot.
- `pack.py`: resizes everything to webp for the site.

To re-render (Python 3.13, about an hour and a half on 4 cores):

    pip install bpy numpy pillow
    ./run_all.sh
    python3 pack.py /tmp/final ../static/station

Then bump `station_version` in `config.toml` so browsers fetch the new files.

Moving a camera spot means changing it in both `render.py` (`NODES`) and `static/station/engine.js` (`S.NODES`).

The site part: `engine.js` draws, `sound.js` plays, `station.js` is walking around and what each object links to. Card text lives in `templates/station.html`.
`/?stationdebug&w=live&n=edge` starts at a given spot. `/?plain` is always the regular page.
