# the station

`/station/` is a 3D metro station you can walk around. It is not linked from the rest of the site. This folder makes its pictures; `static/station` shows them.

- `station.py`, `lib.py`: the model. Three places: `dead` (flooded), `live` (the same station, open) and `ride` (inside the train).
- `render.py`, `panos.py`: lights, camera spots, and a path-traced 360 from every spot. `_e` is standing there. `_m` is the same spot mirrored below the water, which is what the *other* station's water reflects.
- `patch.py`: a second pass with many more samples over the parts of each 360 people look at first.
- `masks.py`: where water is visible from each spot.
- `train.py`: the moving train. A train going by looks the same as you walking past a parked one, so it photographs the parked train alone from points along the platform (`cap_*`, and `mir_*` from under the water), plus what it was hiding (`away_*`). The browser plays those back on a simple shell (`train.geo`).
- `detail.py`: the view you arrive at in each spot, at twice the density, for sharp screens (`*_d`).
- `pack.py`: grades the raw light (`.npy`) and writes webp. Change the look here, no re-render needed.

To re-render (Python 3.13, about three hours on 4 cores):

    pip install bpy numpy pillow
    ./run_all.sh      # 360s and water masks -> /tmp/final
    ./run_train.sh    # train and close-ups  -> /tmp/final2
    python3 pack.py /tmp/final /tmp/final2 ../static/station

Then bump `station_version` in `config.toml` so browsers fetch the new files.

Moving a camera spot means changing it in both `render.py` (`NODES`) and `static/station/engine.js` (`S.NODES`).

The site part: `engine.js` draws, `sound.js` plays, `station.js` is walking around and what each object links to. Card text lives in `templates/station_page.html`.
`/station/?stationdebug&w=live&n=edge` starts at a given spot.
The train's timetable (`DUR`), the boards and what it does to the water and wind are in `station.js`. In the console, `STN.setLeg("in")` with `?stationdebug` brings it in now.
