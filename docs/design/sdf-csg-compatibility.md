# SDF ↔ CSG Backend Compatibility

**Status:** current as of the T40 sweep (checked against the code, not from memory). This document
describes *where the two backends still differ*. It is not the authority on what is exclusive — [`CSG_ONLY_FEATURES` and
`SDF_ONLY_FEATURES` in `pybosl2/_backend.py`](../../pybosl2/_backend.py) are (SPEC PAR-3), and
`tests/test_backend_parity.py` fails if either list drifts from the implementations.

> An earlier version of this file listed `projection`, `bounding_box`, `distribute_on_path`,
> `inside`, `chain_hull`, `half_of`, `partition`, `round3d` and `offset3d` as gaps. All of them
> were implemented long before anyone re-read the file, and the stale list then misled a design
> review into repeating it. A design note that is not maintained is worse than none: check the
> code before trusting anything here.

## What the SDF backend has

3-D primitives, 2-D shapes (`PyShape2D`), paths and sweeps, joiners, exact booleans and
transforms, exact `bounds()` with no meshing, `bounding_box`, `inside`, `hull`, `chain_hull`,
`half_of`, `partition`, `round3d`/`offset3d`, `distribute_on_path`, `separate`, `to_csg`, and
`show()` (which meshes, as rendering must).

## Deliberately exclusive

| Feature | Backend | Why it cannot cross |
|---|---|---|
| attachment & anchoring (`attach`, `align`, `position`, `reorient`, the tag/diff system, edge and corner profiles) | CSG | Anchoring needs a shape's face and edge structure; a distance field does not retain one, so there is nothing to anchor to. |
| `projection`, `fill` | CSG | Both need a 2-D shadow of a solid, which is not derivable in closed form from a field. Meshing to answer them would hand a CSG shape back from an SDF one (SPEC B-5), so they refuse and name `.to_csg()`. |
| `round()`, `chamfer()` as methods that survive later transforms | SDF | CSG expresses these as constructor parameters, applied once at build time. |

## Real remaining gaps

1. **Distribution on 2-D SDF shapes.** `SdfSolid` has `_distribute` and the whole copier surface
   (`xcopies`, `ycopies`, `distribute_on_path`, …); `PyShape2D` has none of it, so a 2-D field
   cannot be laid out the way a 2-D CSG shape can.
