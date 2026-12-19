# Changelog

What has changed, release by release. The **Unreleased** section is kept current as work lands,
so tagging a release means moving a section heading rather than reconstructing the history from
`git log`: [TASKS.md](TASKS.md) holds the full record of each task and
[SPEC.md §12](SPEC.md) the narrative, and this file is the short version for somebody upgrading.

Versions follow [semantic versioning](https://semver.org/) loosely — this is a 0.x library, and a
minor bump is the signal that **rendered geometry has changed**, not that an API was removed.

## Unreleased

**This changeset changes rendered geometry**: every rim treatment on a *tapered* cylinder, every
`squircle()` with a squareness above 0, a `flat.square` with a rounding or a chamfer on the SDF
backend, a `flat.circle` fitted to `points=` or a `corner=` on the SDF backend, any
`ellipse(uniform=True)`, every `ellipse(circumscribe=True)`, every `regular_ngon(chamfer=)`, and **any 2-D shape built with an
`anchor=` other than `CENTER`** — the last two are worth reading about below before you upgrade a
model that positions flat shapes, and the anchor change reaches `ring`, `reuleaux_polygon`,
`teardrop2d`, `squircle` and `cross` as well as the nine shapes on the façade. An n-gon chamfer
that used to build a self-intersecting outline, a `rect(atype=)` or `squircle(atype=)` outside its
own vocabulary, a `cross(arm_width=)` wider than its own `size`, and an `ellipse(uniform=True,
circumscribe=True)` at a side count with no solution, now raise. Read "Output
changes" before upgrading a model that uses one.

**Two signatures changed without changing any geometry:** `size` on the six text constructors
defaults to `None` instead of `10`, so that `em=` can be told apart from a `size` left out, and
`text3d(height=)` does the same so that `thickness=` can. A call that gives neither still builds
exactly what it built; only `inspect.signature(...)` differs.

### Output changes

- **`Mask2D.cove(flat_top=True)` on an obtuse edge did the opposite of its job, and the profile
  has changed.** `flat_top` exists so that masks on edges of different angle can meet at one
  height; it was turning the excess skirt horizontal and leaving the scoop alone, so the "flat
  top" ran at `radius * sin(mask_angle)` while the profile's own arc crested at `radius` -- 29%
  higher on a 135-degree edge, 83% higher on a 170-degree one. A mask whose highest point is in
  the middle of its arc is exactly what the option is for. It now builds what BOSL2 builds: the
  scoop becomes the 90-degree arc from the top of the vertex-centred circle, and a straight run
  carries the profile from the second face out to meet it, so the mask is at full height at its
  end. The area removed goes from the sector `pi r^2 a / 360` to `pi r^2 / 4 + r^2 |cot a| / 2` --
  29.45 to 32.14 on a 135-degree edge, 37.09 to 90.53 on a 170-degree one. **If you cut an obtuse
  edge with a flat-topped cove, the cut is deeper and genuinely flat on top.** Acute edges and
  right angles are unchanged vertex for vertex, as is every cove without `flat_top`.

- **`regular_ngon(chamfer=)` built a self-crossing outline, on the CSG backend.** Each corner's two
  chamfer points were emitted in the opposite order to the traversal, which tied every corner into
  a bowtie: a hexagon of radius 10 chamfered by 1 enclosed **149.52mm²** where the shape is 241.51
  — more than a third of it missing. The point *set* was right, so the bounding box was right, the
  convex hull was right, and the field sampled on those points agreed to 1.3e-06; nothing was
  reading the order. `pentagon`/`hexagon`/`octagon` and the 3-D prisms built from them are affected
  too. A chamfered n-gon is now the shape it looks like.

- **Where a 2-D `anchor=` lands has changed, on both backends.** BOSL2 does not anchor a flat shape
  to its bounding box: it attaches a geometry — the ideal curve for a circle or ellipse, the box
  (with a slanted side interpolated) for a rect, square or trapezoid, the outline with a hull or
  ray rule for a polygon — and reads the anchor off that. Each backend had its own approximation of
  this, and they were up to **21mm apart**; the field backend answered every anchor off its box,
  which for six of the nine `pybosl2.flat` constructors is a point *off the shape* — 11.18mm
  outside a 5-pointed star at a corner anchor, 4.14mm outside a circle. Both backends now read one
  implementation of BOSL2's own rules, and agree to within the OpenSCAD dump's own printing
  precision at every anchor of every flat shape. **If you positioned a 2-D shape with anything
  other than `anchor=CENTER`, it will move.** The specific corrections:

  - `flat.polygon(anchor=)` was handed the anchor's direction *vector* where millimetres were
    wanted, so `anchor=RIGHT` moved the outline 1mm to the right instead of bringing its
    right-hand extreme to the origin.
  - A hull anchor with several outline points tied for extreme took whichever one it reached first
    instead of the midpoint of them, so `regular_ngon(sides=6, anchor=BACK)` slid **5mm sideways**
    — the rule the 3-D anchor has always had.
  - `flat.circle(anchor=)` on the CSG backend anchored to the *tessellation*, moving a radius-10
    circle 1.045mm sideways at `anchor=FRONT` and by a different amount at a different facet count.
    It is closed form over the ideal curve now, as BOSL2's is.
  - `flat.trapezoid(anchor=)` anchored to the hull on CSG and the box on the field; BOSL2
    interpolates the X anchor at the anchor's own height, so `RIGHT` is the midpoint of the slanted
    side (7.5 on a 20/10 trapezoid, not the base corner's 10).
  - `flat.regular_ngon(anchor=)` casts a ray from the centre, which is what BOSL2 does, rather than
    taking the extreme vertex.

- **`rect(atype=PERIM)` differs from `atype=BOX` at the corner anchors, and only there.** It used
  to differ at the *edge* anchors too — a 20x10 rect rounded by 2 and anchored `LEFT` came back 2mm
  off centre — which was recorded as what `PERIM` means. It was a missing tie-break in the hull
  anchor: a straight edge is at the box face whichever anchor type is asked for. A corner anchor
  moves onto the middle of the corner's arc or chamfer, `r − r/√2` in on each axis, which is
  BOSL2's rule.

- **`ring`, `reuleaux_polygon`, `teardrop2d` and `squircle` anchor where BOSL2 anchors them.** All
  four took the extreme point of their outline in the anchor's direction, which is BOSL2's rule for
  none of them: `reuleaux_polygon` and `teardrop2d` are `extent=false` (the ray from the centre),
  `ring` is `extent=false` over its region, and `squircle` anchors to its bounding box. The
  practical difference is that an extreme-point anchor need not sit on the line the anchor points
  along, so asking for one moved the shape **sideways** — 5.0mm for a Reuleaux triangle of radius
  10 at `anchor=FRONT`, and by a different amount at a different facet count. The gaps closed:
  5.0586mm for `reuleaux_polygon(sides=3, radius=10)`, 5.0mm for `teardrop2d(radius=10)` at
  `BACK_LEFT`, 4.1421mm at every corner anchor of `ring(radius1=10, radius2=6)` — where the box
  corner was out past the curve, the same arithmetic that was wrong for a box-anchored circle — and
  2.0711mm at every corner of `squircle(size=20)`. The four edge anchors were already right for all
  four shapes. `ring`'s anchor also no longer moves when its facet count does.

- **`cross(anchor=)` lands on the cross instead of on its bounding box.** A cross is concave, so
  the box corner is out in a notch: `cross(size=30, anchor=BACK_RIGHT)` used to put the origin
  **10 mm** clear of the shape. BOSL2 has no `cross` to follow — its only one is an example in
  `WRITING_DOCS.md` with no `attachable()` at all, which is where this constructor's
  arms-at-a-third default comes from — so all three rules were measured and the one that lands on
  the shape at every anchor and every arm width was made the default: a ray from the centre, which
  puts `BACK_RIGHT` on the inner corner at (5, 5). The four edge anchors are unchanged; only the
  four corner anchors move. **The old behaviour is one keyword away**, `cross(atype=BOX)`, and
  `atype=HULL` is there too. `center=` is unaffected — it is a bounding-box alignment and is
  computed as one now rather than being routed through the anchor.

- **`cross(arm_width=)` wider than `size` on the same axis now raises.** That is a plus with
  overhanging arms rather than a cross, its outline is self-crossing, and it used to build in
  silence. An arm exactly as wide as the size is still legal — that is a rectangle.

- **`squircle(atype=)` exists.** BOSL2 gives a squircle the same two anchor types a rounded `rect`
  has, `"box"` and `"perim"`, and defaults to `"box"`; this port had neither the parameter nor the
  default, so BOSL2's own behaviour was unreachable rather than merely unimplemented. The two
  values are the same point at the four edge anchors, where a squircle touches its bounding box,
  and 2.0711mm apart at the corners on `squircle(size=20)`. A value from the other `atype`
  vocabulary (`"hull"`, `"intersect"`) raises, as it does for `rect`.

- **`flat.square(rounding=)`, `flat.square(chamfer=)` and `flat.square(center=False)` now do
  something on the SDF backend.** All three were declared, documented and dropped: on
  `use_backend("sdf")`, `square(size=20, rounding=4)` built a field identical to the untreated
  square at every sampled point, while the same call on the CSG backend cut the corner back to
  (10, −6), and `center=False` left the square centred where CSG translated it to span 0..20. If
  you were building squares on the field backend with either treatment you were getting sharp
  corners — silently, since nothing was raised. The rounded and chamfered fields now land on the
  CSG outline to better than 1e-12mm. `square(size=20, rounding=2)` was the façade's own rendered
  docstring example (SPEC B-9).

- **`flat.circle(points=)` and `flat.circle(corner=)` fit a circle on the SDF backend instead of
  ignoring the request.** Both came back as a unit circle at the origin: the circumcircle through
  three points, and the circle of a given radius tangent to both legs of a corner, were computed
  only on the CSG path. Neither needed anything new — the arithmetic was already in
  `pybosl2._helpers` — and both are now exact on the field (zero at all three given points; 8.9e-16
  at both tangent points).

- **`ellipse(uniform=True)` gives the polygon equal-length edges, on the backend that has edges.**
  It was accepted and ignored, and the constructor's own docstring said so. BOSL2's iterative
  refinement is ported, so the approximating polygon's segments are now equal to within 1e-9
  instead of being evenly spaced by angle — a visible difference on a non-circular ellipse at a low
  facet count. Passing `uniform=True` together with `circumscribe=True` raised for one changeset
  and now builds -- see the bullet below for why that refusal was wrong.

- **`ellipse(uniform=True, circumscribe=True)` builds the polygon it was refusing.** The refusal's
  reason -- that BOSL2 reaches the equal-sided *circumscribed* polygon with a root-find whose
  solution does not exist at every side count -- is true of the construction and false of almost
  every call, because BOSL2 *chooses* the side count so that the solution exists: where no `fn`
  names one it rounds up to a multiple of four, or to 4k+2 for a realigned non-circular ellipse.
  Eleven of twelve measured (radius, realign) pairs have an answer at the count BOSL2 picks, so the
  refusal was turning away calls that had one. Both of BOSL2's marching solvers are ported; the
  side counts that genuinely have no solution now raise a `ValueError` naming the two ways out
  (change the count, or change the alignment) rather than reporting the feature unbuilt.

- **`ellipse(circumscribe=True)` is realigned by default, which moves its outline by half a
  segment.** BOSL2's `realign` does not default to `False` -- it defaults to `circum && !uniform`,
  because that half-step turn is what puts the polygon's *edge midpoints* on the axes rather than
  its vertices, so the polygon touches the ideal ellipse exactly where you asked for the radius.
  `ellipse(radius=10, circumscribe=True)` reached **10.0551mm** along +X and now reaches exactly
  10.0; every vertex moves, by up to **2.0832mm** for `radius=[20, 8]`. Pass `realign=False` for
  the old placement -- the parameter is a tri-state now, and `None` means BOSL2's rule.

- **`rect(atype=)` rejects a value it has no meaning for on both backends.** `atype="hull"` —
  `ellipse`'s vocabulary, not `rect`'s — and `atype="nonsense"` built a box-anchored rectangle in
  silence on the SDF backend, while the CSG one had always named the two legal values. Unknown
  values raise on both now.

- **An n-gon's chamfer is refused above the size where its own faces cross.** `regular_ngon` and
  the `pentagon`/`hexagon`/`octagon` spellings guarded both corner treatments with one limit, which
  is the *rounding*'s: its arcs meet exactly when the inset reaches the radius. A chamfer runs out
  of room far sooner — its face has to stay inside its own half-step — so everything between the
  two limits built a **self-intersecting outline** and extruded it without a word. The gap is wide:
  on a 12-gon of radius 10 the old guard allowed 9.66 against a real limit of 0.668, a factor of
  14; on an octagon of radius 12 it allowed 11.09 against 1.736. If you were passing a chamfer in
  that range you were getting a crossed polygon, not the shape you asked for, and the call now
  raises with the limit named. Smaller chamfers are unaffected and build exactly as before.


- **The SDF backend refuses a resolution that cannot carry the shape, instead of meshing it to
  nothing.** `res` is samples per millimetre — `frep()` hands it to libfive as
  `min_feature = 1/res`, so **higher is finer** and the default `res=10` resolves features down to
  0.1mm. A shape thinner than two of those cells was not meshed coarsely, it was *lost*: a 0.05mm
  cube at the default came back empty, and an empty viewport or an empty STL is indistinguishable
  from a modelling mistake. It now raises, naming the measurements, the cell size and the
  resolution that would work (`res=40`, for that cube). `res` is also validated where it is
  accepted: `res=0` built a shape and handed libfive `1/0`, and `res=-4`, `res=nan` and `res="10"`
  all built shapes too. And a field that meshes to nothing — `plate - plate`, or features below
  the grid — says so at the readback rather than exporting an empty file. If you were passing
  `res` as a *pitch* (`res=0.1` reading as 0.1mm, which PythonSCAD's own `frep` example invites),
  the refusal now says which way round it is. Nothing changes for a shape the resolution already
  carried, and the CSG backend is untouched (SPEC E-8, R-8).

- **An empty mesh now says which failure it was.** The refusal used to offer two possibilities --
  an empty field, or features finer than the grid -- and ask you to re-mesh to tell them apart. It
  probes the field instead: finding material proves the field is not empty, so the message names
  the resolution as the cause and gives the point where the material is. Where the probe finds
  nothing it says the field is empty "or very nearly so", because sampling proves presence and
  never absence.

- **And a hole or a lug below the grid is refused too, which measuring the result cannot reveal.**
  A 0.04mm cutter taken out of a 50mm plate leaves a 50mm plate: the extent check passes, the mesh
  is not empty, and the hole is simply missing. The booleans now record the smallest operand they
  were handed, and meshing refuses on it -- naming the cutter or the union term, its size, and the
  `res` that would carry it. It survives `rotate`/`translate`/`mirror`, composes through nested
  booleans, and **scales**: `(plate - tiny).scale(100)` is a 4mm hole and meshes, because `res` is
  fixed at construction and the final shape is what gets sampled.

- **An imported SVG now measures what its file says.** `svgelements` applies the viewBox →
  viewport transform before handing back a point, so a drawing that declares a physical size came
  back scaled: an Inkscape A4 page of `width="210mm" viewBox="0 0 210 297"` read **718 × 1047** for
  190 × 277 of drawing, a 2-unit stroke 16 long measured **7.56 × 60.47**, and the same circle at
  `fs=2` sampled **97** points against **29** in an identical file with no declared size — so the
  resolution arguments meant different things in different files. All three are fixed together,
  because they are the same transform. A file whose root declares no size and whose viewBox starts
  at the origin has an identity transform and is **unchanged**, which covers every drawing this
  library was already reading correctly. If you were correcting for the old scaling by hand, drop
  the correction.

- **`Region.from_svg()` clipped away most or all of any drawing with a real page size.** The
  viewBox clip was built from the attribute's own numbers while the outlines arrive in viewport
  coordinates, so the two only agreed for a file whose box starts at the origin and declares no
  physical size. A file with `width="20mm"` kept **7%** of its drawing -- the lower-left corner,
  scaled by 96/25.4 and clipped as though it were not -- and a file whose viewBox starts anywhere
  but the origin came back **empty**. Between them that is most of what Inkscape, Illustrator and
  OpenSCAD write. The clip is the resolved viewport now, so those files import whole; a drawing
  that was already inside its own viewport is unaffected, and `clip_to_viewbox=False` is
  unchanged. Found by exporting an SVG from this library and reading it back.

- **`squircle()` was missing a third of its area, and could not be exported.** The path ran
  through the centre of the squircle on all four axes instead of reaching its extremes, so the
  shape was a four-petalled pinwheel rather than a rounded square, and the mesh it extruded to was
  not closed — `squircle(30, squareness=0.6).linear_extrude(2).export("out.stl")` raised
  `export(): the mesh is not watertight -- 24 edge(s) are not shared by exactly two faces`. This
  affected **every** squareness above 0 at **every** resolution; `squareness=0`, a plain circle,
  was correct. Measured on the spec-sheet part, the volume goes **1,128.72 → 1,701.51** and the
  bounding box **29.866 × 29.866 → 30 × 30**, with the extremes now exactly on the box. The cause
  was BOSL2's radius expression ported literally: its `sin(2*angle) > 0` guard is exact in
  OpenSCAD, whose degree trig returns exactly 0 on the axes, and misses in Python by 1.2e-16 —
  after which `1-sqrt(1-s2a*s2a)` cancels to exactly 0.0 and the radius comes back as **zero**.
  Rewriting the expression as `sqrt(2)/sqrt(1 + sqrt(1-x*x))`, the same function by an identity,
  removes the division and the guard together. Any model built around the old shape's size will
  change; anything that measured it will now agree with its nominal size. (At `squareness=1` the
  result is a square to 1e-8 rather than exactly — a square-root singularity in the
  parametrisation, measured and recorded, worth 3e-7 mm on a 30mm shape.)

- **The 2-D `hull()` of shapes growing by *different* radii is now exact.** The last release note
  below describes the hull being computed from each shape's extreme-point claim; where the radii
  differed it sampled 64 support directions and returned an inscribed polygon. It is now the true
  hull — the discs' common outer tangent segments joined by arcs of each radius — so
  `circle(5).hull(square(6))` and `circle(5).hull(circle(3).translate([20, 0]))` gain the material
  the faceting was losing (areas 193.365 → 193.625 and 213.862 → 214.224, both against a hand
  derivation of 214.2077 for the second). **`hull()` no longer takes `directions=`**: there is
  nothing left to approximate, and a resolution argument on an exact construction is a promise it
  cannot keep. Equal-radius hulls are unchanged — that branch was already exact. A hull can also
  now be hulled again, because it records its own extreme discs.

- **`flat`/2-D `hull()` on the SDF backend never returned a hull.** `circle2d(5).hull(other)`
  handed back **the receiver**, with every other operand silently discarded, or raised
  `hull(): a child shape meshed to nothing` — depending on how far the old chain got. It extruded
  each operand to a 0.01mm slab (which meshes to nothing at `res=10`), hulled the slabs in 3-D,
  meshed that, crossed to CSG, projected back and read `.paths` off the projection — an attribute
  a `CsgShape2D` does not have, so the success branch was unreachable at any thickness. It is
  computed from each shape's own extreme-point claim now: exact when every operand grows by the
  same radius (so `hull(circle().translate(), circle().translate())` has genuine arcs), and
  faceted over `directions=64` when the radii differ, matching what the CSG backend builds. By
  area it agrees with the CSG hull to within 2.7%, always on the larger side because CSG facets
  its circles, and exactly for polygons. It needs no mesher at all, where the old route needed one
  twice. A shape with no usable claim — a boolean, an `outline`, a shrunk shape, a rectangle
  rounded by unequal radii — is refused by name with the `.to_csg()` route rather than
  approximated, because a libfive field cannot be asked for its own boundary points.

- **A rim fillet or chamfer on a tapered cylinder was in the wrong place, on both backends.** The
  fillet's centre sat at `radius - amount` from the axis, which is only the corner's incentre when
  the wall is vertical; BOSL2 fits it tangent to *both* legs of the corner. On a 10-to-4 cone with
  a 3mm rounding the fillet was over a millimetre out. The same measurement found a chamfer
  measured as the cut's hypotenuse rather than along the side face, and `from_end=` therefore
  taking a different length from the one BOSL2 gives it. `cyl`, `cylinder`, `xcyl`, `ycyl`,
  `zcyl`, `tube` and `regular_prism` are all affected where the ends differ in radius; a straight
  wall is unchanged, to 2e-15 over 44 profiles.

  This was found by transcribing BOSL2's own `_cyl_path()` into the suite
  (`tests/bosl2_cyl_path.py`) and comparing against it. Every cross-backend instrument this
  project had compares the two backends *against each other*, and none of them can see a rim they
  both get wrong — which is what had happened, twice refined.

- **`bounds()` over-claimed on a treated taper.** Once the fillet moved to the incentre the
  declared box no longer matched the solid: a 10-to-4 cone with a 2mm rounding reaches 9.31mm and
  the box said 10.0, and a 20-to-2 cone with a 1mm rounding was 1.245mm out, against the 0.35mm
  the project's own test allows. Both backends disagreed by the same amount.

- **`grid_copies(stagger=)` refused two of `StaggerMode`'s three values.** `StaggerMode.NONE` and
  `StaggerMode.STANDARD` both raised, as did the strings `"none"` and `"standard"`, while the
  booleans they are named for worked. All seven spellings work now.

### Documentation

- **New page: [BOSL2 argument coverage](https://pybosl2.org/bosl2_arguments.html).** The coverage
  table answers the parity question one upstream *file* at a time, and an argument is invisible at
  that granularity — twice in a row, an argument turned out to be where the gap was, and both were
  found by reading the `.scad` source by hand. The new page is that reading, mechanised: every
  argument BOSL2's own `module` and `function` headers declare, against the pybosl2 callable of the
  same name, with the 53 renames (`r`/`radius`, `cap_h`/`cap_height`, `except`/`except_edges`)
  listed separately from the gaps so a spelled-out name is not counted as a missing feature. Of
  the 2527 arguments on the 252 upstream names that exist here, **1603 can be given**; 90 of the
  rest are read and noted, and 834 are measured and not yet read.

- **`masks.scad` is the third upstream file triaged argument by argument**, and the first read
  because the scan pointed at it rather than because something was being ported: 52 of its
  arguments left the unread upper bound and 36 stayed as recorded gaps with a note each. The
  reading corrected the page's own rename table twice — `except` is `except_corners` as well as
  `except_edges`, and `mask2d_chamfer`'s `x`/`y`/`w` are this port's `width`/`height` — both in the
  direction that reports a rename as a gap rather than the other way round.

- **BOSL2 is pinned to v2.0.791 (`8158a705`), up from v2.0.751.** The old pin was forty releases
  back and behind the source the last task was read against: at `df336a2c`, `text3d` declares no
  `em` at all, so a scan against it would have reported an argument that had just been built as
  one upstream does not have. Same 56 files; 1573 → 2146 upstream callables.

- **The dev docs now say DEV, and the released docs say which version they are.** The two builds
  come from one source -- `docs.yml` publishes `main` under `/dev/` and `release-docs.yml`
  publishes a tagged build at the site root -- and nothing on the page distinguished them. The
  marker *existed* and had never rendered: `docs/_templates/sidebar_header.html` carried a version
  line and a JS banner keyed on `/dev/` in the URL, and it was dead twice over, because
  `templates_path` was empty and a template cannot read a `conf.py` global in any case. The string
  `version-banner` appeared in **0 of the 156 built pages**. A `base.html` override of the theme's
  `announce` block carries the banner now -- 156 of 156 -- and the header strip reads
  `pybosl2 0.8.0` on a release and `pybosl2 DEV` otherwise. The channel defaults to *dev*, so only
  `release-docs.yml`, which builds from a tag, can claim to be a release.

- **The coloured examples render in colour.** The STL viewer has read per-facet colour since the
  colour export went in, and the examples were still grey, because the cached-mesh key decides
  whether a snippet sets a colour by looking for `.color(` or `color_this(` in its source -- while
  `hsv`, `hsl`, `recolor`, `highlight`, `ghost` and `rainbow` colour a shape just as much. Both
  examples on the colour page use `hsv()` and `rainbow()`, so their keys never changed, the grey
  meshes cached before the colour export were still on disk, and the committed cache shipped them:
  **7 of 690 meshes carried a colour.** The spellings are read off
  :class:`~pybosl2.color.Colorable` now, so a colour method added later counts by existing.

### Removed

- **`Mask2D.tear(maxgap=)`**, a parameter that never did anything. It was documented "unused, kept
  for compatibility", discarded in the body with `_ = maxgap`, and the name appears **nowhere** in
  BOSL2 — so there was nothing to be compatible with. It was the *second* positional parameter, so
  a call that passed it positionally now sets `angle` instead; passing it by keyword raises.

### New features

- **An edge-rounding cutter can now be told where to stop.** `rounding_edge_mask` -- and `fillet`,
  which forwards to it -- take `rounding`, `rounding1`, `rounding2`, `chamfer`, `chamfer1` and
  `chamfer2`, which treat the cutter's own two ends. Before this the cut ran at full depth into
  whatever face the edge terminated at and left a step there; an end treatment bends the rounded
  face towards the cutter's axis over the last `rounding` of its length, so the cut runs *out* as
  it reaches the terminating face and the edge rounding blends into a rounding of the end face's
  own edge. That is what lets a masked edge meet a `cuboid(rounding=)` or a `mask2d_roundover`
  applied with `edge_profile`, the case BOSL2's own last example is about. One argument sets both
  ends and a numbered one overrides a single end; an end takes a rounding or a chamfer, never
  both.

  Two notes on using it. Treating an end makes the cutter run `excess` past that end's own plane,
  because the cut has to keep clearing the terminating face where the rounding has pulled the
  cutting face away from it -- an untreated end still stops square at `length/2`, so the anchor
  box does not move. And a treated cutter is built as a mesh rather than as an extrusion, which
  makes that form CSG-only: the SDF backend refuses it by name, with the reason, and still builds
  the plain cutter. **Cutters with square ends are unchanged**, down to the last digit.


- **The cove mask can be sized by height, bulged off its own circle, and squared off to a
  quarter round -- and its `flat_top` now works on an obtuse edge.** `Mask2D.cove` took a radius or
  a diameter. It now also takes `height`, and the two options that change the arc itself:

  - **`bulge`** draws the scoop through the middle of its own chord, pushed that far away from the
    corner, instead of along the circle -- a different curve rather than a different measure of
    the same one. Its zero is the sagitta: at `radius * (1 - cos(mask_angle / 2))` the three
    points are back on the vertex-centred circle and the scoop *is* the circular cove, which is
    also the only bulge that meets both faces squarely. Below that it flattens towards the
    straight chamfer between the same two contacts; above, it deepens.
  - **`quarter_round`** draws a quarter circle of the given radius whatever the edge angle, so the
    mask stands exactly one radius tall on every edge with no height calculation. It turns
    `flat_top` on by itself, as BOSL2 does.

  `height` is the mask's height excluding inset and excess, and is the measure that makes coves on
  edges of *different* angle meet at the same level -- a prismoid's top is the case for it. Exactly
  one of `radius`, `diameter` and `height` may be given. The radius follows from the height through
  the relation upstream writes as four branches: `radius = height` where the scoop crests in the
  vertical, and `radius = height / sin(mask_angle)` otherwise. Either way the finished mask's
  highest point is `inset.y + height`, at every angle and in every form.

  `flat_top` now defaults to `None`, meaning "follow `quarter_round`", as upstream does; `True`
  and `False` mean what they meant. On an **obtuse** edge it also does more than it did -- see
  *Output changes*.

- **The roundover mask can be sized four ways, clipped for printing, and squared off to one
  height.** `Mask2D.roundover` took a radius or a diameter. It now also takes `height` — the reach
  above the face it cuts, which is the measure that makes roundings on edges of *different* angle
  meet at the same level — along with `cut` and `joint`, two more measures of the same circle, and
  the two options that change the arc itself:

  - **`clip_angle`** cuts the shallow bottom off the arc where the circle's own tangent leans that
    far from vertical and slides what is left down onto the face, which caps the overhang under a
    bottom rounding. Allowed from just above `mask_angle - 90` up to 90, which is the whole arc.
  - **`quarter_round`** draws a quarter circle of the given radius whatever the edge angle, so the
    mask stands exactly one radius tall on every edge of a solid with no height calculation. It
    turns `flat_top` on by itself, as BOSL2 does.

  `radius`, `cut` and `joint` are three measures of one circle, so exactly one may be given.
  `height` is the exception: it may be given **with** the radius, and the two then fix `clip_angle`
  through the one relation the whole resolution rests on,
  `height = radius * (cos(mask_angle) + sin(clip_angle))`. Any two of the three determine the
  third; all three raise.

  Existing profiles are unchanged vertex for vertex, at every mask angle. `flat_top` now defaults
  to `None`, meaning "follow `quarter_round`", as upstream does; `True` and `False` mean what they
  meant.

  Two deliberate deviations from BOSL2, both because upstream's behaviour there is not worth
  replicating. The clip is solved on the circle rather than on the chord between the two vertices
  either side of it, because a chord runs outside the arc and leaves the last segment steeper than
  asked — 48 degrees where 45 was requested at `$fn=32`. And `quarter_round` with a `height` is
  refused rather than resolved through the tangent arc's relation, which upstream does: measured
  against the pinned tree that gives a mask 9.07 units tall when 2 was asked for on a 135-degree
  edge, and fails inside `line_intersection` on a 50-degree one.

- **The teardrop mask takes everything BOSL2 states it with.** `Mask2D.tear` was a right-angled
  teardrop with a hardcoded 45-degree overhang and one dimension. It now takes `mask_angle`,
  `inset`, `flat_top`, `excess`, an `angle` for the overhang, and all five of upstream's spellings
  of its one dimension — `radius`/`diameter`, `height`, `cut` and `joint` — of which exactly one may
  be given. `r` is now `radius`, `d` is `diameter` and `h` is `height`, as everywhere else in this
  port.

  **`angle` is measured from vertical**, which the default 45 hides: 45 from vertical is also 45
  from horizontal. On an acute edge the bound opens below zero, so `angle=0` and negative angles
  work there, as BOSL2 documents.

  The right-angled default is unchanged vertex for vertex. One deviation from upstream is
  deliberate: BOSL2 truncates the arc at a sampled vertex, which can leave it leaning 33.75 degrees
  when 30 was asked for at `$fn=32`; this port solves for the tangent point, so the overhang limit
  holds exactly at every resolution.

### Fixes

- **The argument scan could not see a callable this port renamed.** It matches upstream's name
  against a pybosl2 callable of the same name, so upstream's `mask2d_teardrop` — spelled
  `mask2d_tear` here — was skipped exactly as a name nobody ported is skipped, while the
  file-level coverage table called `masks.scad` ported. Neither instrument was wrong and nothing
  joined them up, so **thirteen arguments had never been compared with anything**; ten of them are
  gaps. A rename table closes that case, and the callables the scan still does not reach are now
  published per triaged file instead of being inferred from a missing row — 16 in `masks.scad`,
  3 in `shapes2d.scad`, 1 in `shapes3d.scad`.

- **The upstream header pattern counted BOSL2's own local helpers.** It allowed leading
  whitespace, so a `function` declared *inside* a module body — `rounding_edge_mask` alone has two
  — counted as an upstream callable. 51 across the 56 files, so the denominator reads 2095
  callables and 10366 arguments rather than 2146 and 10453.

### New features

- **A chamfer can be stated six ways, and they are four quantities.** `Mask2D.chamfer` takes
  BOSL2's whole dimension resolution: `x`/`y`, the set-backs along each face; `width`/`height`,
  the slanted face's own horizontal run and vertical rise; and `edge`/`angle`, its length and its
  lean from vertical. They are related by `x = width + y*cos(a)` and `y = height/sin(a)`, so they
  coincide **only at a right angle** — which is why this profile could name its two legs
  `width`/`height` and be correct for as long as a right angle was the only edge it could build.
  Every dimension is optional now, and giving a pair that fixes the same leg twice raises, naming
  the conflict.

  **This corrects the previous entry rather than extending it.** The angled chamfer added just
  below left `width`/`height` denoting upstream's `x`/`y`; those names now mean what BOSL2 means
  by them, and the legs are `x`/`y`. At `mask_angle=90` the two readings are arithmetically
  identical, so every call possible in 0.8.0 builds the same outline — only the unreleased angled
  behaviour changes meaning, and it changes to upstream's.

- **The cove and the chamfer take an edge angle too, and an inset.** T166's work on
  `mask2d_roundover` left the corner geometry shared, so `Mask2D.cove` and `Mask2D.chamfer` now
  take `mask_angle`, `flat_top` and `inset` as well — the whole 2-D mask family builds at any edge
  angle. What differs between the three is only *how far along each face the treatment meets it*:
  a roundover at `radius / tan(angle/2)` because its arc is tangent to both faces, a cove at
  `radius` because its arc is centred on the corner itself, and a chamfer at its two leg lengths.
  Both right-angled profiles are unchanged bit-for-bit. A chamfer whose slanted face would double
  back across the corner now raises, on upstream's own condition
  (`width > height * cos(mask_angle)`), which is automatic at a right angle and so never bit
  before.

- **`Mask2D.cove` takes a `diameter`.** `Mask2D.roundover` has taken both spellings for releases
  and the cove took only the radius, which SPEC D-5 asks of every dimension with two conventional
  names. Giving both raises.

- **An edge that is not a right angle can be rounded.** BOSL2's masks take the dihedral angle of
  the edge -- `rounding_edge_mask(ang=)`, `mask2d_roundover(mask_angle=)`, `fillet(angle=)` -- and
  this port built only the right-angled cutter. `fillet` did not merely lack the argument: it
  **refused**, with "only 90-degree edges (angle=90) are supported in this port", so a prismoid's
  sloped edge or a pie slice's apex could not be rounded at all. All three take it now, strictly
  between 0 and 180, and `Mask2D.roundover` also takes `flat_top`. The rounding meets each face
  `radius / tan(angle / 2)` from the corner, so an acute edge needs a wider mask for the same
  radius -- and the anchor box moves with it. **The right-angled mask is unchanged bit-for-bit**,
  which is asserted against a transcription of the implementation it replaced rather than against
  the new formula.

- **Every mask constructor can now be placed where you say.** All twenty of BOSL2's masks take
  `anchor` and `spin`, and the twelve 3-D ones `orient`; none of this port's nine took any of the three,
  so a cutter could only be positioned by transforming it after the fact and BOSL2's own
  documented `rounding_edge_mask(l=100, r=25, anchor=BOTTOM)` raised a `TypeError` here.
  `rounding_edge_mask`, `chamfer_edge_mask` and `fillet` take all three; `Mask2D.roundover`,
  `.chamfer`, `.cove`, `.tear`, `.step` and `.groove` (and their `mask2d_*` aliases) take `anchor`
  and `spin`. The anchor is resolved against the box BOSL2 gives that mask, which for
  `rounding_edge_mask` is a 27-entry override table of the two radii rather than the
  `[1, 1, length]` placeholder upstream declares — read off the placeholder, `anchor=RIGHT` would
  land half a millimetre from the axis whatever the radius. **Nothing existing moves:**
  `anchor=CENTER` is a no-op, here as upstream, so every caller that passes no anchor builds what
  it built, and that is asserted per constructor.

- **`text3d` and `path_text` now take the same two names for one depth.** BOSL2 accepts `h`,
  `height` and `thickness` on both and collapses them; this port took `height` on `text3d` and
  `thickness` on `path_text` and neither on both, so the name of the extrusion depth depended on
  which of the two you were calling (SPEC C-21). Both take both now, on all three spellings of
  each — the façade, the CSG backend and the SDF backend. Giving two *different* depths raises
  naming the fix, because unlike `size` and `em` these are the same number as well as the same
  dimension.

- **`em=` on every text constructor** — `flat.text`, `solid.text3d`, both backends' `text`/`text2d`
  and `text3d`. BOSL2's text modules take two spellings of one dimension and this port had one of
  them: `size` is OpenSCAD's font size, and OpenSCAD builds `text(size=s)` at an em of `s/0.72`, a
  long-standing bug upstream documents rather than fixes. `em` is the font's own declared size —
  the side of the invisible square the glyphs are designed inside, which is what "10 point type"
  means — so the two differ by **1.389x**, and asking for a 10 mm em used to mean knowing the bug
  and writing `size=7.2`. Measured: `text("Ab")` inks 19.06 x 10.85 at `size=10` and 13.72 x 7.81
  at `em=10`. In three dimensions it sets the anchor box too, which is `size x size x height` as
  BOSL2's is. Giving `size` and `em` together raises naming the conversion, the way a radius beside
  its own diameter does.

- **`path_text(language=, script=)`**, on both backends and the façade. Two more arguments BOSL2's
  `path_text` has and this one did not; both are handed to the host's font engine per glyph.

- **`ellipse(uniform=True, circumscribe=True)`** -- an equal-sided polygon *around* the ellipse
  rather than inside it, from BOSL2's own marching solvers. See "Output changes".

- **`cross(atype=)`**, with `AnchorType.INTERSECT` (the new default), `BOX` (what it did before)
  and `HULL`. See "Output changes" for why the default moved.

- **`squircle(atype=)`**, BOSL2's two anchor types for a squircle — `RectAnchorType.BOX` (the
  default, as it is upstream) and `RectAnchorType.PERIM`, the squircle's own outline. See "Output
  changes" for what the default corrects.

- **`ThinningWall` builds on the SDF backend.** It was one of the four parts that refused -- 24
  hand-written vertices and 44 faces, recorded as needing a new primitive. It did not: the wall is
  a trapezoidal prism with a pocket in each face, a pocket is bounded by planes, and both backends
  cut a plane exactly. 48 of the 51 parts now build on either backend. The geometry is unchanged --
  the volume matches the polyhedron it replaces to 1.00000000 over five argument sets, and every
  vertex of the old mesh lies on the new field.

- **Text can be centred.** `text3d("AB", size=10, anchor=CENTER)` left the letters 5.354mm above
  the origin and nothing would move them -- BOSL2's own behaviour (its `atype` defaults to
  `"baseline"`, so a zero Y anchor means *sit on the baseline*), but BOSL2's two ways to ask for
  the other thing were missing here. `text3d(..., center=True)` now centres the text, and
  `atype=TextAnchorType.YCENTER` is the half of it that centres vertically while leaving the line
  starting at the origin. Every existing call keeps the placement it had. The residual 0.285mm in
  x is `halign="center"` centring the *advance* box, which is what OpenSCAD and BOSL2 both mean by
  centred.

- **The text alignment is an enum.** `halign` and `valign` were plain strings in seven public
  signatures, so `halign="centre"` aligned left in silence; `rect(atype=)` was a string too. There
  are now `HAlign`, `VAlign`, `TextAnchorType` and `RectAnchorType`, exported from `pybosl2`. They
  are `StrEnum`s, so `halign="center"` still works -- but a misspelling is refused by name.

- **A flat part, a `Path2D` and a `Region` can all be saved now.** `SpurGear2d(mod=5, teeth=30,
  shaft_diam=10).export("gear.svg")` writes the gear's outline *and its bore* as a 2-D drawing,
  and `path.export(...)` / `region.export(...)` are the same call on the geometry types. The file
  is in millimetres -- `width="72.94887535mm"` with a matching `viewBox`, so a laser cutter or CAM
  tool reads it at the size it was modelled -- and it is written by pybosl2 itself from the ring
  points, so it needs no CAD runtime and no backend: the same part exported inside
  `use_backend("sdf")` is byte-identical. Every ring goes into one `<path>` with
  `fill-rule="evenodd"`, which is what keeps a hole a hole. Read back through
  `Region.from_svg()`, the drawing is the outline that was modelled point for point, to 5e-9 mm.

- **The three flat parts have a delegating surface at all.** `SpurGear2d`, `Rack2d` and
  `TorxMask2d` had no `export` and no `bounds`, and each spelled out its own `show`; they take all
  three from `Buildable2D` now, so `part.bounds()` answers a `Bounds2D` without reaching inside
  (SPEC S-51, S-2b). `vnf()` stays absent, deliberately: an outline has no mesh until you give it
  a height, and `part.export("gear.stl")` says so by name -- it refuses and points at
  `linear_extrude`. The mirror holds too: a solid asked for an `.svg` refuses and points at
  `projection()`, rather than guessing which 2-D view was meant.

- **`path_text()` builds on the SDF backend, and is a facade constructor.** The same call now
  places text along a path on either backend -- `path_text(arc, "BOSL2", size=10, thickness=2,
  textmetrics=True)` inside `use_backend("sdf")` is an `SdfSolid` that composes with the field
  around it, where it used to raise. `pybosl2.path_text` resolves to `pybosl2.solid.path_text`
  rather than `pybosl2.shapes3d.path_text`; the signature, the positional order and the loose
  BOSL2 spelling are unchanged, so existing calls build the same geometry. A 2-D path still gives
  2-D geometry and a 3-D path a solid, on both backends, and the facade declares that with two
  `@overload`s so a 2-D path no longer types as a solid. The two backends agree on both box
  corners to nine decimal places wherever the glyph frames are axis-aligned, and pointwise
  everywhere -- every vertex of the CSG mesh reads zero against the SDF field to a part in 1e15
  across fourteen argument combinations. `path_text` still needs `pythonscad` on both backends,
  now for two things: the glyph outlines and, with `textmetrics=True`, the letter widths.

- **`pybosl2.sdf.shapes2d.letter_advances()`** reports a font's advance width per character, which
  is what `path_text` lays letters out by. It is not the glyph's ink width and cannot be derived
  from one: `"I"` at size 8 advances 2.900 and inks 1.233, and a space advances 3.700 and inks
  nothing at all, so a layout taken from the outlines would stack every space onto its neighbours.

- **`text3d()` builds on the SDF backend, and is a facade constructor.** The same call now builds
  3-D text on either backend -- `text3d("BOSL2", size=10, height=3)` inside `use_backend("sdf")`
  is an `SdfSolid` that composes with the field around it, where it used to raise. `pybosl2.text3d`
  resolves to `pybosl2.solid.text3d` rather than `pybosl2.shapes3d.text3d`, which means it also
  takes `placement=` now, like every other facade solid constructor; the loose BOSL2 spelling and
  the positional argument order are unchanged, so existing calls build the same solid. Both
  backends read the same glyph outlines from PythonSCAD's font engine (SPEC B-10), so they agree on
  both corners of the box to the digit, and every vertex of the CSG text mesh reads exactly 0.0
  against the SDF field. `text3d` still needs `pythonscad` on both backends: a letter is a curve
  the font supplies.

- **The vertex labels on `Region.debug_region()` and `Path2D.debug_polygon()` work on both
  backends.** `vertices=True` numbered each vertex with `text3d` and so refused under
  `use_backend("sdf")`, with the outline alone available through `vertices=False`. Both now follow
  the active backend the whole way.

- **`part.vnf()`** -- every part delegates the measuring call to its shape, alongside `show()`,
  `export()` and `bounds()`. `part.vnf()` previously raised `AttributeError` on all 48 parts that
  mix in `Buildable`, while `part.shape.vnf()` worked.

- **Argument groups reach every constructor that takes the family.** `solid.teardrop` takes a
  chamfer and no rounding, `flat.regular_ngon` a rounding and no chamfer, and neither accepted an
  `EdgeTreatment` group — so a caller holding one had to unpack it by hand, asking the single
  question the group exists to answer. Both accept one now, and a shape that can only chamfer says
  so by name when handed a rounding.
- **A three-term anchor sum type-checks.** `Anchor.LEFT + Anchor.FRONT` returns a `Point`, so
  naming a *corner* -- `Anchor.LEFT + Anchor.FRONT + Anchor.BOTTOM`, which this library writes
  throughout its own tests and examples -- then asks `Point + Anchor`. That has always worked at
  runtime, but an `Anchor` is an `Enum` rather than a `Sequence`, so `mypy --strict` rejected it in
  user code. `Point`'s four vector operators accept an `Anchor` now. No runtime change.
- `regular_prism` takes `outer_radius` / `outer_diameter`.
- `Flat.linear_extrude` declares `scale`, `twist` and `slices` on the shared contract. The CSG
  backend builds all three. The SDF backend builds `twist` as an exact field and ignores `slices`
  as tessellation (see "Backend parity"); `scale` refuses **by name** rather than raising a bare
  `TypeError` about a keyword from inside.

### Backend parity

- **`rect(atype=PERIM)` builds on the SDF backend.** It was refused by name, the stated reason
  being that the perimeter anchor needs an outline and a field keeps none. It needed the outline
  `rect_path` already draws, which is the same one the CSG constructor anchors to, so the two agree
  to 1e-05.

- **`star(atype=)` is offered on both backends.** It was held back as "not a missing option but a
  missing agreement": the two backends did not anchor a star to the same place, so a choice between
  anchor rules could not honestly be offered. All three values now agree across the backends to
  4e-05. `atype=INTERSECT` is the one to reach for when a `hull` anchor's answer is out in the air
  between two tips — which is BOSL2's default and 6.71mm clear of the outline on a five-point star
  at `anchor=LEFT`.

- **The 2-D per-option parity measure reads zero.** Both of the remaining gaps were `atype`, and
  both were the anchoring disagreement above. The two ratchets that record them —
  `test_option_parity.py`'s `OPTION_GAPS_2D` and `test_the_flat_facade_is_the_union.py`'s
  `RECORDED` — are empty tables now, and both fail if a gap comes back.

- **An intersect anchor whose ray misses the outline raises instead of answering the hull.** The
  fallback was silent, and a hull answer is a different point by any amount at all.

- **A 2-D anchor can be written with two components again.** `anchor=[-1, -1]` — the front-left
  corner of a plane shape — raised `No Anchor member matches vector [-1, -1]` from `flat.circle`,
  `flat.rect` and `flat.square` on the CSG backend, and was accepted by the other six 2-D
  constructors and by both backends' field paths. The anchor lookup searched members whose values
  are all triples; a two-component vector is padded now, so the two spellings mean the same thing
  for all nine shapes on both backends.

- **`effective_defaults()` answers for a 2-D shape (SPEC B-3).** It read the 3-D constructor lookup
  only, so `effective_defaults("rect")` came back as *"the sdf backend has no shape constructor
  'rect'"* — the one tool that reports what an omitted argument resolves to could not be pointed at
  `pybosl2.flat` at all. Backends gained a `constructor_2d` lookup, which is also what lets the
  per-option parity measure ask its question in the plane for the first time.

- **Every option of every 2-D constructor is now *built* and checked, not just declared.** Four
  tests measured B-9 and all four read signatures or source, so an option declared, accepted and
  then dropped passed every one of them — which is how the six silent drops above survived. The new
  scan (`tests/test_a_declared_option_does_something.py`) builds each shape with the option left
  out and again with each of a list of probe values, and classifies the result as honoured, refused
  or dropped.

- **Fourteen options of the 2-D shapes are reachable from `pybosl2.flat` for the first time
  (SPEC B-9).** `ellipse(circumscribe=, uniform=)`, `rect(atype=)`, `regular_ngon(chamfer=,
  align_tip=, align_side=)`, `star(align_tip=, align_pit=)` and `trapezoid(rounding=, chamfer=,
  flip=, fn=, fa=, fs=)` existed on `pybosl2.shapes2d` and nowhere else, so reaching them meant
  importing the CSG constructor and tying the calling code to that backend. B-9 has required the
  façade to be the *union* of what the backends build since it was written, and the three things
  that measure it all walk `pybosl2.solid` — the 3-D façade went from 146 unreachable options to
  zero over nine tasks while the 2-D one was never asked. It is asked now, by
  `tests/test_the_flat_facade_is_the_union.py`.

- **And the SDF backend builds them exactly, including the rounding it used to refuse.** The field
  `regular_ngon` turned `rounding=` away with "the sdf ngon has no corner rounding", suggesting you
  grow the field instead — which does not work, and is off by 1.9mm on a triangle, because growing
  a field is `f - r` and the convex-polygon field underestimates past a vertex. A dilation is a
  *union*: the outline together with one stadium per edge. That is exact to 3.6e-15 against
  BOSL2's own outline, so a rounded or chamfered `regular_ngon` and `trapezoid` now build on either
  backend and agree. A per-corner or negative treatment is still refused on the field backend, by
  name: neither is a single Minkowski sum.

- **Text along a path joined it (SPEC PAR-1, PAR-4), and almost none of it was backend work.**
  Where each letter goes is a question about a path -- cut it at the glyph's running centre, read
  the tangent and the normal, project the tangent off the up-direction, complete a frame -- and a
  path is backend-neutral. That layout is one shared helper now
  (`pybosl2._helpers.plan_path_text`) which **both** constructors call, so the validation, the
  kerning arithmetic and the error messages are the same on either backend rather than two
  transcriptions of one BOSL2 port. What the SDF constructor needed written was thirteen lines.
  `pybosl2.shapes3d.path_text` keeps its `@backend_only("csg")` guard and the facade dispatches.

- **One rule for the glyph frames, where there had been two.** BOSL2's `frame_map()` existed as
  both a public `pybosl2.skin.frame_map` and a private copy in `pybosl2/shapes3d/extrusions.py`,
  identical down to the axis-completion order. `skin.frame_map` is unchanged as an API and now
  delegates to the shared spelling; giving it fewer than two axes raises `Bosl2ValueError` naming
  the fix, where it used to raise `AssertionError`.

- **3-D text joined 2-D text on the field (SPEC PAR-1).** The SDF `text3d` extrudes what `text2d`
  returns, so it reaches the font engine through the one constructor that is allowed to and the
  list of reaches across stays at a single entry. The two backends' constructors declare the same
  parameters, and each option is checked for changing the geometry identically on both rather than
  merely being accepted. `pybosl2.shapes3d.text3d` keeps its `@backend_only("csg")` guard: it is
  the CSG backend's own door, and the facade is what dispatches.

- **Where a letter comes from is now specified (SPEC B-10).** 2-D `text()` builds on the SDF
  backend by reading PythonSCAD's glyph outlines, which makes it the one facade shape whose
  geometry pybosl2 does not define, and the one SDF *constructor* that needs the CSG runtime. Three
  things follow. The two backends agree on text **exactly** rather than up to tessellation
  (`text("AB", size=10)` is 19.7222 x 10.7639 on both), because there is one source of the curve.
  An unknown `font=` name does **not** raise -- the host's font engine substitutes, silently, and
  the substitute is a different shape (7.3% narrower, measured), so this is the one argument where
  the same call builds different geometry on two machines; there is no portable way to enumerate a
  host's fonts, so it is documented rather than rejected. And the error when `pythonscad` is
  missing used to name the **csg** backend and advise building "on the other backend", from inside
  `use_backend("sdf")`: it now names the selected backend, says what it needs the module for, and
  says that switching will not help.

- **47 of the 51 parts build on either backend, up from 40.** `WireBundle`, `Screw`, `Nut`,
  `ThreadedRod`, `ThreadedNut`, `Worm` and `ManfrottoRC2Plate` all build under
  `use_backend("sdf")` now, and none of them needed a new engine — every one was refusing for a
  reason that turned out to be false. Four parts still refuse: `BevelGear`, `WormGear`, `Rail` and
  `ThinningWall`, each a loft a distance field cannot read pointwise, and each now saying *which*
  property of the loft is in the way rather than "a non-convex mesh has no distance-field form" —
  a sentence that was the stated reason for five of the seven that crossed.

- **`linear_extrude(twist=)` builds on the SDF backend**, exactly. A twisted prism contains a
  point exactly when its outline contains that point turned back by the twist accumulated at its
  height, so there is nothing to approximate; checked against the meshed extruder at its own
  vertices, where every vertex reads 0.0. `slices=` is accepted and ignored with it, being a
  tessellation choice. `linear_extrude(scale=)` still refuses by name: it can taper the two axes
  differently, which is not a scale a field can undo.

- **`Path2D.path_sweep` / `Path3D.path_sweep` build a field on the SDF backend** instead of meshing
  unconditionally. The backend had a sweep of its own all along and it built a *differently
  oriented* solid from the same arguments — a 90-degree roll on a straight route and no rigid
  motion at all on a bend — because it walked the path and derived its own frames rather than using
  the stations the meshed sweep places its cross sections with. **If you called
  `pybosl2.sdf.shapes3d.path_sweep` directly, its output has moved** and now matches
  `Path3D.path_sweep`; its `twist=` also turns the other way, for the same reason. `scale=`, an
  uncapped sweep and a decorative `caps=` refuse by name on a field; `style=` is accepted and
  ignored.

- **A shape from the other backend is refused wherever a call takes one, not just by the boolean
  operators.** Handing a CSG shape to an SDF call, or the reverse, raised `CrossBackendError` for
  `a | b`, `a - b`, `a & b` and `minkowski`, and for nothing else. Measured across 38 ways to pass
  a shape as an *argument*, 29 reported something else: most raised a raw `TypeError` or
  `AttributeError` from the native layer that `except Bosl2Error` could not catch (`hull`, `fill`,
  `round2d`, `shell2d`, `chain_hull`, `minkowski_difference`, `extrude_from_to`,
  `cylindrical_extrude`, `path_extrude`, `path_extrude2d`, and the n-ary calls on both backends);
  `sdf_solid.minkowski(csg_solid)` and `.minkowski_difference(csg_solid)` built a **wrong answer
  in silence**, dilating or eroding by the foreign solid's bounding ball; `sdf_2d.union([csg_2d])`
  returned the **CSG** shape; and `position`/`align`/`attach`/`edge_mask` accepted the foreign
  child or cutter and failed at *render* time with `TypeError: invalid argument left to operator`.
  All of them now raise `CrossBackendError` naming the call you made and the conversion that
  applies in that direction — `.to_csg()` for a field, or rebuilding inside `use_backend("sdf")`
  for a CSG shape, since there is no CSG→SDF conversion to take for you.

- **`CsgSolid.union()`, `.intersection()` and `.difference()` now work.** None of them ever did,
  with any argument: all three fall through to the native passthrough, which wrapped the result on
  the way out and never unwrapped the arguments on the way in, so
  `sphere(radius=5).union(cuboid([6, 6, 6]))` raised `TypeError: Error during parsing union.
  arguments must be solids or arrays`. The SDF backend has had working
  `union`/`intersection`/`difference` methods throughout, so this was a parity gap as well as a
  break. Both the varargs and the `union([a, b])` list form work now. Use `a | b`, `a & b`, `a - b`
  or `pybosl2.solid.union(a, b)` if you worked around it.

- **An unknown attribute on a 2-D SDF shape no longer silently meshes it.** `SdfShape2D` answered
  every name a 2-D distance field does not define by extruding a 0.01mm slab, meshing it and
  forwarding the attribute to the result — so from inside `use_backend("sdf")`,
  `circle2d(5).projection()` returned a raw PythonSCAD solid although `projection` is listed as
  CSG-only, `.repair`/`.render` returned its builtins, `copy.copy` of a 2-D field raised
  `RecursionError`, and on a machine with no mesher a plain `hasattr` probe raised instead of
  answering. All of those refuse now, naming the attribute and the explicit route
  (`.extrude(h).to_csg().<name>(...)`). The three other shape classes have behaved this way for
  some time; this one was the odd one out, and nothing in 9099 tests had wanted the old
  behaviour.

- **Six calls that built CSG geometry whatever backend was selected now follow the active one, or
  refuse under their own name.** `Path3D.dashed_stroke`, `chain_hull`, `minkowski_difference` and
  `masking.rounding_edge_mask` work on both backends; `extrude_from_to` and `cylindrical_extrude`
  are genuinely CSG-only and say so. Before this, four of the six handed back a CSG solid from
  inside `use_backend("sdf")` *silently*, and the other two failed from inside — one with the
  native parser's `TypeError`, one blaming a missing bounding box three frames from the call.
- `surfaces3d.fillet` is no longer CSG-only: it is a forward to `rounding_edge_mask`, which now
  builds through the façade.
- `SdfShape.minkowski_difference` works. It used to convert the receiver to CSG and leave the
  diffs as fields, so the CSG implementation got the wrong type and raised from inside. It is a
  negative offset now — which is what eroding a solid by a ball is — and exact for the sphere it
  is almost always called with.
- **`partition()` works on the SDF backend, as a field.** It used to mesh the solid and hand back
  two CSG pieces; a split is two intersections with a cut mask and a translate, and the mask is
  built through the 2-D façade now, so both backends run one implementation. The two agree on the
  piece's bounding box to the digit.
- **`repair()` and `oversample()` on an SDF solid return the solid.** A field has no mesh to repair
  and no facets to subdivide — the facet count is a render hint, which SPEC B-9 lets a backend
  ignore. Both used to mesh and return a CSG solid, which made `oversample` the one call where
  asking for a smoother result silently coarsened everything after it.
- **`separate()`, `wrap()` and `pull()` on an SDF solid refuse by name** instead of meshing. All
  three need mesh topology a distance field does not carry, and the refusal names the explicit
  route: `shape.to_csg().wrap(20)`. This is a behaviour change — the calls used to return a
  working CSG solid, silently, from inside `use_backend("sdf")`, which would not combine with the
  fields around it.
- **`minkowski()` on the SDF backend grew shapes by 73% too much.** It read each argument's radius
  as half its bounding-box *diagonal* rather than half its smallest extent, so a 4mm cube dilated
  by a 2mm ball came out 10.93 across where the answer is 8 — and it disagreed with
  `minkowski_difference`, so eroding and re-dilating one solid by one sphere did not return it.
- A `partition()` call now builds its cut mask on the backend of the solid being cut rather than
  the ambient one, so a solid built straight from a backend module, or held across a
  `use_backend` boundary, no longer meets a mask from the other backend.
- **`bounds()` on a turned SDF shape is exact where it used to over-claim.** A rotation recomputed
  the box from the old box's eight corners, which is right only for a shape that fills its box: an
  octagonal prism 20.48 across reported 28.97, a hexagonal one 50% over, a cylinder off its own
  axis spun 30° 37% over, and a 2-D star turned off its symmetry step 4.5mm over. A prism now
  carries its outline and a round shape its axis and radius, so the turn reads a tight box off
  those instead. `TrussFoot` and `TrussJoiner` agree with the CSG backend to the digit; the
  geometry is unchanged in every case, and nothing was ever clipped, because the old box was always
  a superset.

### New features

- **`lofted_prism()` builds the solid between stacked 2-D sections, on either backend.** A stack of
  corresponding rings is a vertex grid on the CSG backend and an interpolated field on the SDF one:
  there is no transform between the sections to undo, so the field recovers the *interpolation*
  from `z` and rebuilds the section at the point's own height. Concave sections included. Every
  vertex corresponds across sections -- equal counts, and a vertex that disappears is given as a
  duplicate of the one it merges into -- and the heights say where the solid is, as with the rest
  of the extrusion family. A section that crosses itself is refused by name.

- **`Rail` builds on the SDF backend**, which takes the parts to **49 of 51**. It was the last part
  given vertex by vertex, and the one refusal in eleven whose stated reason was right: its side
  faces are 0.4423 out of plane and its profile is reflex at the waist, so it genuinely needed the
  loft above. The geometry is unchanged -- volume ratio 1.00000000 against the polyhedron it
  replaces over three argument sets.

### Fixes

- **`VNF.vertex_array()` closes a capped grid whose row names the same point twice.** That is the
  loft idiom -- it is how a vertex that disappears between two sections is given -- and the twins
  were two indices, so the cap, which cannot wind a zero-length edge, and the side cells, which
  can, each held a boundary the other did not match. A row's twins are welded to one index now.
  Found by converting `Rail`: its mesh had **12 edges used once** while its volume and bounding box
  were already exact, so `is_watertight` was the only thing that noticed.

### Output changes

- **A `Rail` whose profile would cross itself is now refused** rather than built. A tall, narrow
  rail (`x7 = w/2 - 2*sin(30) - h/2*sin(angle)` negative, e.g. `l=150, w=8, h=12`) drove the
  tapered end section's waist vertices past the centreline, and the old polyhedron triangulated
  the self-intersecting result anyway. If you were building one of those, the solid you got was
  not the one the parameters describe.

### Documentation

- **The last two parts without an SDF form say why in measured terms.** `BevelGear` and `WormGear`
  refuse exactly as before, but their stated reason — that a cone-swept tooth's station is not
  recoverable from the point — was wrong: it is recoverable, from the sphere about the gear's
  analytic cone apex, which separates every section on six argument sets. What is in the way is
  that **a ring of these lofts is not a section**: `teeth` copies of a flat profile in as many
  planes, 44mm out of plane as a ring and planar to 0.000000 one tooth at a time. So recovering a
  station does not recover a section, and keying the interpolation on that sphere misplaces the
  surface by up to 0.55mm. The route that would close them was recorded with its cost: one loft per
  tooth, between planar sections, unioned.

- **And that route turned out to be priced wrong in both directions, so the gap closes as
  recorded rather than built.** `BevelGear` and `WormGear` still refuse, and their reason is now
  the obstacle itself rather than an estimate of it. *Cheaper than recorded:* in coordinates on
  the pitch cone's apex a ring is not `teeth` transformed profiles but **one** fixed planar
  profile under `u * zrot(theta)`, matching the part's own transform chain to 7e-15, with every
  tooth the first turned by `360/teeth` to exactly 0.0 — so the azimuth folds, one profile test
  serves every tooth, and `teeth` and `slices` both leave the price. *Dearer than recorded:* a
  tooth's sections are planar but not parallel (1.36° on a bevel gear, 6.00° on a worm), so the
  station is not the pencil ratio between a slab's bounding planes; keying it there leaves a crack
  of 0.0005–0.08mm where the flat-section blank meets each tilted tooth, and on a 60° cone the two
  planes stand 36.11° apart and meet 0.003mm from the slab's own surface, so the error reaches a
  p95 of 1.59mm. Exactly, membership is one equation — `n . zrot(-theta(u)) X = u*d`, with
  `theta(u)` closed form from the law of cosines on the cutter circle — and **transcendental** in
  `u`, because `theta` sits inside a cosine. The spiral is the whole obstacle: `theta` swings
  14.47° across the default gear's face width. Nothing you build changes; what changes is that a
  reader can now check the limit instead of taking it.

### Internals

- **One frame implementation for sweeps, not two.** `pybosl2.sdf.shapes3d.swept_profile` takes a
  list of 4x4 stations and `path_sweep` asks `Sweepable.path_sweep_transforms` for them;
  `_rmf_frames` is gone. Both routes ran Wang's double-reflection algorithm and still disagreed,
  which is the argument: running the same algorithm twice is not the same as running it once.

- **The threaded rod has an exact field form.** `_rod_field` builds it from `spiral_sweep` where
  `_rod_solid`'s vertex-array grid stays the CSG route, and the two are held to the same solid at
  the grid's own vertices over nineteen configurations. What had been recorded as the remaining
  geometry work was one extra turn swept at each end — which the grid itself has always done.

- **A ratchet on the degree/radian port hazard behind the `squircle` fix.** No local assigned from
  `sin`/`cos`/`tan` may be both compared against zero and used as a divisor in the same function —
  the shape of an OpenSCAD `sin(x) > 0 ? f(x) : limit` guard ported literally, which is reliable
  upstream and misses here. Run against the previous commit it finds exactly one such place and
  nothing else, so the squircle was the only one in the package. A bare division by a near-zero
  sine is *not* in the class and is left alone: it returns 1e16 or raises, which is loud. The
  first version of this scan reported zero hits against the defect itself, which is why it also
  ships with a control that feeds it both spellings as source text.

- **The squircle's five existing tests are tightened.** Two used `squareness=0`, the one value
  where the guard was correct; two allowed `abs_tol=0.2` on a bounding box where the defect was
  0.0044; and the STL render test asserted `volume > 0` with no watertight check, unlike its
  neighbours. The bounding boxes are now held to 1e-6 and the render test asserts watertightness
  and an exact volume. Nothing had measured the shape's **area**, which is where a hole in the
  middle shows up.

- **The 2-D hull's `to_csg()` crossing is gone, and so is its entry in the boundary ratchet.**
  `CROSSES_AND_RETURNS` listed `sdf/shapes2d.py::hull` with a reason describing a code path that
  had never run — a justified exemption for dead code reads as checked. `mirror` and a positive
  `offset` now propagate the `Hull2D` extreme-point claim (a reflection is an isometry; growing by
  *a* adds *a* to the radius), so more shapes can be hulled rather than refused. The claim also
  carries a tightness flag: `bounds` only needs a claim that *contains* the shape and is happy
  with a loose one, while `hull` needs the *extreme set*, and the two requirements had been
  conflated since the claim was added.
- **Cross-backend mixing is checked for arguments, not only operands.**
  `pybosl2._backend.require_same_backend` is the argument form of `check_operand_backend`: it
  takes the caller's name, so the refusal reads `hull(): cannot take a 'sdf'-backend shape here`
  rather than naming an inner frame. `tests/test_a_shape_argument_cannot_cross_backends.py` runs
  34 cases **twice** — mixed, which must refuse under the call's own name, and same-backend, which
  must still build — and that second half is what found the three broken `CsgSolid` n-ary methods.
  Against unfixed `main` the file reports 40 failures. Its control
  neutralises the guard in every module that binds it, including `pybosl2._backend`'s own
  attribute, and a companion check asserts no module imports it inside a function, where patching
  could not reach it; a static scan requires
  every call to a shape coercer to pass `call=`, so a new coercion site cannot arrive unnamed.
- **The four shape classes' attribute fallbacks are now checked against each other** rather than
  one at a time. Five separate tests guarded that fallback and four of them asked the 3-D SDF
  solid; the fifth had been taught to ask the 2-D shape as well and skipped the failing name
  because it was not *declared* on the class. The new check derives its class list from the
  source, so a new `__getattr__` anywhere in the package joins it or fails.
- **The SDF backend's boundary ratchet watches both doors.** It held every `to_csg()` inside
  `pybosl2/sdf/` to a declared list and called that "the one declared door"; `mesh()` returns the
  `frep()` handle, which is a CSG solid in all but name, and is the one the 2-D fallback used.

- **The layering debt list is empty**, from 16 violations when it was first measured. The last
  three rows each claimed the edge could not close and each reason was wrong in a different way.
  Four upward edges remain and are architecture rather than debt, each pinned by a test that holds
  the capability in place.
- A new check asks, statically and dynamically, whether a call that looks backend-neutral is one.
  The same defect had been found five times before, once per task, always by accident.
- **A second check does the same for the SDF backend's own methods**, which the first one skips: it
  calls each of `SdfSolid`'s 53 public methods and requires what comes back to be a field or a
  refusal naming the call. Six were not, and four of those had a test asserting it — the defect was
  not unmeasured, it was pinned.
- Two skip markers reading "no libfive: a meshed SDF solid cannot enter the CSG operators" are
  gone, because nothing in the SDF shape tests meshes any more. The marker was right about the
  environment; what nobody asked was why a field was being meshed to split it.
- **Three lists of "this box is loose on purpose" went from nine entries to one.** The one that
  remains is a case added by looking rather than one left over: a rectangle rounded by a different
  radius per corner has no tight containment of the form the mechanism carries, and the reason is a
  proof instead of an absence of one. A new check measures the containment a shape claims rather
  than only the box one turn of it reports, since claiming too little is the direction that clips
  geometry silently.

### Documentation

- **Every `res` parameter now says which way round the number goes.** 96 of 97 entries documented
  it as "sampling resolution" and left the direction to be guessed -- and the engine's own
  example, `frep(..., res=0.1)`, reads like a pitch. Each entry now adds: *higher is finer --
  `1/res` mm is the finest feature that survives meshing.* A scanner keeps it that way.

- **`svg_outlines()` said it returns "the SVG's own USER UNITS", which was true only of a unitless
  file.** A file declaring `width="210mm"` came back scaled by 96/25.4 with the viewBox origin
  moved to the corner. Rather than document the discrepancy, the reader now undoes it (see "Output
  changes"), so the sentence that had been aspirational since T15 is what the code does.

- **`path_text()`'s "no textmetrics" refusal sent the caller to a parameter that refuses them.**
  With neither `lettersize=` nor `textmetrics=True` it raised *"this build has no textmetrics, so
  the letter widths cannot be measured -- pass size= as a list of per-character widths"*. The build
  has textmetrics; the caller had not asked for it. And `size=` refuses a list under its own name,
  so following the advice produced a second error. It now names both ways out.

- **Three `SPEC B-10` citations in `text2d` named B-11 instead.** B-11 is the SDF backend's
  expression-tree and bounds optimisation, added in the same release; the renumbering moved the
  sentence "this is the one SDF constructor that needs the CSG runtime" onto a requirement about
  expression trees. Corrected, and the six constructors that take `font=` are now required to cite
  the requirement that governs it -- both ids exist, so nothing else in the suite could tell them
  apart.

- **All 93 catalogue rows are now checked against the library, in CI.** The next note below covers
  three of them with a closed form; the rest are booleans, lofts and hand-written meshes with no
  such form. The `pythonscad` *wheel* is a test dependency and is installed in CI even though the
  app is not, so every catalogue expression is built in-process, meshed through `Solid.vnf()`, and
  measured with the same four rules the harness applies to an STL -- a second mesh of the same
  solid, built from today's library rather than from committed bytes. Measured: the bounding box
  agrees on every axis of every variant to 3e-6 mm -- the float32 quantum an STL stores a
  coordinate in, so the two agree as closely as the file can record them -- the volume to 0.0035%
  at worst, and watertightness on 90 of 93. The three exceptions are the wire bundles, whose hex-packed tubes touch: the library's
  mesh is several closed shells, and the renderer's union welds them into edges with four incident
  faces. Run against the tree from before the cone was fixed, the new check fails on the cone and
  on nothing else.
- **A published bounding box could change by a millimetre on a 4e-15 mm move.** The column rounds
  each extent to a whole millimetre, and seven axes in the catalogue sit exactly on a `.5`
  boundary (`tripod_mounts-rc2-*` at 52.5 and 10.5, `linear_bearings-housing` at 24.5), where
  Python's round-half-to-even is decided by the last bit of the float. The metrics cache now
  carries the unrounded extents beside the printed string and the staleness check compares the
  numbers, so a kernel that reassociates an addition no longer republishes three STLs.

- **The spec sheet was publishing a cone 1mm wider than the one the code builds, and the staleness
  check could not see it.** `cone(height=20, radius1=10, radius2=3, chamfer=1)` appeared as
  2,902.4 mm³ with a bounding box of 20×20×20; it is **2,853.7 mm³ and 19×19×20**. The solid moved
  when the tapered rim was corrected (see "Output changes"), and the generator only republished a
  cached entry when the triangle count or the volume drifted more than **5%** — the volume had
  moved 1.679%, the triangle count not at all, and the bounding box was not in the check. It is
  now: `bbox` and `wt` are compared exactly, `vol` at 0.5%, `tris` keeps 5% because it is the one
  column the renderer does not reproduce. Measured over all 93 catalogue variants, re-rendering
  moves the box and the watertightness on none of them, so the two columns that were missing cost
  nothing to add. The other three parts whose caches looked stale — `gears-bevel`,
  `gears-herringbone` and `gears-helical` — are the same solids tessellated differently, their
  boxes agreeing to seven digits, and are left alone.
- **The catalogue's cylinder-family metrics are now checked against the library, in CI.** A `cyl`
  is one profile revolved into an n-gon prism, so the volume and bounding box of its mesh have a
  closed form that needs no CAD binary — and it agrees with the real renderer to four decimals of
  volume and five of every axis. `shapes3d-cylinder`, `shapes3d-cone` and
  `shapes3d-chamfered-cylinder` are held against that rather than against a cache of themselves,
  so a change that moves one of those solids without the catalogue being regenerated now fails the
  build instead of publishing a stale number.
- **A chamfered cylinder was published as not watertight. It is watertight.** The measurement
  the spec pages use re-identifies an STL's shared vertices by position, and a *degenerate*
  triangle — two of its three vertices the same point — has its collapsed side listed twice among
  its own three edges. That side is one two real faces already share, so the count went from 2 to
  4 and the solid read open. `cylinder(radius=10, chamfer=2)` carries 120 such slivers in 360
  triangles, from the fan its chamfered rim is tessellated as, and so does the chamfered cone;
  `ball_bearing("r8")` and `pco1810_neck()` carry a dozen each. All four are closed solids and now
  measure as ones.
- The bottlecap spec page's figures were stale and are regenerated.
- **The STL viewer renders the colours an example sets**, and releases its WebGL context with the
  tab rather than holding it open.

### CI

- The test suite runs in parallel in CI, the `mypy` legs cover the test suite as well as the
  package, duplicate runs on a push-plus-pull-request are gone, and the wheel is checked before it
  is published.

## 0.8.0 — 2026-11-24

153 commits since 0.7.13 — 48 fixes, 9 features. **This release changed rendered geometry** in a
dozen places: several constructors were building the wrong solid. Highlights:

- **Breaking:** `BottleThreadSpec.cap_thread_od` is now `cap_thread_base_d`. The field never held
  an outer diameter.
- Every tapered cylinder on the SDF backend had lost the half ending at its narrower rim.
- `ThreadHelix` added no thread — the ridge grew inward — so both bottle necks were built smooth.
- A scalar `scale=` on an extrusion was silently dropped, so anything tapered by one wasn't.
- `mask2d_groove` traced a channel's outline rather than the channel, and `mask2d_cove`'s arc was
  a roundover.
- Every quad in a VNF was wound inside out; a `halfspace` never closed.
- `bounds()` over-claimed on rotated 2-D shapes — 37% too wide for a circle turned 30 degrees.
- The public surface is fully typed, `py.typed` ships in the wheel, and `pythonscad` 1.2.0 is
  supported with the version ceiling gone.

Full notes: <https://github.com/pinkfish/pybosl2/releases/tag/v0.8.0>

## 0.7.13 and earlier

See the [releases page](https://github.com/pinkfish/pybosl2/releases).