2. **Two parts have no SDF form.** 49 of the 51 build on either backend (T14, T142, T153, T154).
   The two that refuse are both **lofts**: a field reads a loft pointwise by recovering which station a
   point belongs to and undoing that station's transform, which the library does for a twisted
   prism (station from `z`), a helical sweep (from `atan2`) and a tapered prism (from `z`, undoing
   a uniform scale). `BevelGear` and `WormGear` loft a ring that **is not a section**: each ring is
   `teeth` copies of a flat profile, one per tooth, each carried by its own transform, so a whole
   ring stands 44mm (bevel) or 34mm (worm) out of plane while one tooth's ring is planar to
   0.000000. No scalar station has level sets coinciding with such rings, so recovering a station
   does not recover a section — and a bevel gear's station *is* recoverable (the sphere about its
   analytic cone apex separates every section, gaps +0.20…+3.00mm over six argument sets), which
   is the eighth of T14's stated reasons not to survive being checked. Keying the interpolation on
   that sphere still misplaces the surface by a median 0.09mm and up to 0.55mm, where the rest of
   this backend agrees with its meshes to 1e-15. **T155 recorded the route that would close them
   as a question of cost — one loft per tooth, between planar sections, unioned — and T156 priced
   it and it is wrong in both directions**, which makes nine stated reasons in this campaign not
   to survive measurement, and the first of them ours. *Cheaper:* on the pitch cone's apex a ring
   is **one** fixed planar profile under `u·zrot(θ)`, matching the part's own transform chain to
   7e-15, with every tooth the first turned by `360/teeth` to exactly 0.0 — so the azimuth folds,
   one profile test serves every tooth, and `teeth` and `slices` both leave the cost (B-9).
   *Dearer:* a tooth's sections are planar but **not parallel** (1.36° on a bevel gear, 6.00° on a
   worm), so the station is not the pencil ratio between a slab's bounding planes. The gear *is* a
   flat-section blank — the `2·teeth`-gon of root-land endpoints, which share a height at every
   station, so `lofted_prism` builds it — unioned with `teeth` tilted-section lofts; but the two
   share a non-planar chord at every station and key it differently, so the union has a **crack**
   of 0.0005–0.08mm, reaching a p95 of 1.59mm on a 60° cone whose section planes stand 36.11°
   apart and meet 0.003mm from the slab's own surface. Three routes that would skip the station
   are closed by measurement too: the side faces stand 0.043–1.412mm out of plane (so a slab is no
   intersection of half-spaces), the sections are not scalings about one point (residual
   0.18–1.03mm), and a tooth section has exactly two reflex corners. Exactly, membership is one
   equation `n · zrot(−θ(u)) X = u·d` with `θ(u)` closed form from the law of cosines on the
   cutter circle — and **transcendental** in `u`, because `θ` sits inside a cosine. The spiral is
   the whole obstacle: `θ` swings 14.47° across the default gear's face width (T155, T156). *`Rail` was the third until T154, and it is the one refusal of the eleven whose
   reason was right: its side faces measure 0.4423 out of plane and its profile is reflex at the
   waist, so neither plane cuts nor eroding the profile's own field describes it. It needed the
   lofted prism with interpolated sections — `lofted_prism`, now a shared constructor — which is
   the only primitive this campaign has had to build.* The refusal is tracked rather than a silent CSG shape, which is what S-46a asks for
   (SPEC §12.2 item 2).
   *This entry said "all 53 build CSG directly" until T40, then "eleven parts, all needing a
   non-convex mesh" until T142 — which re-measured all eleven and found **seven** refusing for a
   reason that was false. It said **four** until T153, where `ThinningWall`'s reason went the same
   way: "a hand-written triangle list" described how it was written, not what it is. The wall is a
   trapezoidal prism with a pocket in each face; a pocket is bounded by planes, and both backends
   cut a plane exactly (`half_of`). It reproduces the 44-face polyhedron at a volume ratio of
   1.00000000 over five argument sets, with no new primitive. Both corrections are what the preamble above warns about: the figure had
   not been rerun, and the reason had not been re-measured.*
3. **0 options one backend takes and the other does not.** Parity is measured per option, not
   per shape (`tests/test_option_parity.py`), and a missing one is refused with the parameter
   named rather than dropped (B-9). The last two were `cuboid`/`cube`'s `teardrop`, which after
   T48 were at parity only by neither backend having it -- CSG raised
   `Bosl2NotImplementedError` and the SDF spelling had no such parameter. T63 built both.

   *They are not identical, and the difference is worth stating rather than smoothing over. The
   CSG rounded cuboid is a minkowski with a faceted sphere, so cutting at the exact requested
   lean leaves the facet straddling the clip plane partly exposed --* `teardrop=60` *measured
   **61.88 degrees**, over the ceiling it was asked to hold. The CSG side therefore snaps the
   lean down to a facet boundary and can be up to one facet stricter than asked; the SDF field
   is exact and needs no such step. Parity here means both respect the ceiling, not that both
   land on the same micron.*

   Down from 176 when the measurement was first taken. What closed them was almost never a
   distance field somebody had to invent: it was reading what the CSG backend actually does, which
   twice as often as not turned out to be "reduce it to something simple and then build that". *This entry said the cylinder family's `texture`/`tex_*`
   could not cross, "a textured field, not a mesh with a texture applied, so B-5 rules out the
   cheap route". That was wrong, and it was wrong the same day it was written: the CSG backend
   does not apply a texture to a mesh either — it reduces the texture to a grid of heights and
   then places vertices at it. The map is not a mesh, and there was nothing to convert. T41 built
   it (SPEC §12.2 item 12).*
4. **`pie_slice` bounds.** The SDF wedge stores the full disc's bounding box, so `bounds()`
   over-reports on the backend whose selling point is exact bounds.
   `tests/test_backend_parity.py::BOUNDS_NOT_YET_EXACT` pins it (SPEC PAR-5).

### Closed since this note was written

* **The attribute fallback no longer meshes silently.** `SdfSolid.__getattr__` now falls through
  only for names in `_MESH_OPERATIONS` — operations that genuinely consume or produce mesh
  topology (`linear_extrude`, `rotate_extrude`, `offset`, `roof`, `size`, `background`,
  `textmetrics`). Everything else raises `UnsupportedByBackendError` naming `.to_csg()` (T3).
  *This entry named `SdfSolid`, which was the whole of what T3 fixed, and read as the whole
  fallback. `SdfShape2D.__getattr__` went on answering every miss with
  `getattr(self.extrude(0.01).mesh(), name)` — so `circle2d(5).projection()` returned a raw
  `PyOpenSCAD` and `copy.copy` of a 2-D field raised `RecursionError`, both measured in the real
  app. It refuses now, and nothing wanted the thin extrusion: the suite passed unchanged
  (T137).*
* **Colour rides the field.** SDF shapes carry colour as metadata, so `Shape` declares it for both
  backends (SPEC C-19).
* **The directional moves are native**, not meshed: `up`/`down`/`left`/`right`/`back`/`fwd`/`move`
  are implemented on the field.
* **2-D `text()` builds on the SDF backend**, and it is the one entry in this list that closed by
  reaching *across* rather than by reducing the feature to something a field can express. A glyph
  is a curve the font supplies, so neither backend derives it: `text2d` reads PythonSCAD's native
  `text()` contour rings and assembles them into a field with `region2d`. That makes it the only
  SDF **constructor** that needs the CSG runtime — the backend's other two reaches into
  `pythonscad` are the mesh door and the render-time bake, both on the way out — and the
  consequences are specified in SPEC B-10 rather than left here: the two backends agree on text
  exactly rather than up to tessellation, an unknown font name substitutes silently instead of
  raising, and `use_backend("sdf")` is not a way to build text without `pythonscad`. A ratchet
  holds the list of reaches to those three (`tests/test_fonts_come_from_the_host.py`), because a
  second constructor that needed the other backend's runtime would be a backend that is no longer
  independent of it (T144).
* **3-D `text3d` followed it through the same door** — and the door is why the ratchet above still
  reads three. The SDF `text3d` extrudes what `text2d` returns, so it reaches the font engine
  *through* the one constructor that is allowed to, and touches `native()` nowhere itself. It is a
  façade constructor now (`pybosl2.solid.text3d`), which is the part that needed deciding rather
  than writing: `pybosl2.solid` is by design the primitives **both** backends expose, so T53
  recorded that `text3d` could not go there, and T144 recorded that the reason had become the
  façade clause alone once the field could read a glyph. What it bought is composition — a plate
  engraved with `plate - text3d(...)` inside `use_backend("sdf")` is one field, where the only
  previous answer was a refusal, and `Region.debug_region(vertices=True)` and
  `Path2D.debug_polygon(vertices=True)` label their vertices on either backend instead of refusing
  on one (T145).
* **`path_text` followed them, and this is the entry where the ratchet above stops reading three.**
  The letters' *placement* needed no backend at all — cutting a path at each glyph's running
  centre and completing a frame from the tangent and the normal is arithmetic about a path, so it
  is one shared helper both constructors call (`pybosl2._helpers.plan_path_text`) and the SDF
  constructor is thirteen lines on top of it. What did need the engine again is the **letter
  widths**: an advance width includes the side bearings, so `"I"` at size 8 advances 2.900 and inks
  1.233 and a space advances 3.700 and inks nothing, and no layout can be derived from the outlines
  `text2d` already returns. `letter_advances` sits beside `text2d` for that, with the same
  `shared=True` error, and B-10's claim became a claim about a *module* rather than a function:
  every reach into the font engine is in `pybosl2/sdf/shapes2d.py`, declared, and exactly one of
  them returns geometry. Four reaches now, two of them still the way *out* (T146).

## Adding a feature to one backend

Per SPEC PAR-2 and PLAN B-P1: implement it on both, or raise `UnsupportedByBackendError` **and**
add it to the exclusive list with its reason. "CSG only for now" is a tracked decision, never a
silent omission — and when it becomes implementable, remove the entry rather than leaving it as an
excuse.
