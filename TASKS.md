# pybosl2 — Conformance Work Queue

Ordered, checkable work to bring the code up to [SPEC.md](SPEC.md), with the Python mechanics in
[PLAN.md](PLAN.md). **[SPEC.md §12.2](SPEC.md#122-open) is the authoritative list of what is open**
— this file is how to close it. When a task lands, move its row from §12.2 to §12.1 in the same
commit, and tick it here.

Definition of done for **every** task: the five gates in [PLAN.md §10](PLAN.md#10-gates-and-commands)
pass (`pytest`, `mypy --strict pybosl2`, `ruff check . && ruff format .`, the minimum-argument and
example checks, the contract tests), the new contract test named in the task exists, and the spec's
conformance tables are updated. Run with `TMPDIR` pointed at a volume with room (PLAN X-6).

## Spec item → task

✅ done · 🔶 in progress · (blank) not started

The first column is the item's number in §12.2 *as it stood when the task was written*; the
spec renumbers as items close, and all but S-46a have.

| §12.2 | Requirement | Task | Size |
|---|---|---|---|
| 1 | C-1 / E-3 | [T0](docs/tasks-archive.md#t0--make-the-backend-tag-tell-the-truth) ✅ | S |
| 2 | A-6 | [T2b](#t2b--make-the-top-level-backend-neutral) ✅ | M |
| 3 | E-4 | [T0b](#t0b--convert-user-input-asserts-to-valueerror) ✅ | L |
| 4 | C-14 | [T0c](#t0c--make-partshape-a-property) ✅ | M |
| 5 | DOC-2 / D-P5 | [T0e](#t0e--document-the-façade) ✅ | M |
| 6 | A-7 | [T0d](#t0d--fix-the-broken-export) ✅ | XS |
| 7 | S-46a | [T0f](#t0f--make-parts-honour-the-active-backend) ✅ | L |
| 8 | S-51 | [T0f](#t0f--make-parts-honour-the-active-backend) step 3 ✅ | — |
| 9 | B-3 / PAR-5 | [T2](docs/tasks-archive.md#t2--give-the-façade-ownership-of-shared-defaults) ✅ | L |
| 10 | C-15 … C-19 | [T1](docs/tasks-archive.md#t1--merge-solid-and-flat-into-one-shape-contract) ✅ | M |
| 11 | R-1 | [T5](docs/tasks-archive.md#t5--close-the-facet-control-backlog) ✅ | L |
| 12 | PAR-1 / C-1 / B-5 | [T3](docs/tasks-archive.md#t3--stop-the-sdf-fallback-silently-meshing) ✅ | M |
| 13 | PAR-3 | [T4](docs/tasks-archive.md#t4--reconcile-the-parity-records-with-the-code) ✅ | S |
| 14 | R-5 | [T6](docs/tasks-archive.md#t6--document-and-test-the-fn0-opt-out) ✅ | S |
| 15 | Q-4 | [T7](docs/tasks-archive.md#t7--generalise-the-minimum-argument-check) ✅ | M |
| 16 | P-8 | [T8](docs/tasks-archive.md#t8--class-ify-the-remaining-function-families-) ✅ | M |
| 17 | B2-1 | [T9](docs/tasks-archive.md#t9--track-bosl2-feature-coverage-) ✅ | M |
| — | housekeeping | [T10](docs/tasks-archive.md#t10--housekeeping-) ✅ | S |
| — | E-4 follow-up | [T11](docs/tasks-archive.md#t11--cover-the-rejection-paths-) ✅ | L |
| — | P-8 / coverage | [T12](docs/tasks-archive.md#t12--partitions-cover-it-and-find-out-why-it-was-not-covered-) ✅ | M |
| — | test quality | [T13](docs/tasks-archive.md#t13--replace-the-existence-only-tests-) ✅ | L |
| — | S-46a / PAR-1 | [T14](docs/tasks-archive.md#t14--give-parts-an-sdf-form-where-they-have-one-) ✅ | XL |
| 23 | B-9 / PAR-4 | [T157](#t157--the-flat-façade-is-narrower-than-the-shapes-under-it-) ✅ | L |
| 23 | B-9 / PAR-4 / B-3 | [T158](#t158--a-declared-option-that-quietly-does-nothing-) ✅ | L |
| 24 | PAR-5 / C-10 / B2-1 | [T159](#t159--an-anchor-that-lands-in-thin-air-) ✅ | L |
| 25 | B2-1 / C-10 | [T160](#t160--the-four-shapes-the-last-task-wrote-down-) ✅ | M |
| 26 | C-10 / E-4 | [T161](#t161--a-cross-anchored-in-its-own-notch-) ✅ | S |
| 27 | B-9 / B2-1 / E-4 | [T162](#t162--the-refusal-that-fired-on-the-wrong-calls-) ✅ | M |
| 28 | B2-1 / B-9 / D-5 | [T163](#t163--the-argument-that-says-what-a-size-means-) ✅ | M |
| 29 | B2-1 / C-21 | [T164](#t164--the-arguments-upstream-has-) ✅ | L |
| 30 | S-26 / B2-1 | [T165](#t165--the-masks-nothing-could-place-) ✅ | M |
| 31 | B2-1 / G-8 | [T166](#t166--the-edge-that-is-not-a-right-angle-) ✅ | M |
| 32 | B2-1 / D-5 | [T167](#t167--the-other-two-profiles-at-an-angle-) ✅ | S |
| 33 | B2-1 / D-5 / S-26c | [T168](#t168--the-chamfer-you-can-state-six-ways-) ✅ | M |
| 34 | B2-1 / C-21 | [T169](#t169--the-callables-the-scan-cannot-see-) ✅ | M |
| 35 | B2-1 / C-21 / D-2 | [T170](#t170--the-teardrop-nothing-had-measured-) ✅ | M |
| 36 | B2-1 / C-21 / D-5 | [T171](#t171--the-roundover-you-can-clip-) ✅ | M |
| 37 | B2-1 / C-21 / B-3 | [T172](#t172--the-cove-that-could-not-keep-its-height-) ✅ | M |
| 38 | B2-1 / C-21 / B-3 | [T173](#t173--the-mask-that-could-not-end-) ✅ | M |
| — | bug | [T15](docs/tasks-archive.md#t15--from_svg-loses-even-odd-holes-when-the-svg-has-a-viewbox-) ✅ | S |
| 2 | S-2b | [T16](docs/tasks-archive.md#t16--one-bounds-type-everywhere) ✅ | M |
| 3 | C-20 / C-21 / C-22 | [T17](docs/tasks-archive.md#t17--make-the-contract-the-whole-object) ✅ | L |
| 4 | S-19a / S-19b / S-19c | [T18](docs/tasks-archive.md#t18--make-a-sweep-return-a-solid) ✅ | M |
| 5 | S-53 / S-54 / S-55 | [T19](docs/tasks-archive.md#t19--give-the-library-a-way-out) ✅ | M |
| 6 | E-1 / E-5 / E-6 / E-7 | [T20](docs/tasks-archive.md#t20--make-the-error-contract-usable) ✅ | M |
| 7 | A-8 / A-9 | [T21](docs/tasks-archive.md#t21--export-the-families-whole) ✅ | S |
| 8 | S-26a … S-26c | [T22](docs/tasks-archive.md#t22--make-the-masks-obey-the-librarys-own-rules) ✅ | L |
| 9 | DOC-5 / DOC-6 / Q-6 | [T23](docs/tasks-archive.md#t23--type-check-the-examples-and-build-a-front-door) ✅ | M |
| 3 | spec maintainability | [T26](#t26--make-the-requirements-measurable) ✅ | M |
| 3 | spec maintainability | [T27](#t27--generate-the-prose-from-the-registry) ✅ | M |
| 3 | spec maintainability | [T38](#t38--triage-every-requirement) ✅ | L |
| 3a | 19 unchecked rules | [T39](#t39--close-the-nineteen) ✅ | M |
| 5 | Q-7 | [T28](#t28--test-what-ships) ✅ | XS |
| 4 | A-1 / A-6 / A-10 / PAR-1 | [T29](#t29--make-the-layering-true) ✅ | M |
| 9 | PAR-3 / B-5 / B-P4 | [T34](#t34--decide-what-fill-means-on-a-distance-field) ✅ | S |
| 7 | G-1 … G-5 | [T30](#t30--group-the-arguments-that-travel-together) ✅ | L |
| 7a | PLAN D-P4 / DOC-2 | [T35](#t35--give-every-public-callable-an-args-section) ✅ | M |
| 7b | PLAN O-6b | [T36](#t36--give-text-the-anchor-language) ✅ | S |
| 7c | G-8 / S-34 / S-35 | [T37](#t37--build-texture-or-stop-advertising-it) ✅ | L |
| 7 | B-3 / G-4 | [T31](#t31--slim-the-façade) ✅ | M |
| 6 | C-21 / PLAN S-2 | [T32](#t32--close-the-two-rules-that-only-half-closed) ✅ | S |
| 8 | C-23 / C-20 | [T33](#t33--type-the-contract) ✅ | M |
| 10 | PAR-4 / PAR-5 / S-2b | [T40](#t40--close-the-sdf-option-gaps) ✅ | L |
| 11 | C-21 / B2-3 | [T40](#t40--close-the-sdf-option-gaps) ✅ | S |
| 12 | PAR-4 / PAR-5 / S-34 | [T41](#t41--build-texture-on-the-sdf-backend) ✅ | M |
| 13 | C-21 | [T41](#t41--build-texture-on-the-sdf-backend) ✅ | S |
| 14 | PAR-4 / PAR-5 | [T42](#t42--close-the-cylinder-rim-options) ✅ | M |
| — | Q-3 / E-4 | [T125](#t125--upgrade-the-pinned-tools-and-refuse-the-solid-that-cannot-be-used) ✅ | S |
| — | PAR-1 / PAR-5 | [T126](#t126--the-cone-that-was-two-stepped-cylinders) ✅ | M |
| — | PAR-5 | [T127](#t127--the-wall-that-did-not-know-where-to-stop) ✅ | S |
| — | PAR-1 / PAR-5 | [T128](#t128--ask-the-filled-question-of-the-whole-family) ✅ | S |
| — | X-3 / E-5 / O-6b | [T129](#t129--the-enum-that-refused-its-own-values) ✅ | S |
| — | B2-1 / PAR-4 / PAR-5 | [T130](#t130--the-rim-that-was-measured-against-the-wrong-wall) ✅ | M |
| 7 | G-1 / G-6 / G-7 | [T131](#t131--the-group-wiring-nothing-counted) ✅ | S |
| — | S-2b / PAR-5 | [T132](#t132--the-bound-that-stopped-matching-the-solid) ✅ | S |
| 15 | PAR-4 / PAR-5 / S-2b | [T43](#t43--give-prismoid-its-edge-treatments) ✅ | S |
| 16 | PAR-4 / PAR-5 / S-2b / C-21 | [T44](#t44--build-rect_tube-from-the-two-prismoids-it-is) ✅ | M |
| 17 | PAR-4 / PAR-5 / E-5 | [T45](#t45--clip-the-fillet) ✅ | S |
| 18 | PAR-4 / PAR-5 / C-21 / B2-1 | [T46](#t46--the-teardrops-own-ends) ✅ | S |
| 19 | PAR-4 / PAR-5 / B2-1 | [T47](#t47--trimcorners-and-the-instrument-that-was-there-all-along) ✅ | S |
| 20 | PAR-4 / PAR-5 / S-2b | [T48](#t48--the-last-option-gap) ✅ | S |
| 21 | S-2b / PAR-5 | [T49](#t49--measure-the-bounds-instead-of-writing-them) ✅ | M |
| 22 | A-1 / PAR-1 / B-4 | [T50](#t50--audit-the-layering-debt) ✅ | M |

**T0–T23 are all done**, and every item from the API review that opened this wave is closed —
including the last one, `Path2D.stroke()` returning a path rather than the area it covers (S-23a).

T14 (parts on the SDF backend) is the one remaining conformance item. Its numbers are now
**measured**, by `tests/test_parts_backend_coverage.py`, rather than written by hand: **47 of 51
parts build on either backend and 4 refuse**, where the spec had long claimed 38 of 53 with 15
refusing and then 40 of 51 with 11. The total had double-counted an alias and neither figure had
been rerun since parts were ported.

The *reason* did **not** survive the audit, and that took two more passes to establish. It read
"all 11 refusals cite non-convexity, so what was wrong was the arithmetic, not the argument";
T142 re-measured all eleven and **seven of them were wrong about why**, none needing a new engine
to close (T103 had already found the first two of the seven). What is left is four lofts a field
cannot read pointwise, and the obstacle is now stated as a property of the loft rather than of the
mesh. The shape of most of what this wave found is a stated reason that nobody had re-measured.

T16–T23 came from using the library as a caller rather than reading it: every one is a rule the
spec already stated that nothing measured — which is why T23's gate went in even though its
backlog is not empty. It is the thing that catches the next one.

**These are breaking changes, and that is sanctioned** — `bounds()` changes return type, the sweeps
change theirs, `move`/`rot`/`fwd`/`bounding_box` disappear. The version is 0.x; §13.2 applies
(a breaking change needs a note in the release, not a deprecation cycle).

## Order and why

```
  T0 backend tag ──► everything else            the cross-backend guard must work first
       │
  T0b asserts · T0c parts.shape · T0d parts __all__ · T0e façade docs   user-visible, independent
       │
  T0f parts honour the backend (needs T0 + T2b)
       │
  T1 Shape merge ──► T2 façade defaults ──► T3 SDF fallback ──► T4 parity records
   (contract)          (uses the contract)     (needs T1's Self)   (reconcile the lists)
       │
  T2b top-level neutrality (needs T2's façade defaults)

  T5 facet backlog ─── independent, batchable by module
  T6 fn=0 · T7 min-arg check · T8 class-ify · T9 BOSL2 matrix ─── independent
```

The T16–T23 wave, which is about the object surface rather than the constructors:

```
  T20 errors ──► everything else          Bosl2ValueError touches ~290 raise sites; land it
       │                                  first so later tasks write the new type from the start
       │
  T16 bounds type ──► T17 contract        bounds() is a protocol member; fix what it returns
       │                (needs T16's type)  before declaring the contract complete
       │
  T18 sweeps ──► T19 export               a sweep must return a Solid before "export a Solid"
       │          (needs T18's .vnf())      is the whole story
       │
  T21 exports ─── independent, and cheap
  T22 masks   ─── independent (touches masking.py + the edge_* methods on the solid)
       │
  T23 examples under mypy ◄── LAST         it is the gate that proves the rest; running it
                                           earlier just reports T16–T22's known breakage
```

**T20 goes first** because `Bosl2ValueError` is a mechanical change across every module, and doing
it after T16–T22 means writing `ValueError` into new code and converting it twice. **T23 goes
last** for the opposite reason: it is the ratchet that catches signature defects through their
examples, so it should first run against a surface that is already fixed — its value is stopping
the *next* one, not re-reporting these.

**T0 goes first.** While the backend tag lies, every other backend-related change is being tested
against a guard that does not fire. T0b–T0e are what a user hits on day one and need nothing else
landed first. T1 → T2 because the façade signatures are easier to change once `Shape` fixes what
"a shared argument" means; T2 → T2b because promoting shapes to the façade means declaring their
defaults there.

---

## Finished work

T0–T25 and their postmortems are in [docs/tasks-archive.md](docs/tasks-archive.md); the
requirement each one closed is in [CONFORMANCE.md](CONFORMANCE.md). This file is the queue.

---

## T26 — Make the requirements measurable ✅

**Closes:** §12.2 item 3 (first half) · **Implements:** the registry in `docs/design/spec-restructure.md` · **Size:** M
**Risk:** low — nothing in `pybosl2/` changes

The project measures everything except the document that tells it to. 263 numbered requirements
across SPEC.md and PLAN.md; five prefixes that mean different things in each; eight rules written
twice; and no way to ask "what checks this?" of any of them.

1. `spec/requirements.toml` — every requirement as data: `id` (document-prefixed, so `SPEC-S-2`
   and `PLAN-S-2` stop being the same string), `aliases` (the bare spelling, for the citations
   already in the tree), `layer`, `section`, `keyword`, `statement`, `enforced_by`, `status`,
   `note`. TOML rather than YAML: `tomllib` is standard library from 3.11, this project's floor,
   so the registry adds no dependency (PLAN L-4).
2. `scripts/extract_requirements.py` — the one-shot migration, so no requirement is lost in
   transit. It parses the bullets, unwraps the hard-wrapped prose, and collects every test that
   mentions each id.
3. **Those mentions are `candidates`, never `enforced_by`.** A test that names a rule may guard it
   or may merely cite it, and only reading it tells you which — inferring the first from the second
   is the exact failure this registry exists to catch. Everything starts `untriaged`; the twelve
   confirmed by hand during the migration carry their test or their reason.
4. `tests/test_requirements.py` — ids are unique; a status is backed by what it claims (`enforced`
   names a test, `unenforced` and `withdrawn` say why); every `enforced_by` target is a test that
   exists; the registry and the prose declare the same ids in both directions; every
   document-qualified citation resolves; and the untriaged backlog only shrinks.

**Done when:** all of the above pass, and the triage number is written down where it cannot grow.

**Landed.** 263 requirements — 167 contract, 96 mechanics — with **251 untriaged**, which is the
honest measure of how much of this project's own contract is checked by something. Six are
confirmed enforced (B2-1, C-7a, C-20, D-3, R-1, S-2b) and five confirmed *un*enforced with the
evidence in their `note`: A-1 (16 L0→L2 imports), A-6 (`Path2D.polygon()` returns CSG on either
backend), C-21 (three synonym pairs on the path types), PLAN S-2 (243 functions over 50 lines).
One is withdrawn (S-26d), which keeps its id per §13 rule 5.

`test_every_qualified_citation_resolves` checks **547 citations across 104 files** — worth the
number, because it is what stops an id from being renamed out from under a comment. The drift guard
was verified against a negative control rather than assumed: renaming one id in the registry fails
`test_the_registry_and_the_prose_agree`, as it must.

The five prefix collisions are recorded rather than fixed: `S-`, `T`, `L`, `O` and `Q` mean
different things in the two documents, the ids are permanent (§13 rule 5), so both keep theirs and
the prefixed form is what a citation uses from here.

---

## T27 — Generate the prose from the registry ✅

**Closes:** §12.2 item 3 (second half) · **Needs:** T26 · **Size:** M
**Risk:** medium — SPEC.md and PLAN.md become generated files

1. `docs/_reqgen.py` renders both documents from the registry plus a **frame** — `spec/spec.md.in`
   and `spec/plan.md.in`, which hold the section prose, the tables and the architecture diagram
   with a `{{requirements: <section>}}` placeholder wherever bullets go. Prose stays hand-written,
   requirements stay data, and neither is a copy of the other.
2. `scripts/build_spec_frames.py` performed the split, and **refused to leave a frame behind
   unless the migration was lossless**: it regenerates from frame + registry and compares against
   the original word for word. Wrapping may move; no word may.
3. §12.1 → [CONFORMANCE.md](CONFORMANCE.md), append-only. T0–T25 → `docs/tasks-archive.md`.
4. `tests/test_reqgen.py`: the committed documents match the generator, each says it is generated,
   and every registry entry reaches its document. CI runs `docs/_reqgen.py --check`.

**Done when:** both documents are generated, a hand-edit fails the build, and the history is out of
the spec with nothing lost.

**Landed.** SPEC.md and PLAN.md are generated. **16,438 and 7,364 words respectively, preserved
word for word** through the split — the migration script checks that and exits non-zero otherwise,
which is the only reason to trust a change this size. SPEC.md is 74 KB from 98 KB; TASKS.md is 427
lines from 2,077.

**The lossless check paid for itself four times over**, each time on something I had done and would
not have found by reading:

* Titles were being stored with their trailing period stripped, so `**B2-1 Feature compatible.**`
  would have regenerated as `**B2-1 Feature compatible**` — 109 titles, silently repunctuated.
* The withdrawn requirement S-26d would have lost its strikethrough, which is how §13 rule 5 shows
  a requirement that keeps its id.
* The T26 extractor treated an *unindented* paragraph after a bullet as part of it, so SPEC §3's
  "Review test:" note was swallowed into P-8 — and would have been emitted twice, once from the
  registry and once from the frame. Six statements were affected.
* Three statements (A-1, A-10, Q-7) had drifted between prose and registry during T28 and T29,
  because until this task there were two homes for a requirement and I edited one of them. That is
  precisely the drift the registry was built to end, appearing inside the two tasks that built it.

And one that is worth more than the other four: **the drift-detection script I wrote to find those
keyed requirements by their bare id, so PLAN's `S-1…S-5` silently overwrote SPEC's, and the first
run reported five phantom drifts.** The prefix collision that motivated the prefixed ids in T26
caught out the tooling built to fix it, a hundred lines after the rule was written down. Keyed by
`SPEC-S-2`/`PLAN-S-2` the report came back correct.

---

## T28 — Test what ships ✅

**Closes:** §12.2 item 5 (Q-7) · **Size:** XS
**Risk:** low, and it is the first gate in this project that reads the artifact rather than the tree

Every gate here reads the working copy. Nothing builds the wheel, installs it, or imports it, so
the first person to learn what a release contains is whoever installed it.

1. `pybosl2/py.typed`, declared under `[tool.setuptools.package-data]` — setuptools ships the
   `.pyi` stubs unasked and never ships that marker unasked.
2. `tests/test_packaging.py` — the cheap half: the declarations that decide what the build
   collects, checked at pytest speed.
3. **Q-7** (new, §11) — the full half: an `artifact` job that builds the wheel, asserts it carries
   the marker and every stub in the tree, installs it into an empty virtualenv, imports it, and
   type-checks a consumer snippet against the installed package.

**Done when:** the wheel carries `py.typed` and all five stubs; a clean-venv install imports and
type-checks a snippet using `Path2D`, a façade constructor and `bounds()`.

**Landed.** The wheel carries `py.typed` and all five stubs; a clean virtualenv with nothing but
the wheel and mypy imports it and type-checks the consumer snippet.

**The premise this task was written on was wrong, and the gate is what found it.** §12.2 item 5
claimed the missing marker made the library's types invisible to installed users — that PEP 561
would make every checker skip it. Measured rather than asserted: against **mypy 1.20.2, mypy 2.3.1
and pyright at default settings**, a consumer in a clean virtualenv gets full type information from
this package **with or without** `py.typed` — each of them reads a library's inline types whether
or not the library declares them, and a wrong attribute name (`Path2D.as_region`) is caught either
way. The marker is hygiene, not a defect that was costing anyone type checking.

Two smaller corrections went with it. The claim that a *committed* `dist/` wheel carried a deleted
stub was wrong — `dist/` is gitignored and untracked, and what I read was local build output. And
the first negative control appeared to prove the marker did nothing, which was mypy's incremental
cache answering from the previous run; the real answer needed `rm -rf .mypy_cache` between probes.
A control that agrees with you too easily has usually not run.

So the marker stays — it is what a typed library ships, and it is the difference between a
declaration and each checker's default — but the value of this task is the gate, not the file it
added. That generalises: the artifact was never measured, so what it contained was whatever
setuptools happened to do, and nobody would have found out from a green suite.

---

## T29 — Make the layering true ✅

**Closes:** §12.2 item 4 · **Implements:** A-10 (new), A-1, A-6, PAR-1 · **Size:** M
**Risk:** medium — `Path2D.polygon()` and three neighbours change their return type

1. `spec/layers.toml` — the layers, their members, and every upward edge, as data.
2. `tests/test_layering.py` — walks the import graph and classifies each upward edge as runtime
   (debt, ratcheted), type-checking-only (free, PLAN M-4), deferred-and-a-cycle (PLAN M-5), or a
   façade bridge (A-10).
3. **A-10** (new, §4): a geometry type builds through the façade and returns `Flat`/`Solid`.
4. Fix `Path2D.polygon()`, the case A-10 was written for.

**Done when:** the layer test passes with every edge accounted for, and
`Path2D(...).polygon()` inside `use_backend("sdf")` returns an SDF shape.

**Landed.** `Path2D(...).polygon()` inside `use_backend("sdf")` now returns an `SdfShape2D` with
the right bounds; it previously returned a `CsgShape2D` whatever backend was selected. `geometry()`,
`fill()` and `Region.geometry()`/`fill()`/`rotate_extrude()` follow it to the contract types.
`Gender` moved from `pybosl2.parts.enums` to `pybosl2.enums` — the SDF backend needed it, and an L3
module may not import L5 — re-exported from its old home so every existing import still works.

**The rule could not have been enforced against the table that stated it.** SPEC §4 put
`exceptions`, `enums` and `_edges_lang` in a layer *above* pure geometry, and every geometry module
raises `Bosl2ValueError` and takes an `Anchor` — so A-1 was violated by construction, by every
module, from the day it was written. It also omitted six modules, which is the other way a rule
becomes unenforceable: there is nothing to apply it to. The table in §4 is corrected, and the
measurement only became possible afterwards.

Against the corrected model: **16 runtime upward edges** (down from 18 — two died when the last
runtime use went, and ruff moved the imports to type-only), **9 deferred edges that break a genuine
cycle**, and **2 façade bridges**. The cycle claim is *checked*: the test resolves the cycle in the
import graph and rejects an entry whose claim does not hold, which is how six deferred edges that
were dodging a layer rather than breaking a cycle ended up in the debt list where they belong.

Two things the work turned up that were not in the plan:

* **The façade bridge needed its own category**, and the ratchet is what said so. Routing
  `Path2D.polygon()` through `flat` replaced one upward edge with another — `regions -> flat` is
  not a cycle, and listing it as one would have been a lie the cycle check would have caught. It is
  the door A-10 says to use, so it is justified by its *target* being a façade module, which the
  test verifies.
* **`fill` on the SDF backend is a refusal that never fires** (§12.2 item 9, T34), found because
  `Path2D.fill()` chains off `polygon()`. It needs a decision, not a fix, so it is recorded rather
  than settled here.

One test asserted the opposite of A-10 — `test_path_2d_geometry_is_csg_only`, on the grounds that
"2-D geometry is a CSG notion". That stopped being true when the SDF backend gained `PyShape2D`,
which §12.1 already records under PAR-3; the test outlived the belief. It now asserts that both
backends build, with the bounds to prove it. Writing it also produced a small demonstration of why
X-8 asks for content assertions: my first version asserted 20×20 for a fixture that is 20×12, and
the test failed on my mistake rather than the code's.

---

## T34 — Decide what `fill` means on a distance field ✅

**Closes:** §12.2 item 9 · **Implements:** PAR-3, B-5, PLAN B-P4 · **Size:** S

**Decided: `fill` refuses on the SDF backend**, naming `.to_csg()`. Of the two coherent answers,
this is the one consistent with the rules already written — PAR-3 says an exclusive feature is
declared and refuses, B-5 says a lossy conversion is never implicit, and `projection` was made to
behave exactly this way in T4. The round trip is not lost, only made explicit: `.to_csg()` crosses
the boundary and `fill` there does the same work without pretending to be a field operation.

`tests/test_sdf_shapes2d.py::TestFill` asserted the meshing margin, so the old behaviour was
deliberate rather than accidental; it now asserts the refusal and that the list and the shape
agree.

**The general finding is worth more than the decision.** `test_every_csg_only_feature_refuses_on_the_sdf_shape`
walked `SdfSolid` and nothing else. `fill` is a *2-D* operation, so `SdfSolid` never had it and the
check never looked at `PyShape2D` — where it was quietly working for as long as the exclusive list
has said it could not. The test is parametrised over both shapes now, and a negative control
confirms it fails when a listed feature works: restoring the old `fill` fails it, which is what the
original never did.


## T30 — Group the arguments that travel together ✅

**Closes:** §12.2 item 7 (in part) · **Implements:** G-1 … G-5 (new) · **Size:** L

**Landed: `Placement`, the ambient-default documentation, and one resolution rule.**

`pybosl2/groups.py` holds the frozen groups. `Placement(anchor, spin, orient)` is wired into all 19
façade solid constructors: build it once, pass it to everything, and `with_()` derives a variant
without mutating the original. Giving it beside one of its own members raises, naming both — the
same rule and the same reasoning as a radius given beside its own diameter (D-5).

**Resolution went the other way, and that is G-4.** `Facets` exists but as *plumbing*, not as a
spelling a caller reaches for: `use_defaults(fn=64)` already sets resolution for a whole block
without threading anything through any call (R-4), so a group passed to every call would be
strictly worse than what the library already has. Keeping `use_defaults` as the public answer was
the maintainer's call and it is the right one.

What `Facets` does buy is **G-5**: "an explicit value beats the ambient one" was implemented twice —
once in `resolve_facets` for the CSG controls, once in `resolve_res` for the SDF one — and two
implementations of one rule is two things to keep in step. Both go through `Facets.resolved()` now,
and a test asserts they agree.

**The documentation sweep.** 209 public callables take `fn`/`fa`/`fs`/`res`; **38 said where the
default came from.** The façade had it everywhere (T0e), and nothing else did — so a reader met
`fn` at a signature with no hint that `use_defaults` existed. 171 parameter entries gained the
clause, and `tests/test_ambient_docs.py` keeps it true.

**The sweep broke the tree first, and the recovery is the part worth recording.** The script
collected its edits with `ast.walk`, which is breadth-first, then applied them with `reversed()` —
so the edits were not in source order, a low-line edit shifted every index after it, and later
edits landed on the wrong lines and **overwrote other parameters' documentation**. 36 lines of
unrelated `Args:` entries were destroyed. Nothing in the tree was committed, so recovery meant
separating 23 files where the sweep was the only change (revert from HEAD) from 6 that also carried
T29/T32/T33 work, and repairing those by hand. Three lessons, and only the first was about the bug:
sort edits by position before applying them; **verify a mechanical rewrite is lossless before
writing it** — the second attempt asserts the set of documented parameter names is unchanged and
refuses to write otherwise, which is the same guard T27's frame migration had and this script
lacked; and commit before a scripted sweep, because the cost of a mistake is set by what you have
to untangle it from.

**One rule turned out to be measuring the wrong thing.** The docstring expansion pushed a function
over its PLAN S-2 budget without touching a line of its code, because T32's metric counted
docstring lines. S-2 is about a function doing too much — "split it rather than commenting it into
sections" — and DOC-2 asks for `Args:`, `Returns:` and an example on everything public, so counting
those lines put the two rules in direct conflict and made S-2 penalise documentation. The metric
counts code lines now, and **the honest backlog is 131 functions across 47 files, not 243 across
57**: 112 of the original "violations" were documentation.

**`Placement` grew a 2-D reading** (second pass). The plane has an anchor and a spin but nothing to
orient, so `Placement` is honoured on 8 of the 9 `flat.py` constructors and one placement now serves
a 2-D profile and the solid extruded from it — the case that makes the group worth having. A
placement setting a real `orient` **refuses** there rather than honouring two of its three members,
because dropping it silently is the wrong answer E-5 forbids; the *default* orient is not a request,
so `Placement()` and `Placement(anchor=...)` stay dimension-neutral (G-6). `resolve_placement_2d` is
a separate function rather than a flag on the 3-D one, since a boolean selecting how many values
come back is the defect S-19b names.

Two things fell out of the wiring:

* **`text()` is the ninth constructor and could not be wired**, because its `anchor` is typed `str`
  and defaults to `"baseline"` — a typographic vocabulary, not the anchor language O-6b requires.
  Recorded as §12.2 item 7b and T36; retyping it is not enough, since the typographic anchors mean
  something `Anchor` has no member for.
* **The un-wiring of `text()` removed the wrong docstring.** `s.replace(block, "", 1)` matched
  `circle()`'s identical `Args:` block first, so `circle` lost its `placement:` entry while `text`
  kept one for a parameter it no longer had. Caught by ruff's D417 and then by a check asserting
  that *parameter and documentation agree for every constructor* — which is the check that should
  have been there from the start, and is the same lesson as T30's first sweep: verify the
  invariant, do not trust the edit.

**Open at the time, and why** — all of it has since landed; see the close below:

**`EdgeTreatment` (third pass).** Built and wired into the 13 façade constructors taking both
`rounding` and `chamfer`. Three things the measurement changed about the plan:

* **The family is two groups, not one.** The plan named
  `EdgeTreatment(rounding, chamfer, edges, except_edges)`. In fact `rounding`+`chamfer` travels on
  38 callables and `edges`+`except_edges` on 9, and only 5 take all four — so the group as planned
  would have lumped two families that mostly appear apart. `EdgeTreatment` is the treatment;
  the edge *selection* is a separate group and still unbuilt.
* **The win is G-7, not the reuse.** Rounding and chamfer are mutually exclusive, and the library
  checked that in **six** places with six wordings — "Cannot set both rounding and chamfer at the
  same time.", "Cannot specify nonzero value for both chamfer and rounding", and four more — not
  one of which said what to do instead. One kind with one size leaves nothing to disagree, and the
  loose spellings' check is now written once, with a message that names the fix.
* **It found a live E-1 defect.** A per-corner treatment (`EdgeTreatment.rounding([1, 2, 3, 4])`,
  legal on `rect`) handed to a scalar constructor reached the backend and surfaced as
  `TypeError: '>' not supported between instances of 'list' and 'int'` — not a `Bosl2Error`, not
  naming a parameter. The resolver is told whether its constructor takes a size per corner, read
  from the annotation rather than guessed, and refuses with the fix.

**And the length metric was still wrong in the same way.** Adding two dispatch lines pushed
`prismoid` over its S-2 budget — a function whose 51 lines were thirty-odd of *signature* around a
body of twenty. Counting the signature makes S-2 report B-3's duplication: splitting the body could
not have helped, because the body was never the problem. The metric now measures the body alone,
and the honest backlog is **84 functions across 37 files** — not the 131 reported after the
docstring fix, and not the 243 originally. Docstrings accounted for 112 of that first figure and
signatures for another 47.

**`EdgeSelection` (fourth pass).** `edges` + `except_edges`, 15 callables, wired into the two
façade constructors that take the pair. Unlike a treatment its members *compose* — the second
narrows the first — so G-7 does not apply and there is no conflict to model away.

**`Texturing` was not built, and finding out why was the more useful result.** Its five parameters
travel together on 11 callables, which is the cleanest group of the four by that measure. They are
also **advertised on 13 public constructors and every one of them refuses**: `cyl(texture=...)`
raises. Grouping five parameters no call can honour would be polish on a promise nothing keeps.

Pulling that thread found four such promises, each refusing in a way `except Bosl2Error` could not
catch: `texture=`, `cuboid(teardrop=...)`, `CapType.CIRCLE`, and `VNF.from_field` with a range —
all bare `NotImplementedError`, so not a `Bosl2Error` (E-1), and none naming an alternative (E-2).
**G-8** is the new rule, `Bosl2NotImplementedError` the new type (both bases, exactly as
`Bosl2ValueError` is), and `tests/test_unimplemented.py` the ratchet.

`texture=` is the substantial one: S-34 and S-35 specify textures as a working subsystem and the
*registry* is built — `texture("diamonds")` returns its tile — so what is missing is the
application, not the vocabulary. T37.

* **The per-end variants are unbuilt** (`rounding1`, `chamfer_angle`, …), which is B-3's
  duplication rather than a missing group — T31.
* **The façade's parameter duplication (B-3) is untouched.** A group removes three parameters from
  a signature that has forty; T31 is still the task that addresses the rest.

### Closed at T131, and three of the four had landed elsewhere

`Texturing` **is** built: T37 built `texture=` and T41 built it on the SDF backend, so the promise
the group would have been polish on is now kept, and the group is wired into the 5 façade
constructors taking the five parameters. The per-end variants and the façade's parameter
duplication both went to [T31](#t31--slim-the-façade). `EdgeSelection` is wired into the 2 façade
constructors taking `edges`+`except_edges`.

What was left was the **measure**. Every count in this section was written here rather than
asserted anywhere, which is how T40 and T42 came to claim 113 and 41 open option gaps against a
figure that had been zero for two tasks. [T131](#t131--the-group-wiring-nothing-counted) is the
gate, and running it found the two constructors this section's "both members" framing had hidden:
`teardrop` takes a chamfer and no rounding, `regular_ngon` a rounding and no chamfer, and neither
accepted the group that carries either one.

---

## T35 — Give every public callable an `Args:` section ✅

**Closes:** §12.2 item 7a (in part) · **Implements:** PLAN D-P4, DOC-2 · **Size:** M

**Landed: the 57 that blocked the ambient-resolution documentation.** `KNOWN_GAPS` in
`tests/test_ambient_docs.py` is empty, so all **498** facet parameters in the library now say that
omitting them inherits `use_defaults` — which was the point of G-4 and could not be finished while
97 of them had no `Args:` section to put the clause in.

**The measured debt is larger than the task assumed.** T35 was written as "57 callables"; those
were only the ones that also take a facet control. D-P4 has asked for a complete `Args:` since it
was written and nothing had ever checked, and the real figure is **313 public callables taking
1307 parameters and documenting none of them**. 256 across 38 files remain, as a per-file budget in
`tests/test_documented_arguments.py` that only shrinks.

**How they were written is the part worth keeping**, because the same job remains for the other
256. The first attempt harvested, for each parameter name, the most common description of it
elsewhere in the library. That is unsound and the output proved it immediately: it put a
polyhedron's insphere radius on `cylindrical_extrude`'s `inner_radius` and a cube-truss size on its
`size`, and it truncated every description that wrapped onto a second line. **A confidently wrong
docstring is worse than a missing one**, so that attempt was reverted whole.

What is sound is a *specific* counterpart rather than a popular one:

* **the same-named function elsewhere.** The SDF backend deliberately mirrors the CSG API (PAR-1),
  so `sdf.tube`'s parameters mean what `shapes3d.tube`'s do and its wording is the right wording.
* **the function a wrapper delegates to.** `pentagon` forwards to `regular_ngon`, so that is where
  its seventeen parameters are already described.
* **a small hand-written set for the genuinely universal names** — `fn`, `fa`, `fs`, `res`,
  `anchor`, `spin`, `orient`, `center`, `convexity` — which do mean one thing everywhere. Written
  out rather than harvested, because a name being *common* does not make its meaning uniform, and
  that is exactly the assumption that failed.

Those three covered 416 of 586 parameters. **The remaining 170, across 30 callables, were written
by hand after reading each function** — the hinges' `seg_ratio` and `clear_top`, the rabbit clip's
`compression` and `lock_clearance`, the SDF tube's eight per-end radius spellings, the
superformula's `m1`/`n1`/`n2`/`n3`. One of them, `knuckle_hinge(fill=)`, turned out to be accepted
and ignored (`_ = fill` in the body), which the docstring now says.

Two smaller things the generator had to be taught, each caught by verifying before writing rather
than by reading the result: a one-line docstring has nowhere to insert a section and has to be
reopened as a multi-line one, and `Args:` belongs *before* `Returns:`/`Examples:`, not appended at
the end.

**The remaining 256 landed too** (second pass). 439 descriptions written, and the method held: the
same-named counterpart and the delegation target covered what they could, and the rest came from a
vocabulary written **per module** rather than per name — because a name is reliably one thing inside
one module and demonstrably not across the library, which is what the reverted first attempt proved.
`distributors.py` alone repeated one vocabulary of 38 across fifteen functions.

**Reviewing the output still caught things a scan would not.** `quaternion_slerp(q1, q2, t)` came
out documented as "the second quaternion" and "the third", because the vocabulary assumed a `q0`
that only `absolute_distance` has; three varargs (`*diffs`, `**kwargs`) were invisible to the
generator, which read `args` and `kwonlyargs` only; and two properties ended up with an empty
`Args:` section whose sole parameter was `self`.

`tests/test_documented_arguments.py` is a plain assertion now rather than a budget: **every public
callable in the package documents its arguments**, and a new one that does not has nowhere to be
written down.

---

## T31 — Slim the façade ✅

**Closes:** §12.2 item 7 (second half) · **Needs:** T30 · **Size:** M

**Landed. 67 shared defaults moved from the backends into the façade signature**, which is what
B-3 has always asked for: the façade declares the default and forwards it, so an identical call
builds identical geometry on either backend. It did not. *Every* façade default was `None`, so the
backend's own default decided anything the caller left out, and the two backends could and did
disagree — `cuboid`'s `rounding` defaulted to `None` on CSG and `0` on SDF.

`test_the_facade_owns_every_shared_default` keeps them there, and 24 remain `None` for a reason,
in two groups named with it: `res` (an ambient control, so nothing set anywhere means the
backend's own facet default is the answer, R-7) and `anchor` on the cylinders and `regular_prism`
(the right value depends on `center`, so the backend computes it and no constant would be right).

**The task's own step 1 was wrong, and running it is what showed that.** It said to remove the
façade's `None`-dropping so that "the façade forwards everything it declares". I did, and 48 tests
failed: `res=None` reached the SDF backend and overrode its real default of 10 with nothing, and
`anchor=None` reached a constructor that cannot take it. The plan had it backwards. `None` is not
a value the façade owns and forwards — **SPEC D-4 defines it as "not supplied, decide for me"**, so
forwarding it overrides the backend's answer with the absence of one.

So there was never a third filter to remove. What there was is a façade that declined to decide
*everything*, which is why the backend's default always won. Fixing that is the F-P1 sweep, and
once the defaults are real the `None`-drop stops deciding anything for shared arguments: it only
passes through the genuine "decide for me" cases, which is D-4 working, not a filter. It is
`_forward()` now, with the two cases documented at the definition instead of a bare
`given_arguments`.

Two things fell out on the way:

* **`cube(edges=...)` was annotated `Sequence[float]`** where `cuboid`'s is
  `EdgeAtom | list[EdgeAtom]`. An edge selector is the anchor language (O-6b) and `cube` was the
  odd one out; `mypy` found it the moment `Anchor.ALL` became its default.
* **TASKS.md had five duplicated sections** — T30 through T34 each appearing twice, with `T33`
  marked done in one copy and open in the other. Editing a task by `text.index("## T30")` always
  finds the *first* copy, so once a duplicate existed every later edit updated one and left the
  other stale: the queue was lying about its own state. Removed, and
  `test_no_task_appears_twice` now guards it. The archived tasks' links had also dangled since
  T27 moved them out of this file; they point at `docs/tasks-archive.md` now.

**Still open:** the per-end variants themselves (`rounding1`, `chamfer_angle`, …) are still
declared one-by-one on ten constructors. Their *defaults* are the façade's now, which is the half
B-3 is about; the transcription that remains is the half a generated façade would remove, and that
was the original T31 alternative this project did not take.

---

## T32 — Close the two rules that only half-closed ✅

**Closes:** §12.2 item 6 · **Size:** S

**Landed.** Both rules were true of the surface a test walked and false everywhere else.

**C-21 on the geometry types.** `Path2D` and `Path3D` each carried three synonym pairs. BOSL2's
spelling survives in each (B2-3): `deduplicate`, `subdivide_path`, `resample_path`. Two details
that a blind delete would have got wrong — `subdivide` was not a pure duplicate, it carried a
`refine=` parameter that BOSL2's own `subdivide_path` has and this port had dropped, so `refine`
moved onto the survivor rather than disappearing with the wrapper; and the *fuller* docstrings,
with the `Args:` sections and the rendering examples, were on the spellings being removed, so they
moved across too. Deleting a synonym is not the same as deleting the code behind it.

`tests/test_shape_contract.py::test_no_public_class_carries_both_spellings_of_one_operation` now
walks **every public class reachable from the top level**, not one class family, which is what let
this sit closed and untrue.

**PLAN S-2.** 243 functions over 50 lines, the longest at 237, across 57 files. Retiring the rule
was the alternative and it is the wrong one: the rule is right, the code has simply never been held
to it, and a rule with 243 violations and no test teaches contributors that the document is
optional. So it becomes what every other backlog here already is — a per-file budget that can only
shrink, in `tests/test_function_length.py`. Per file rather than one total, because locality is
what makes it actionable: the failure names the file you are in, not a global counter you have no
way to move. A file with no row may not grow a long function at all.

Both guards were checked against negative controls rather than assumed: restoring one synonym fails
the first, and adding a 61-line function to a file with no budget row fails the second.

---

## T33 — Type the contract ✅

**Closes:** §12.2 item 8 · **Implements:** C-23 (new) · **Size:** M

**Landed.** 42 of 90 protocol members were typed; 63 are now, and the rest are a list that only
shrinks (`tests/test_contract_typing.py`).

C-20 required the contract to cover the whole object and said nothing about the cover meaning
anything, so 48 members arrived as `(*args: Any, **kwargs: Any)` — present by name, checked not at
all. That is worse than a missing member, because it reads as a promise: the method is found and
every argument is accepted, including the wrong ones.

**Both families were loose for the same reason, though one of them took a wrong turn to find out.**

* **The distribution family (16 members).** All four implementations inherit one `Distributable`
  mixin, so they agree exactly and there was nothing to bridge. Pure transcription.
* **The attachment family (7 members).** This looked like the harder case: PAR-3 asks a CSG-only
  feature to be *declared and refuse* on the SDF backend, those refusals are written
  `(*_args: Any, **_kwargs: Any) -> NoReturn`, and a loose implementation appears to force a loose
  contract. **I acted on that reading and it was wrong.** I gave all fourteen refusal stubs the
  real CSG signatures — which broke them, because a refusal must fire *however* it is called and
  `sdf_shape.attach()` then raised `TypeError` about missing arguments instead of the error that
  teaches (E-2); eight tests said so. Defaulting every parameter fixed that and drew 42 ARG002
  warnings for arguments a refusal never reads. Only then did I check the premise: `(*args: Any,
  **kwargs: Any)` **satisfies any protocol signature**, so the contract was always free to declare
  the real one. The stubs are back to the loose form, unchanged from before this task, and the
  protocol carries the types. The loose stub was a fact about the refusal, never a constraint on
  the contract — and reading it as one is what left the family unchecked.

The check that matters: `def with_boss(base: Solid) -> Solid: return base.attach(Anchor.TOP, boss)`
compiles, and the same call with `"top"` in place of the anchor is now a checker error where it
used to pass silently. That is C-20's own worked example, finally checked rather than merely
permitted.

The scan behind the ratchet is keyed by `Protocol.member`, not by member name — `rotate` is loose
on `Shape` and typed on `Flat`, and the first version keyed by name let one answer for the other.
The same collision as the bare requirement ids, in a third place.

---

## T36 — Give `text()` the anchor language ✅

**Closes:** §12.2 item 7b · **Implements:** PLAN O-6b, SPEC C-10 · **Size:** S

**Landed, and it was smaller than it looked.** The task was written expecting a design decision —
a text-specific enum, or folding the typographic spellings into `halign`/`valign` — because
`anchor="baseline"` seemed to mean something the anchor language has no member for.

**Reading the body settled it in one line.** `text()` computed
`v = valign if valign is not None else anchor`, so its `anchor` was never an anchor at all: it was
a **second spelling of `valign`** with a different default. Not a parallel vocabulary standing in
for a missing concept, just a duplicate of the parameter next to it — which is C-21's defect as
well as O-6b's, in the one place neither rule was looking.

So: `valign` carries the `"baseline"` default it always really owned, and `anchor` is
`Anchor | Sequence[float] | None` like everywhere else, applied to the finished text's bounding box
after the typographic alignment has placed it. `None` means "leave it where halign/valign put it",
which is the usual answer for text and what every existing call already gets — and no caller in the
package or the tests passed `anchor=` to `text()`, so nothing had to change. All nine 2-D façade
constructors take `placement=` now.

**One near-miss worth recording.** The test that documented this as an exception sat above two
other classes, and deleting it by "from here to the next `class TestFacets`" took
`TestEdgeTreatment` and `TestEdgeSelection` with it. Nothing in the suite noticed — the tests were
simply gone — but `test_every_enforced_by_target_exists` failed, because G-7 names one of the
deleted tests as what enforces it. **The registry caught a deletion the test suite could not**,
which is an argument for `enforced_by` that had not occurred to me when writing it.


## T37 — Build `texture=` ✅

**Closes:** §12.2 item 7c · **Implements:** SPEC S-34, S-35, G-1, G-9 · **Size:** L

**Built, for the cylinder family.** `cyl(texture="ribs", tex_reps=[12, 1], tex_depth=1.5)` returns
a watertight ribbed cylinder measuring 23 × 23 × 20 — the ribs standing 1.5 mm proud of a radius of
10, which is what the parameters say and what nothing checked before, because every call refused.

The mesh is built in pure Python and crosses to geometry once, at the end:
`textured_cylinder_vnf()` samples the side on a grid of one column per texture cell around and one
row per cell along, displaces each vertex radially by the texture's height there, and closes the
ends. **Both kinds of texture work**, which is the part S-34 actually asks for: a VNF tile is
rasterised to a height field first, so a caller passing `"dots"` (a VNF tile) and one passing
`"ribs"` (a height field) get the same treatment and never learn which they had.

Three things the work decided rather than assumed:

* **The facet controls own the roundness.** A two-cell texture would otherwise give a two-sided
  cylinder. `fn`/`fa`/`fs` raise the column count and each texture cell is repeated over as many
  columns as that takes, so the texture stays crisp and the curve gets smooth (R-1). A textured
  cylinder measures the same as the plain one it replaces, and follows `use_defaults(fn=...)`.
* **Omitting both `tex_size` and `tex_reps` decides rather than refuses** (D-4, P-1): the repeats
  come from the geometry, as many around as the circumference holds at the cylinder's own height,
  so one tile is roughly square. One tile around a whole cylinder is not a texture.
* **`Texturing` landed with it** (G-1). It is the cleanest group in the library by G-1's own
  measure — all five members travel together on every callable taking more than one — and it was
  the last to be built, because until now grouping them would have been polish on a promise
  nothing kept. `size` and `reps` are alternatives, so the group holds at most one and the pair
  cannot disagree (G-7).

**The length ratchet made this harder and was right to.** Adding `texturing=` pushed five
constructors past PLAN S-2, so the three group-resolution calls were collapsed into one that works
**on the forwarding dict itself** rather than beside it — the loose members are already listed
there, so resolving in place costs a constructor one wrapper instead of thirteen lines of
unpacking. `cube` and `cuboid` went from 53 lines to 28. That is **G-9**.

**What it could not fix, and what I did instead.** The five cylinder constructors are still 55
lines, of which **44 is the forwarding dict — one line per parameter**. That is B-3's transcription,
not a function doing too much, and the same thing the signature is. I raised `solid.py`'s budget
from 0 to 5 with the reason written at the entry rather than redefine the metric a third time: the
docstring and the signature already do not count toward it, and a rule that keeps shrinking to fit
stops measuring anything. It returns to 0 when the façade duplication does.

**S-35 closed in T39.** `textured_tile` already honoured its parameters; the **bottle caps did not** —
they accepted a `BottleCapTexture` and built a plain wall, and the module comment said so, which
makes it a documented silent wrong answer rather than an excuse for one (E-5). The named styles go
on the cap's outer wall now, inset so the knurl is cut *into* the nominal diameter rather than grown
outside it: a ribbed PCO-1881 cap measures the same across as the plain one and holds less material.
An unrecognised style raises, naming the registry's names (E-4), instead of falling back.

The guard is a scan rather than a list: every callable declaring `texture=` is built with and
without one and required to differ, and the scan walks the package, so a new declarer that ignores
it fails instead of joining quietly. That is what would have caught the caps.

**Still open:** the three remaining gaps in `tests/test_unimplemented.py`.


## T38 — Triage every requirement ✅

**Closes:** §12.2 item 3 (the last third) · **Needs:** T26 · **Size:** L

**All 275 requirements are triaged.** This is the number the registry was built to produce, and
until now it was 250 unknowns and a promise to look.

| | |
|---|---|
| **enforced** | 208 — a named test that walks the package and fails when the rule is broken |
| **reviewed** | 47 — judgements no test can make, each saying why |
| **unenforced** | 19 — mechanically checkable and simply unchecked, each naming its missing guard |
| **withdrawn** | 1 — S-26d, keeping its id per §13 rule 5 |

**The method mattered, because the obvious one is wrong.** A test that *mentions* a requirement is
not a test that *guards* it — that is exactly what T26 refused to infer, and doing the triage
confirmed the refusal was right. Three passes of evidence, each narrower than the last:

1. **A test whose own docstring cites the requirement.** 73 of the 250 — a deliberate claim, not
   proximity.
2. **…and which walks the package.** 39 of those 73. The other 34 cite the rule and exercise *one
   case*: `test_size_only_rect_tube_gets_a_wall` is a real test of P-3 at one call site, and P-3 is
   a rule about every call site. Those became `reviewed` or `unenforced` with the spot check named.
3. **Reading the remainder.** For the subsystem series a mechanical check did the work honestly:
   extract the symbols each requirement names, confirm they exist, and confirm tests exercise them
   — deleting the feature then fails the suite, which is what "enforced" has to mean. 46 of 63 came
   out fully covered; `S-22` came out one symbol short, and that symbol (`text3d`) is now a
   recorded gap.

**Even the citation evidence needed correcting by hand.** Of the 39 that passed both filters, about
a quarter were mis-assigned: `Q-6` ("every docstring example type-checks") pointed at a test that
checks CI *configuration*, and `B2-2` and `D-2` at scans covering one module of the surface they
claim. Twelve of the tests I named while correcting them **did not exist** — wrong file, wrong name,
or in one case a guard PLAN X-4 has always claimed and that has never been written
(`test_no_public_return_type_is_a_flag_selected_union`, now recorded as T-6d's gap). The validation
pass caught all twelve before anything was written, which is the only reason to run one.

**Two ratchets replace the one.** `UNTRIAGED_BUDGET` is 0 and stays as a gate: a new requirement
arrives untriaged and has to say what checks it before it can land. `UNENFORCED_BUDGET` is 19 and
only shrinks — the work list is §12.2 item 3a, and T39 is closing it.

---

## T39 — Close the nineteen ✅

**Closes:** §12.2 item 3a · **Needs:** T38 · **Size:** M

**16 of 19 closed**, by three scans rather than nineteen fixes:

* **`tests/test_signatures.py`** — one pass over the public signatures closing six rules: P-5, D-1
  and T-9a (keyword-only past the subject argument, 114 ratcheted), D-2 (three required parameters,
  8 ratcheted), R-P1 (the facet controls' spelling, clean) and O-6b (anchors in the anchor
  language, clean after one fix).
* **`tests/test_code_hygiene.py`** — S-3 (TODO comments and stubbed bodies), L-2 (legacy `typing`
  spellings), T-9 (dynamic globals) and T-6d (flag-selected return unions). All four clean, so none
  has a budget.
* **`tests/test_declared_surface.py`** — the claims the package makes about itself: C-6 (the
  passthrough allowlist names real attributes), L-4 (the dependency list matches the plan), O-5
  (spec objects are frozen) and A-5 (no wildcard re-export).

**Writing a check you expect to pass is still worth it**, which is the case these made four times:

* **`text3d` took `anchor: str = "baseline[-1,0,-1]"`** — the same defect `flat.text()` had until
  T36, sitting in `shapes3d/extrusions.py`, which has no `__all__`, so the scan's first version
  skipped the module entirely even though `text3d` is a *top-level export*. Widening the scan to
  resolve the lazy export table to where each name is **defined** rather than re-exported is what
  found it. `valign` carries the typographic half now and the geometry is unchanged.
* **Six `typing.Union` aliases** survived L-2 — and five were the *same* `Shape2DLike` alias copied
  into five modules, of which **only `base.py` imported the names its own copy referenced**. They
  are one definition now.
* **`ScrewSpec` is not a frozen dataclass**: an 87-line constructor that parses a trade name, so it
  is the one named exception rather than a decorator away.
* **`roof` is in the native passthrough allowlist and not on the pip wheel** — an app-only op, now
  named as such, which is why the render tests skip rather than fail.

**And the prefix collision bit a third time, in my own data.** `SPEC-S-2` ("every shape and mesh
reports its bounds") has carried **`PLAN-S-2`'s note** — about functions over 50 lines — since T26,
because that task's confirmed-enforcement table was keyed by the *bare* id and `S-2` matched
whichever entry came first. It is enforced by `test_bounds_contract.py`, and has been all along.
The collision the prefixed ids exist to prevent, landing in the data written to record it.

**One rule was scoped rather than satisfied.** D-2 ("three required parameters is never
acceptable") reads under §8.1's argument tiers, which are about what is being *made*; applied to
every exported callable it flags `slerp(a, b, t)`, which is three operands and not a constructor
with two parameters too many. The check covers callables that return geometry, which is the frame
the rule argues in and what its own examples are.

**S-35 and PAR-4 followed, and both found live defects.** S-35's was a bottle cap that accepted a
texture style and built a plain wall. PAR-4's was sharper: the two backends' *shapes* had been
compared since the matrix was written, and their *options* never — so 176 options one backend has
and the other lacks were invisible, and `tube(outer_radius1=8)` **built on CSG and refused on SDF**,
whose `outer_r1` is the same option under another name. A test asserted that refusal as correct
behaviour. The missing options are honest debt and are ratcheted per shape; a missing *translation*
is not, and has no budget, because it tells a caller the backend cannot do something it can.

**One remains**, and it is not a missing check: X-3 asks that every new public callable arrive with
three tests, which is a count a reviewer makes and no scan can — the minimum-argument third of it is
enforced (Q-4). `UNENFORCED_BUDGET` is 1.


## T40 — Close the SDF option gaps ✅

**§12.2 items 10 and 11. PAR-4, PAR-5, S-2b, C-21, B2-3.**

T39 measured parity per *option* for the first time and found **176** the SDF backend lacked. This
closes **63** of them, and the interesting result is not the number:

**Not one of the 63 needed a distance field anyone had to invent.**

| What | How many | Why it was missing |
|---|---|---|
| `spin`, `orient` | 38 | Never written. A rotation about Z and a rotation of +Z onto a direction are exact in a field. |
| `center` | 11 | Not a shape option — `anchor` spelled as a boolean. |
| alias forwarding | 14 | `cube` is `cuboid`; `cylinder` and `zcyl` are `cyl`. Each SDF alias had its own field and passed nothing on. |

`_place(shape, offset, spin, orient)` applies the three in the order `_finish3` does on the CSG
side, and every SDF constructor's tail now goes through it. Nine of them declared `spin`/`orient`
and ignored them in the first pass — caught by `ruff`'s ARG001, the same silent no-op T39 had just
fixed in the bottle caps, which is the argument for keeping that rule on.

**113 remained after this task**, and they were the honest ones: the cylinder family's
`texture`/`tex_*` (a textured field is not a mesh with a texture applied to it, so B-5 forbids the
cheap route), and the chamfer geometry variants `chamfer_angle`, `from_end`, `extra`, `clip_angle`,
`teardrop`. T41 and T42–T48 closed every one and T63 the last two, so the measure
`tests/test_option_parity.py` takes has read **zero** since. This section still said "113 remain"
at T130, two tasks after the figure went to nothing: the design note's figure is kept true by a
test and the task log's was not.

### What writing the tests found

**Three defects in `shift=`, every one of which a symmetric test case would have passed.**

1. The SDF backend sheared from the **bottom face** where CSG shears about the **mid-plane**
   (`x' = x + shift_x * z / length`, on a cylinder spanning `-h/2 .. h/2`), so it built the same
   lean half a shift from where CSG built it. The *relative* offset — the thing the option is
   defined as, and the thing anyone would check — was correct.
2. The reported box was widened by the **whole** shift at **both** ends, when each end disc slides
   half a shift and carries its own radius: a 10-wide solid reported 13 wide.
3. `_AXIS_LEAN`, which carries `shift` through the rotation that turns a `cyl` into an `xcyl`, had
   **every sign inverted** in its first version. `shift=[3, 3]` on a symmetric cone passes with the
   signs backwards. Every case in the tests is asymmetric for that reason.

**And the negative controls found that a bounds comparison can only see two of the three.** An SDF
shape's `bounds()` is the box it *declares*, not a measurement of its field: putting defect 1 back
moves the geometry three units and leaves the reported box — and the cross-backend bounds test —
untouched. Closing it took a test that asks the *field* where the material is, sampling either side
of each end disc through the numeric mock. That is a limit on how far a bounds comparison can reach
on this backend generally, not a fact about `shift`, and it is the reason every guard in this
session gets its defect planted rather than being trusted because it passes.

**And `center=` was written in eleven places, in three spellings and two contradicting
precedences.** BOSL2's rule is `anchor = center==true ? CENTER : center==false ? uncentred :
anchor` — `center` wins. Seven sites do that (six through a private helper, one spelling it out).
The other four spelled it inline as `use_anchor = anchor; if use_anchor is None: ...`, which lets
`anchor` win — **while their own docstrings said "center: if given, overrides anchor"**. `cyl(height=10, radius=5, anchor=TOP, center=False)` sat on its top
face with the documentation beside it saying it would sit on the bottom one. That is E-5's silent
wrong answer, and it survived because the rule had no single home to be right in.

It has one now: `pybosl2.groups.resolve_center_anchor`. `centred` and `uncentred` are named at each
call site rather than defaulted, because the CSG backend anchors with `Anchor` members and the SDF
backend with the raw direction vectors of `pybosl2/sdf/_constants.py` — that vocabulary was the
only thing that ever differed between the two, which is why one function can serve both.

### Two more the guards caught on the way

**A test asserted the `shift` defect as correct behaviour** — the fourth this session.
`test_oblique_cone_top_lands_at_shift` required the top to land at the *full* shift with the bottom
left on the axis, which is what the SDF backend did and what CSG has never done. It is
`test_the_ends_slide_half_a_shift_each_way` now.

**B-9's no-op carve-out was dropping a request.** A falsy value is normally nothing to honour —
`prismoid(rounding=0)` is "no rounding", and refusing it turned `RingHook` away from the SDF
backend for nothing. But where the façade's default is `True`, `False` is the caller turning
something *off*: `cuboid(trimcorners=False)` leaves the chamfer running past the corners, and the
SDF backend trims them regardless. It was being dropped in silence — the wrong answer arriving
*through* the guard against false alarms rather than around it. `_is_no_op` now takes the façade's
default and only calls a falsy value nothing when the default is falsy too. Two parameters in the
whole façade have a truthy default a backend lacks, and both of them are this one.

**And `spin=` had been this rule's worked example.** `test_an_argument_the_backend_cannot_honour_is_
refused_not_dropped` used `cube(10, spin=45)` as its CSG-only option; T40 built it, so the test
needed a gap that is still a gap (`cuboid(p1=, p2=)`). Worth noting because the example was
carrying an implicit claim — that `spin` was CSG-only — which was never true. It was unwritten.

### Recorded rather than fixed

A shape that is **round about Z reports a looser box after a spin that cannot move it**:
`sphere(spin=30)` says 27.3 across where it is still 20. `PyShape.rotate` recomputes the bound as
the axis-aligned box of the rotated *corner box* — exact for a cuboid, loose for a disc. The field
is untouched: rotating `|p| − r` gives back `|p| − r`, and only the stored bound grew. It is
pre-existing in `rotate` and became reachable when spin reached these shapes (S-2b).

`ROUND_ABOUT_Z` lists them and `test_a_spin_about_z_leaves_a_round_shape_where_it_was` fails when
the list goes stale, so a shape comes off it rather than sitting there as an excuse. Fixing it
means giving `rotate` a bound that tracks the shape rather than its corner box, which is its own
task and touches every rotated shape, not just these.


## T41 — Build `texture=` on the SDF backend ✅

**§12.2 item 12. PAR-4, PAR-5, S-34.**

The five texture options were 25 of the 176 gaps, and T40 left them as the honest remainder with a
reason attached: *"a textured field is not a mesh with a texture applied, so B-5 rules out the
cheap route."* Three documents said it — that §12.2 row, `docs/design/sdf-csg-compatibility.md`,
and PAR-4's own note.

**All three were written by reading the CSG signature rather than the CSG code.**

`textured_cylinder_vnf` has no texture primitive either. It reduces a texture — a named height
field, a rasterised VNF tile, or a caller's own array — to a **grid of heights in 0..1**, and only
then places a vertex per cell pushed out radially by `depth * h`. The displacement map exists
before either backend sees it. There was nothing to convert and no backend to cross; the work was
evaluating the same map at every point instead of at sample points.

The claim the tests make is exact: **the field is zero at every vertex the mesh is built from**,
for all 21 registry textures. Not close — zero. Both read the same tile, the same repeat counts
and the same radius formula.

### What made it affordable

* **The repeats are folded, not unrolled.** A texture repeating 20 times around and 4 along would
  be a 480-column grid written out. It is periodic, so `atan2(-sin(n·θ), -cos(n·θ))` recovers
  `frac(n·θ/2π)` exactly, and `sin`/`cos` of a multiple angle come from the Chebyshev recurrence
  on `x/r` and `y/r`. The tree is the size of one *tile*, whatever the counts are.
* **Interpolation is a sum of hats.** `max(0, 1 − |t − c|)` is a triangular basis function, so
  `Σ h[c]·hat(t − c)` is linear interpolation with no comparison operator — which matters, because
  libfive gives `min`, `max` and `abs` and no `if`. Zero-height cells drop out of the sum.
* **`_AXIS_LEAN` is read backwards.** `xcyl` is a `cyl` turned, and on the CSG side that is
  literal — it builds a `cyl` and rotates the result. A field has nothing to rotate, so the angle
  goes into the cylinder's own frame instead, using the same table `shift=` reads forwards. One
  rotation written down once, rather than two derivations that can disagree.

A tile past ~1600 cells refuses and names what to do; the largest in the registry is `rough` at
32×32, so no named texture reaches it.

### What the guards found

**`default_tex_reps` was written twice for one turn.** "Repeat the tile so one comes out roughly
square" is the D-4 answer when the caller gives neither `tex_size` nor `tex_reps`, and it existed
once in the CSG `_textured_cyl` and once in the SDF one — the same duplication, in the same shape,
as `center=` in item 11, and the same way two backends come to answer one undecorated call with
two different surfaces. It lives in `pybosl2.textures` now.

**And the test written to catch that sampled zero points.** The first and last grid rows sit on the
rims, where the slab term is zero whatever the texture does, so the sampler skips them — but the
undecorated case repeats a one-row tile *once* along, which is a two-row grid whose only rows are
those two. The loop ran zero times and reported a pass. It went green with the SDF backend's
default replaced by `[1, 1]`, which is the one thing it existed to catch.

Planting the defect found it; running the test did not. The helper now refuses to report a pass it
did not measure, and the case uses a texture with rows between the rims. **A test that measures
nothing looks exactly like a test that passes** — which is the argument for the negative control
being part of writing a guard rather than a thing done afterwards if there is time.

### And a name that reached two different things

`texture` was a top-level export — BOSL2's function that builds a tile — **and** the module holding
the texture machinery. Python binds a submodule onto its package as an attribute when the submodule
is imported, and that wins over the package's own lazy export table:

```python
from pybosl2 import texture  # the function
from pybosl2.texture import TEXTURES  # ... and now `pybosl2.texture` is the module
```

So `from pybosl2 import texture` returned the function or the module depending on import order.
It survived every test that imported one way, and came out when a *new* test module imported the
other way and two unrelated tests three files later started calling a module. C-21 exactly — one
name, two things — and the one case in the package where the language decides which you get rather
than the library.

The module is `pybosl2.textures` now; the function keeps BOSL2's spelling (B2-3), it being the half
a caller reads. Exactly one name in the package collided, which is why the guard is a plain
assertion and not a budget.


## T42 — Close the cylinder rim options ✅

**§12.2 item 14. PAR-4, PAR-5.**

`chamfer_angle`, `from_end` and `extra` — each an overall/bottom/top triple — across the five
cylinder spellings: **45 of the 88 gaps, and one implementation.** `cylinder` and `zcyl` *are*
`cyl`; `xcyl` and `ycyl` are the same field about another axis. Counting per option and per shape
is what made it look like 45 things to do. `cuboid(p1=, p2=)` followed, 2 more. **88 → 41.**

The chamfer plane had been hard-coded to 45° — `(qu + qv + c)/√2`, with the angle nowhere in it.
BOSL2 states a chamfer either as its radial leg with an angle (`from_end=False`) or as the cut's
own length split by that angle (`from_end=True`); the general plane through `(−dx, 0)` and
`(0, −dy)` covers both, and reduces to exactly the old expression when `dx == dy`, so the default
case is unchanged by construction.

`extra=` unions a straight stub of that end's radius past the end, the way CSG does — changing
neither the length nor the anchoring, which is the part worth a test.

### A third instrument, and a third defect

The CSG backend states a cylinder's rim as a **2-D profile it revolves**, which gives an exact
question: *is the field zero at every vertex of that profile?* On a taper it was not.

**BOSL2 puts a treated rim's inner endpoint at the nominal end radius and runs the wall from there
to the other end's endpoint.** So a chamfered cone's wall is not the line through its two nominal
corners. This backend measured against that nominal line and built a different cone from the same
call — 0.39 mm out on an 8→4 taper with a 2 mm chamfer, and the same for a rounding. It had been
wrong since the rim treatment was written.

Neither instrument used before could have found it:

| | why it is blind here |
|---|---|
| cross-backend `bounds()` | the box is set by the widest ring; the wall between the rims never touches it |
| the field-probe at mesh vertices (T41) | those are on the *texture*, not the rim, and every case was a plain cylinder |
| a plain cylinder, any test | the wall is vertical and an axial inset cannot move it — the two constructions coincide |

Three defects across T40–T42, three instruments, and **each was invisible to the other two.** That
is the argument for asking what a check *cannot* see before trusting that it passed.

### And the worked example went stale for the second time

`test_an_argument_the_backend_cannot_honour_is_refused_not_dropped` used `cube(10, spin=45)` as
its CSG-only option until T40 built `spin`; T40 repointed it at `cuboid(p1=, p2=)` and T42 built
that. **Neither was ever CSG-only** — both were unwritten, and naming one in the test quietly
asserted otherwise. What B-9 governs is the refusal, not any particular gap, so the example is now
picked from whatever the parity budget still counts and is expected to keep moving.

### What remained

41 gaps at the time: `rect_tube`'s tapered form (15), `prismoid`'s edge treatments (6),
`teardrop`'s cap and chamfer (5), `teardrop`/`clip_angle` on the cylinders (10), `trimcorners` (2),
`regular_prism`'s `shift` (1), and `cuboid`/`cube`'s `teardrop` (2, which raises
`Bosl2NotImplementedError` on CSG too). `teardrop`/`clip_angle` was the interesting one: a rounding
clipped at an angle is a **non-convex** corner — the arc runs to the clip angle and then goes
straight to the cap — so it is a union of two regions rather than one expression, unlike everything
closed before it. T43–T48 closed all 41 and T63 the last pair; the option-parity measure has read
zero since, and this section still said "41 gaps" at T130.

### And the rule this task wrote down was backwards

The reading above — that BOSL2 puts a treated rim's inner endpoint at the nominal end radius and
runs the wall from *there*, so "a chamfered cone's wall is not the line through its two nominal
corners" — was taken from this library's own `cyl_profile`, not from BOSL2. It *is* that line, to
the last digit. The 0.39mm this task measured was real and its sign was inverted: the SDF backend
was moved onto the CSG construction, `_wall_line_sdf` grew two per-end insets to tilt the wall to
match, and T126 and T127 then refined the agreement between two backends that were both wrong.
See [T130](#t130--the-rim-that-was-measured-against-the-wrong-wall).


## T43 — Give `prismoid` its edge treatments ✅

**§12.2 item 15. PAR-4, PAR-5, S-2b.**

Six options, refused with a docstring caveat saying that "deriving an exact SDF for a *tapered*
box's independently-radiused vertical edges was out of scope".

**No derivation was needed, because the CSG backend does not derive one either.** It builds the
two end cross-sections and takes their **convex hull** — and a hull's slice at height *t* is the
Minkowski blend `(1−t)A ⊕ tB`. For these shapes that blend is the same shape again:

* a rounded rectangle is `box ⊕ disc`, and Minkowski addition distributes → the slice is a rounded
  rectangle with the half-size **and** the corner radius each linearly interpolated;
* a chamfered rectangle is an octagon whose support function is linear in the size and the
  chamfer → likewise.

So the cross-section is *exact*. The only approximation left is the one this function already
carried: measuring across a taper is not the Euclidean distance to it, though the zero set is
right. **A caveat that says a thing is out of scope is a claim like any other**, and this one had
never been checked against the code it was deferring to.

### The bound was wrong again, in the same way

`shift` moves the **top** section only, and the bound added it to the **bottom** half-size —
reporting a 28-wide box for a solid 20 wide. That is the defect `cyl` carried until T40, in a
second shape. Twice is a pattern, and the cause is structural: every SDF constructor writes its
bound *beside* its field by hand rather than measuring one from the other, so a bound is only as
good as whoever last read the formula next to it.

### Three of five negative controls went green

The first test asked whether every point of the hull's own cross-section is inside the field, and
whether the field's boundary touches it. Both pass **with `rounding=` ignored altogether** — a
plain box contains every rounded version of itself, and the rounded shape touches the box along
its flat edges, which is where the "boundary is touched" check lands. The rounded corners are
interior, and interior points were exactly what the test skipped.

What separates them is the **sharp corner the treatment cuts away**, whose distance outside is
known in closed form: `r(√2 − 1)` for a rounding, `c/√2` for a chamfer. Both linear in the amount,
so asserting the *value* rather than the sign also pins the interpolation between the two ends —
which is what caught the two "not interpolated" controls.

**Containing the right shape is easy if you are simply too big.** Every parity check of this kind
needs the other half, and it is not the half that comes to mind first.

### And four tests asserted the gap as correct behaviour

The fifth instance this session. `test_the_facade_carries_prismoid_edge_treatments_and_refuses_them_on_sdf`
did what its name says, with the docstring *"The SDF prismoid has no exact form for a tapered box's
radiused vertical edges"* — the same claim the constructor's own caveat made, and wrong for the
same reason. **A test that pins a gap in place is only as good as the reason it cites**, and this
one outlived its.

`test_a_real_treatment_is_still_refused` was the other half of B-9's zero-is-not-a-request pairing
and used `prismoid(rounding=5)` as its still-refused example. Like B-9's own worked example, it now
takes one from whatever the parity budget still counts — the third such example to go stale as the
gaps close, which is what it looks like when a suite's examples are drawn from a shrinking list.


## T44 — Build `rect_tube` from the two prismoids it is ✅

**§12.2 item 16. PAR-4, PAR-5, S-2b, C-21. 35 → 20.**

Fifteen arguments, and **every one an argument of the two prismoids the shape is made of.**
`rect_tube` is an outer prismoid with an inner one taken out of it — on both backends — so once
T43 gave the prismoid its taper, shear and edge treatments, there was nothing left to write but
the subtraction.

What there *was* to write was somewhere to put the eighty lines of rule that get from its
twenty-odd arguments to those two shapes: an outer size or a bore plus a wall, either deriving the
other; per-end sizes falling back to the overall one; bore roundings derived from the outer ones
set back by the wall unless named, and cancelled by a chamfer on the same corner.

**This was the third time the same duplication was about to be created.** `center=` ended up in two
contradicting precedences (T40); `default_tex_reps` answered one undecorated call two ways (T41).
It went to `pybosl2._helpers.resolve_rect_tube` instead.

### The bound was wrong for the third time — and the second attempt was wrong in a new way

| attempt | what it said | why it was wrong |
|---|---|---|
| original | bottom half-size + the whole shift | 28 wide for a solid 20 wide |
| T43 | the wider end, symmetric about the origin | a sheared solid is not centred |
| T44 | measured from the eight corners | — |

T43's fix corrected the magnitude and kept the box **symmetric**, which holds only when one end
dominates in both directions — and T43's own tests used exactly that case, so they passed. Three
attempts at a four-line formula, two of them wrong. The cause is structural: every SDF constructor
writes its bound *beside* its field by hand rather than measuring one from the other.

### Two of six negative controls went green, for one reason

Building the bore **without the shear**, and deriving the bore's rounding **without the wall
set-back**, both left the suite green. Both are invisible to a bounding box (which is the outer
prismoid's), to a wall probe on the axis (the shifted centre stays inside the bore either way),
and to anything that never asks about the hole's own corner.

**The tests were all looking at the outside of a shape whose subject is the inside.**

### And two more tests asserted a gap as correct behaviour

`rect_tube(size=20)` with nothing said about the bore raised on the SDF backend and has always
built on CSG — an outer size alone means "just make it a tube", with a 1 mm wall assumed (P-3).
`test_sdf_solid_rejections_say_what_to_pass` asserted the refusal. Sharing the resolver fixed it
by construction; the test had to be repointed.

And B-9's worked example went stale for the **third** time: `spin=` (T40), `cuboid(p1=, p2=)`
(T42), `rect_tube(size1=)` (T44). Not one of the three was ever CSG-only — all three were
unwritten, and naming one in a test quietly asserted otherwise. It is `cyl(teardrop=)` now, and
that is the last kind left: a rounding clipped at an angle is a non-convex corner, so it is the
first gap on that list whose reason is about the field rather than about nobody having written it. Closing them
took a probe at the bore's edge on the side the shear moves it toward, and one at the bore's own
sharp corner — the latter asserted against `max(outer, −bore)` from both closed forms, because
with a thin wall the *outer* surface is the nearer of the two there and an assertion naming only
the bore would have been checking the wrong number.


## T45 — Clip the fillet ✅

**§12.2 item 17. PAR-4, PAR-5, E-5. 20 → 10.**

Ten gaps: one option pair (`teardrop=`, `clip_angle=`) on the five cylinder spellings. **The first
that was different in kind.**

Everything closed on this backend before it was an intersection of convex pieces. A fillet clipped
at an angle is not — the arc runs from the wall down to the clip angle and then goes *straight* to
the end face, leaving a concave vertex where the two meet. It is the full fillet **unioned** with
the wedge between the chord and the end face: `min` of two expressions rather than `max` of
several.

### `teardrop=True` was a one-degree teardrop

`bool` is a subclass of `int`. `cyl_profile` tested `isinstance(teardrop, (int, float))` before
ruling the flag out, so `True` was read as **the angle itself** — a 1° teardrop where the flag
means 45. A rounding with a flat too small to see.

```python
>>> cyl_profile(8, 8, 20, rounding1=2, rounding2=2, teardrop=True)[1]
[6.035, -10.0]     # ... which is teardrop=1
>>> cyl_profile(8, 8, 20, rounding1=2, rounding2=2, teardrop=45)[1]
[7.414, -10.0]     # ... which is what the flag means
```

Nothing caught it because the shape still builds, still looks round, and **its bounding box is
identical either way**. It took writing the rule down somewhere both backends could read it
(`effective_clip`) to notice that the two spellings of "yes" disagreed — the fourth time this
session that sharing a rule found the rule was wrong.

### The profile probe was blind in the middle

`_worst_on_profile` sampled the profile's **vertices**, and everything about the clip flat except
its two endpoints lives in its *interior*. Two of six negative controls passed:

* the wedge's depth wrong (`sin` for `cos`) — invisible at both endpoints;
* its union turned into an intersection — likewise.

It samples the midpoints of **straight** segments too now: the end faces, the wall, and the clip
flat. Chords of the arc are excluded, because a chord sits inside the true circle and that is
faceting rather than a defect. A strictly better instrument for every shape it checks, not only
this one.

### And B-9's worked example went stale a fourth time

`spin=` (T40) → `cuboid(p1=, p2=)` (T42) → `rect_tube(size1=)` (T44) → `cyl(teardrop=)` (T45).
**Not one of the four was ever CSG-only** — all four were unwritten, and naming one in a test
quietly asserted otherwise. Each time it surfaced as a confusing `DID NOT RAISE` three tests away
from the thing that changed.

`test_the_examples_here_are_still_gaps` now reads the *measured* gap table and fails with "both
backends build them now: [...]. Pick another from the budget." A list of examples drawn from a
shrinking set needs something that notices when the set moves out from under it.

### What remains

10 gaps: the `teardrop` *shape*'s own cap and chamfer options (5), `trimcorners` (2),
`regular_prism`'s `shift` (1), and `cuboid`/`cube`'s `teardrop` (2) — the last of which raises
`Bosl2NotImplementedError` on the CSG backend too, so it is a feature neither backend has rather
than a parity gap.


## T46 — The teardrop's own ends ✅

**§12.2 item 18. PAR-4, PAR-5, C-21, B2-1. 10 → 5.**

`cap_h1`, `cap_h2`, `chamfer`, `chamfer1`, `chamfer2` on the `teardrop` shape — `prismoid`'s
argument for the third time. The CSG backend hulls a chain of cross-sections, so the section runs
**piecewise-linearly** along the axis, and a chamfered end is one more station in that chain: set
in by the chamfer, and smaller by it in *both* the radius and the cap. That is what makes the end
a bevel rather than a step.

A teardrop section is convex, and each of its three features — the disc, the two roof planes, the
cap — has a support function linear in the radius and the cap height, so the blend of two of them
is another one with both interpolated. `teardrop_stations` is shared with the CSG backend, the
fourth such rule after `resolve_center_anchor`, `default_tex_reps` and `resolve_rect_tube`.

### The finding is a limit, not a slip

The cross-section check verifies the field against the CSG backend's own outline builder — but **at
the stations `teardrop_stations` computes.** A defect in the stations themselves is invisible to
it: the expectation is derived from the thing under test.

Planting *"the chamfer does not lower the cap"* left **every test green**, including the
cross-backend box, because the middle station still carries the full cap and the box does not
move.

**And sharing the function does not fix it.** A shared defect moves both backends together, so no
parity check can ever see it. That is the limit of the instrument this session has leaned on
hardest.

What covers it is one test that writes the rule out and asserts it directly:

```
front chamfer 1.5 → station at y=-10, radius 6.5, cap 5.5
                    (set in by 1.5, smaller by 1.5 in both)
```

Not a derivation, just the rule — but it fails when the code stops obeying it, which is what a
comparison between two things obeying the same wrong rule cannot do. **Every "both backends agree"
check needs one of these beside it.**

### The staleness guard earned its keep on its first outing

T45 added `test_the_examples_here_are_still_gaps` because B-9's worked example had gone stale four
times, each as a confusing `DID NOT RAISE` three tests away from the change. This run it fired for
real and said which:

```
assert not ['teardrop(cap_h1=)', 'teardrop(chamfer=)']
```

**The pool is nearly empty now** — three options left that one backend builds and the other
refuses, and two more that neither builds. When the last goes, that test and the ones it guards
should be *deleted* rather than kept limping: B-9 will be enforced by there being nothing left to
refuse.

### What remains

5 gaps, none of them "nobody wrote it": `trimcorners` (2, per-corner edge selection on a chamfer),
`regular_prism`'s `shift` (1, needs shear in `polygon_prism`), and `cuboid`/`cube`'s `teardrop`
(2), which raises `Bosl2NotImplementedError` on the **CSG** backend too — a feature neither backend
has rather than a parity gap.


## T47 — `trimcorners`, and the instrument that was there all along ✅

**§12.2 item 19. PAR-4, PAR-5, B2-1. 5 → 3.**

Two gaps. **The finding is the instrument, not the option.**

Every cross-backend check written in T40–T46 was one of two things:

| instrument | what it compares | the hole in it |
|---|---|---|
| `bounds()` on both backends | two analytically computed triples | a box cannot see the shape inside it |
| field vs. a CSG-side builder | `cyl_profile`, `rect_path`, `teardrop_stations` | cannot see what the backend does with what it builds |

**`PyOpenSCAD.mesh()` returns real vertices, and has all along.** The strongest available statement
is simply: *is the field zero at every vertex of the mesh the other backend produces?* I had said
earlier in this session that meshing wasn't available — that was true of the **SDF** side (no
libfive here) and I never checked the CSG side, which can.

### What it settled

No box could distinguish `trimcorners`: the trimmed and untrimmed chamfered cubes have the **same
bounding box** and differ by one vertex out of 24 — the point where three chamfer planes would
otherwise meet. This backend had been building the **untrimmed** solid for a uniform chamfer, with
no way to say so, while CSG trims by default.

The trim is one more plane, `x + y + z = Σhalf − 2c`, read straight off those vertices at four
chamfer sizes.

### And it corrected a wrong guess in the same sitting

The flag reads as though it should apply to a rounding too — BOSL2's own edge-mask code picks a
sphere for the corner when set and three intersecting cylinders when not. But:

```
cuboid(rounding=2, trimcorners=True ).mesh()   ┐ byte-identical,
cuboid(rounding=2, trimcorners=False).mesh()   ┘ at every facet count checked
```

The first version honoured it there, and would have made the two backends disagree on a call they
already agree on. **A plausible reading of the source lost to a measurement of the output**, which
is the same shape as every other finding in this run.

### The pool of refusal examples is down to one

The staleness guard fired again, naming `cube(trimcorners=)` and `cuboid(trimcorners=)`. Three
tests had to be repointed and **one had its premise removed entirely**:
`test_turning_something_off_is_a_request_the_backend_has_to_honour` needed a façade argument with
a *truthy* default that a backend lacks, and `trimcorners` was the only one — two parameters, both
it. There is now no end-to-end call that reaches that branch of `_is_no_op`.

It is a unit test of `_is_no_op` now, saying so. **A unit test that admits what it is beats an
integration test that quietly stopped being one.**

`regular_prism(shift=)` is the last option one backend builds and the other refuses.
`cuboid`/`cube`'s `teardrop` is unbuilt on *both*, so it cannot stand in as an example of a
refusal. When that last one goes, these tests should be **deleted** rather than kept limping —
B-9 enforced by there being nothing left to refuse is the outcome the rule is for.

### Where the parity work stands

**176 → 3.** What closed them was almost never a distance field somebody had to invent; it was
reading what the CSG backend actually does, which more often than not turned out to be "reduce it
to something simple and then build that". The three left are `regular_prism`'s `shift`, and
`cuboid`/`cube`'s `teardrop` — which raises `Bosl2NotImplementedError` on the CSG backend too, so
it is a feature neither backend has rather than a parity gap.


## T48 — The last option gap ✅

**§12.2 item 20. PAR-4, PAR-5, S-2b. 3 → 2, and neither of the two is a parity gap.**

`regular_prism(shift=)` was not a port of the shear — it *is* the shear: the same 4×4 matrix the
CSG backend applies, to a shape in the same frame. What needed reading was **which convention**:

| shape | shear about |
|---|---|
| `cyl`, `regular_prism` | the **mid-plane** — bottom `−shift/2`, top `+shift/2` |
| `prismoid`, `rect_tube` | the **bottom** — only the top moves |

BOSL2 uses both, and the matrix is the only place that says which.

### Two defects came out of it, and neither was about the shear

**The box.** `multmatrix` recomputes it as the transform of the *old box* — the old corners
carried along. Right for a plain prism, too wide for one whose rims are treated: a rounded prism
does not reach full radius at its end faces, and those are exactly the points a shear carries
furthest. 14 wide for a solid 13.2 wide. A loose box is **safe** — it contains the solid, and an
SDF's box is the domain it gets meshed over — which is why it had to be asked about rather than
waited for.

**The anchor, which was measured on the wrong thing entirely.** This backend anchored a regular
prism on its *polygon hull*; the CSG backend anchors it on its **circumscribed cylinder**. So
`regular_prism(sides=6, anchor=BACK)` placed the shape 0.67 mm apart on the two. A hexagon reaches
its circumradius towards a vertex and less towards a face, and BOSL2 anchors a regular prism the
way it anchors the cylinder it is cut from (B2-3).

Pre-existing, nothing to do with `shift` — and **invisible until a test used an anchor other than
`CENTER`.** A sheared hull is still symmetric about the origin, so the centre anchor cannot tell
the two measurements apart. It was the fifth of six negative controls that exposed it: planting
"the anchor follows the shear" left the suite green.

### 176 → 2

The parity measure that opened this run found 176 options one backend had and the other did not.
Two are left, and **neither is something one backend can do and the other cannot**:
`cuboid`/`cube`'s `teardrop` raises `Bosl2NotImplementedError` on the CSG backend as well.

That empties `tests/test_backend_matrix.py`'s refusal examples, exactly as T45 predicted when it
added the staleness guard — and this commit acts on it rather than repointing them a seventh time.

| was | is |
|---|---|
| `test_an_argument_the_backend_cannot_honour_is_refused_not_dropped`, on a real CSG-only option | a test of `refuse_unhonoured` itself, on a synthetic constructor |
| `test_a_newly_reachable_option_builds_on_csg_and_refuses_by_name_on_sdf`, parametrised over gaps | `test_no_option_is_left_that_one_backend_builds_and_the_other_refuses` |
| `test_the_examples_here_are_still_gaps` | deleted — nothing left to go stale |

The examples went stale **six** times (`spin=`, `cuboid(p1=)`, `rect_tube(size1=)`,
`cyl(teardrop=)`, `cuboid(trimcorners=)`, `regular_prism(shift=)`) and **not one of the six was
ever CSG-only** — every one was simply unwritten. The rule was always about the refusal; the
examples were illustrations, and the illustrations kept turning out to be wrong.

The new test does not take "neither backend does it" on trust either: it *calls* `cuboid(teardrop=)`
and requires `Bosl2NotImplementedError`, because that is exactly the kind of claim that quietly
stops being true.


## T49 — Measure the bounds instead of writing them ✅

**§12.2 item 21. S-2b, PAR-5.**

Five bound defects came up in T40–T48, in five places, **each found by accident while doing
something else**:

| where | what it claimed |
|---|---|
| `cyl(shift=)` | widened by the whole shift at *both* ends — 13 wide for a solid 10 wide |
| `prismoid(shift=)` | added the shift to the *bottom* half-size — 28 for a solid 20 |
| the fix for that | kept the box **symmetric**, which a sheared solid is not |
| `multmatrix` after a shear | old box's corners carried along — 14 for a solid 13.2 |
| `rotate` | the rotated corner box — **37% too wide for a sphere** |

Every one is the same mistake: **the box is written by hand beside the field rather than measured
from it**, so it is only as good as whoever last read the formula next to it.

### The fix, and then the instrument

`rotate` now records, per shape, the line or point it may be turned about without moving —
consulted only when the rotation line *is* that line, so a cylinder shifted off the axis and spun
still gets the honest conservative box. `sphere(spin=30)` reports 20 across instead of 27.3.

But the point of this task is the second half. `tests/test_sdf_bounds_are_tight.py` asks, of every
constructor and every option combination that moves a box, two questions:

* does the solid **reach** each face it declares?
* does any of it **escape**?

### The escape half was missing, and two of four controls passed without it

Both were defects that make the box too **small** — a shape keeping its symmetry after being moved
off its own axis, and a sheared cylinder claiming to be rotationally symmetric. That is the
direction that **clips geometry when the field is meshed**: not with an error, but with a shape
that is quietly wrong.

I had written the check for the direction I had been finding defects in, which was the safe one.

A third control was unobservable until its fixture was made asymmetric enough to show it: a
sheared cylinder with a *short* shift fits inside its own unspun box either way, so claiming a
symmetry it does not have changed nothing. `shift=[20, 0]` shows it.

### A guard retired itself

The §12.2 row recording the rotation defect told whoever fixed it to delete `ROUND_ABOUT_Z`, its
test and the row. T40 wrote that test to fail *when the defect went away*:

```
assert spun[0] > plain[0], (
    "the SDF bound is no longer conservative after a spin -- delete ROUND_ABOUT_Z, this test, "
    "and the §12.2 row that records it")
```

It fired, and all three went. The round shapes are compared on `spin` as well as `orient` now,
which is what the exclusion existed to wait for.


## T50 — Audit the layering debt ✅

**§12.2 item 22. A-1, PAR-1, B-4. 16 → 12 known violations.**

### A quarter of the debt was not debt

`color -> _shape`, `distributors -> _shape`, `path3d -> shapes3d` and `turtle3d -> shapes3d` exist
**only** under `if TYPE_CHECKING`, which the model itself calls *"allowed and unlisted"*. They had
been counted as violations, making the debt look a quarter worse than the code was — which is
precisely what `test_the_debt_lists_are_not_stale` says it exists to prevent.

That test could not see it. It asked whether the edge **existed**:

```python
live = {edge.name for edge in UPWARD}  # every upward edge, of any kind
```

and got "yes" for all four. It asks whether the edge is the right *kind* now. **A check that reads
the right table and asks it the wrong question passes for the wrong reason** — the same shape as
T46's stations and T49's escape half.

### Three functions gated on where they live, not what they do

Measuring the rest turned up something else. `pybosl2.shapes2d` has three `@backend_only("csg")`
functions that build no geometry at all:

| | returns |
|---|---|
| `arc()` | a `Path2D` — 205 lines of plane trigonometry, no native call in it |
| `rect_path()` | a list of points |
| `jittered_poly()` | a list of points |

All three refused under `use_backend("sdf")`. The marker had followed the **module** rather than
the function: they live in `shapes2d` because that is where BOSL2 puts them (B2-3).

### And the false refusal was hiding a real one

`partition_mask` and `partition_cut_mask` call `arc()` for their cut path, so they refused too —
and **looked correctly backend-isolated**. They are not. They build with `pythonscad.polygon`,
`.offset(delta=)` and `.linear_extrude`, and handed back a `CsgSolid` **inside an `sdf` block** the
moment `arc` stopped refusing on their behalf.

They carry the marker themselves now, which is where the reason is true.

**A wrong refusal is worse than no refusal, because it looks like the thing that is missing.**
Nothing was going to find this while a helper three modules away was answering for them.

### What remains

### `arc` moved to the layer it belongs in

`turtle2d -> shapes2d` existed because the turtle needs an arc, and the arc lived in a backend
module. It is path geometry, so it moved to `pybosl2.path2d`, taking `circle_from_corner`, `det2`
and `sign` down to `_helpers` with it. Nothing was left to reach up for. **12 → 11.**

`pybosl2.shapes2d` re-exports it: BOSL2 puts `arc()` there, and B2-3 says a reader following BOSL2
should find it where BOSL2 says it is. All three spellings — `pybosl2.arc`, `pybosl2.shapes2d.arc`,
`pybosl2.path2d.arc` — are the same object.

The per-file budgets moved with it rather than growing: `path2d.py` +1 over-long function and one
more positional tier parameter, `shapes2d/circle.py` −1 of each. **A move is not new debt, and the
totals say so** — which is why these are per-file counts with a checked total rather than one
number that a move could quietly inflate.

### The plan for `Extrudable` was wrong, and measuring said so

The intent was to route `path_extrude` and `path_extrude2d` through the façade, on the reading that
they call a backend method that could be dispatched. **They do not.** `path_extrude` clips with
`pythonscad.cube`; `path_extrude2d` takes its corner fillets from `_planar_half`, which cuts with
`pythonscad.square`. Both are native CSG constructions, and no amount of dispatch changes that —
routing them through the façade would mean *rewriting* them.

What was actually wrong is that they said nothing about it. Under `use_backend("sdf")`:

```
AttributeError: 'openscad.PyOpenSCAD' object has no attribute '_sdf_fn'
Bosl2ValueError: every argument must be a PyShape, got ['PyOpenSCAD']
```

Neither is a `Bosl2Error`, so the documented `except Bosl2Error` catches neither, and neither names
the call the caller made. They are `@backend_only("csg")` now, which is simply the truth about
them (E-1, E-6, B-9).

### And a real portability defect came out of it

`SdfShape2D.linear_extrude` did not accept `convexity`. Its own sibling `rotate_extrude` accepted
and ignored it, and both CSG methods take it — three of four:

| | `linear_extrude` | `rotate_extrude` |
|---|---|---|
| CSG | takes it | takes it |
| SDF | **raised `TypeError`** | takes and ignores it |

So `flat.square(...).linear_extrude(height=5, convexity=4)` worked on one backend and blew up on
the other. It is a *renderer* hint about how many times a ray crosses the surface — a distance
field has no use for it, and now ignores it, as B-9's tessellation carve-out says it may. One
class, two spellings of one shared parameter (C-17, C-21).

### What remains

**Nothing.** `known_violations` is empty as of
[T133](#t133--the-last-three-debt-rows-and-the-six-defects-behind-them), from 16 when this was
first measured. Four capability edges remain and are not debt — `path2d -> miscellaneous`,
`path3d -> miscellaneous`, `regions -> shapes3d` (T52/T53, moved out of the debt list by T55) and
`skin -> sdf` (T133) — each with a test that holds the capability in place.


## T52 — `Extrudable` cannot move, and now we know why 🔶

**§12.2 item 22, continued. A-1. No net change to the debt count; the *reason* changed.**

The plan was to move the `Extrudable` mixin from `pybosl2.miscellaneous` (L3) to a new
`pybosl2.extrusions` at L2, beside its two siblings, closing `path2d -> miscellaneous` and
`path3d -> miscellaneous`. It was written, and then measured, and it does not work.

### Why the siblings are at L2 and this one cannot be

`Path2D` gets thirteen extrude/sweep methods from three mixins:

| mixin | module | layer | how it returns a solid |
|---|---|---|---|
| `Sweepable` (6) | `pybosl2.skin` | L2 | builds a **`VNF`** and calls `.polyhedron()` on it |
| `Roundable` (2) | `pybosl2.rounding` | L2 | same |
| `Extrudable` (2) | `pybosl2.miscellaneous` | **L3** | composes **native primitives** and wraps them |

`VNF` is neutral geometry that knows how to realise itself on the active backend, so `skin` needs
no backend import at all — it has exactly one upward edge in the whole module, and `rounding` has
none. `Extrudable` composes `pythonscad.cube` and `pythonscad.square` with booleans, so it needs
`Bosl2Solid` to hand the result back.

**And there is no way to adopt an already-composed native object from below.** The backend protocol
offers `constructor`, `construct`, `polyhedron`, the booleans, the extrudes and `stroke` — all
*building* operations. Nothing takes a native shape and returns a `Solid`.

So the move relocated the violation rather than removing it: two runtime edges out, four unlisted
deferred edges in. It was reverted.

### What the debt list says now

Not *"the mixin lives in an L3 module"* — which reads like an accident of filing — but the measured
fact: **`Extrudable` composes native geometry, so it is backend machinery, and an L2 path type
inherits backend machinery.** Closing it means rewriting the two methods to produce a VNF the way
`Sweepable` does, which is a geometry rewrite (mitred segment unions and revolved fillets become
mesh booleans) rather than a refactor.

That is a considerably better thing to have on a debt list than a guess, and it is the whole
result of this task. **A plan that survives being written and dies on being measured is still worth
the measuring** — the alternative was shipping a move that raises the count while looking like
progress.


## T53 — The vertex labels say what they are ✅

**§12.2 item 22, continued. A-1, B-9, E-5. 11 violations, three runtime edges down to one.**

`regions -> shapes3d` does not close either — and for a **third** distinct reason, which is worth
setting beside the other two:

| edge | why it cannot close |
|---|---|
| `turtle2d -> shapes2d` (T50) | *closed* — `arc` was path geometry filed in a backend module |
| `path2d/3d -> miscellaneous` (T52) | `Extrudable` composes native primitives; the backend protocol cannot adopt one |
| `regions -> shapes3d` (T53) | `text3d` is CSG-only, and the façade is **by design** only what *both* backends expose |

That last one matters: `pybosl2.solid`'s own docstring says it carries "the 3-D primitives BOTH
backends expose", and **22 CSG-only names are exported top-level outside it**. Adding `text3d`
would make the façade mean something else.

### What was actually wrong

`Region.debug_region()` builds its outline through the façade and works on either backend. Only
`vertices=True` needs `text3d` — and it surfaced:

```
'pybosl2.shapes3d.extrusions.text3d' is not supported by the 'sdf' backend
```

An internal path three frames down, from a call the caller spelled `debug_region(vertices=True)`.
It refuses on the **option** now, under its own name, the way `cyl(teardrop=)` does (B-9), and says
`vertices=False` gets the outline alone. The import moved into the branch too, so
`import pybosl2.regions` no longer drags a backend module in for a debug helper most callers never
touch — which is what turned the edge from runtime into deferred.

### The same feature was written twice

`Region.debug_region` and `Path2D.debug_polygon` are the same thing, and **a one-path region
delegates to the second**. Fixing only the first left the commonest case still reporting the old
message — caught because the test used a one-path region and the guard did not fire.

One shared rule now (`_helpers.refuse_text_labels`), which is the fourth time this session that
writing a rule once was the fix rather than a tidy-up.


## T54 — The VNF rewrite would remove a feature ✅

**§12.2 item 22, continued. A-1. No code change; a correction to T52's own record.**

T52 concluded that closing `path2d/path3d -> miscellaneous` meant *"rewriting the two methods to
produce a VNF the way `Sweepable` does — a geometry rewrite rather than a move"*. That was still a
guess. Measured, it is worse than a rewrite: **it is a feature removal.**

### A VNF sweep needs points; these exist to take profiles that are not points

`path_sweep(shape: PathLike)` takes a cross-section as a *point list*. `path_extrude(profile)`
takes any native 2-D object — and `path_extrude`'s own docstring says why:

> For most sweeps `path_sweep` is faster and cleaner; this exists for extruding an arbitrary
> native 2-D object (text, multi-part shapes) that is not a single polygon.

That is exactly the case, and it is checkable:

```
path_extrude  with a disjoint two-part profile  ->  builds
path_sweep    with the same profile             ->  TypeError
```

Both `path_extrude` and `path_extrude2d` take it. A VNF version could not.

### And the point-list subset cannot be delegated either

The obvious partial fix — send point-list profiles to `path_sweep` and keep native ones on the CSG
path — makes the same call mean two things:

| same path, same square profile | bounding box |
|---|---|
| `path_extrude` (mitred segments) | `[10.4, 3.0, 19.2]` |
| `path_sweep` (rotation-minimising frame) | `[9.81, 3.0, 19.84]` |

They are different constructions, not two spellings of one.

### What this is worth

The edge stays, and its entry now says **it is the price of a capability, not deferred tidying** —
which is a different instruction to whoever reads the debt list next. A test pins the multi-part
profile so nobody discovers the cost by removing it, and asserts the two constructions still
disagree, so if they ever converge the note gets re-measured rather than trusted.

**Three tasks running, three stated reasons wrong.** T50 found the debt list counting typing-only
edges; T52 found "lives in an L3 module" was an accident-of-filing reading of something structural;
T54 found T52's own replacement reason understated the cost. The list is worth much more than it
was, and none of that came from moving code.


## T55 — Architecture is not debt ✅

**§12.2 item 22, closed. A-1. 11 known violations → 8.**

Three upward edges are not going away, because removing them removes something the library can do.
Leaving them on a list called `known_violations` — a list whose whole contract is *"only shrinks"*
— makes the number mean less every time someone reads it and finds a row nobody intends to fix.

`spec/layers.toml` has a `[capability_edges]` section now:

| edge | buys |
|---|---|
| `path2d -> miscellaneous` | `Extrudable`, which takes a profile that is not a point list |
| `path3d -> miscellaneous` | the same, on `Path3D` |
| `regions -> shapes3d` | `text3d` vertex labels, which render a font |

### `pinned_by` is what stops it being a dumping ground

Every entry names a **test that holds the capability in place**:

```toml
[capability_edges."path2d -> miscellaneous"]
reason = "..."
pinned_by = "tests/...::test_the_path_extrusions_take_a_profile_a_sweep_cannot"
```

So "this edge buys something" is checked rather than asserted, and the next person who thinks it is
removable finds out what it costs before they try. The check requires the named test to **exist**
and to **mention the edge's source** — a pin that never touches the module cannot be holding
anything. And an edge may not sit in both sections: counting it as debt *and* architecture is how a
figure stops meaning anything.

Every one of these was in `known_violations` first, each with a different stated reason, and all
three reasons were wrong. **The bar for leaving the debt list is a pinned capability, not that
somebody found the edge hard to fix.**

### Where the number went

| | |
|---|---|
| 16 | as first measured |
| −4 | never debt — `if TYPE_CHECKING` edges the model itself calls allowed (T50) |
| −1 | fixed — `arc` moved to the layer it belonged in (T50) |
| −3 | architecture, with the receipts (T55) |
| **8** | actual debt, one of it runtime |


## T56 — Measure the remaining eight ✅

**§12.2 item 22. A-1, C-20. 8 known violations → 4, and 16 → 4 overall.**

Five of the eight were not what the list said.

### Three were counted twice

`_helpers -> shapes2d`, `_helpers -> shapes3d` and `vnf -> isosurface` sat in `known_violations`
**and** in `allowed_deferred`. All three are genuine cycles, so the second listing is the right
one; the debt rows claimed a module-level import —

> "Native shape helpers reach the CSG modules directly **at module level**"
> "**Module level** as well as deferred; only the deferred one is a cycle"

— that no longer exists. Removed at some point, rows left behind.

**Nothing checked for an edge appearing in two sections.** T55 added exactly that check *one task
earlier*, for `capability_edges` alone, and these three were sitting in a different pair the whole
time. It covers every pair now. A check aimed at the case you just thought of finds the case you
just thought of.

### One was already sanctioned by a check it had never been put to

`masking -> solid` reaches **down** to the neutral façade, so a mask cutter is built by whichever
backend is active — which is what A-10 asks for, not a layer being dodged. `facade_bridges`' own
test is *"is the target a façade module?"*, and `solid` is one. It had simply never been tried.

### One turned up a typing defect instead

`path3d -> _stroke3d` looks like it should be a cycle the way `path2d -> _stroke2d` is. The reason
it is not: `_stroke3d` declared **`path: Any`** on all three public functions — the same
"declared, checked not at all" class T33 fixed on the shape contract.

Typed honestly it is `PathLike` (a `Path` *or* a raw point list — both callers exist), which lives
in L2. So the edge stays debt, and the annotation is a real fix regardless. **Narrowing it to
`Path3D` would have made the cycle appear**, and would have been manufacturing one rather than
finding one; I had it typed that way for a minute before checking the callers.

### Where the number went, in full

| | |
|---|---|
| 16 | as first measured |
| −4 | never debt — typing-only edges the model itself calls allowed (T50) |
| −1 | fixed — `arc` moved to the layer it belonged in (T50) |
| −3 | architecture, pinned by tests (T55) |
| −3 | counted twice, and cycles (T56) |
| −1 | already a façade bridge (T56) |
| **4** | actual debt, none of it runtime |

The four left — `_helpers -> _native`, `beziers -> shapes3d`, `path3d -> _stroke3d`, `skin -> sdf`
— now carry reasons that say what the edge buys and what closing it would cost, rather than
restating that it is not a cycle. `beziers -> shapes3d` is the one with an obvious next step: it is
a debug helper building CSG directly, the same defect `Region.debug_region` had until T53.


## T57 — Guard the typing fix, and the third debug helper ✅

**A-1, C-20, B-9, E-5. 4 known violations, unchanged; two defects closed.**

### The guard, and what measuring it found

T56's `path: Any` → `PathLike` fix had **no check behind it** — `_stroke3d` is private, so nothing
in the suite would have caught it reverting. Measuring the class gave the honest rule:

* **177** parameters in the package are annotated `Any`, and most are fine — a protocol's
  `*args: Any`, a colour spec, a numeric-or-array.
* **20** are named for a type this project *defines* (`path`, `paths`, `region`, `profile`, `vnf`,
  `point`, `points`). Those declare a type the library already has and then throw it away.

That is the ratchet: per file, only shrinks. And the first thing it turned up was `_stroke2d`'s
identical pair — `stroke_2d(path: Any)` and `dashed_stroke_2d(path: Any)`, the 2-D twins of the
function T56 fixed. Both are `PathLike` now, so the budget starts at 18 rather than 20.

The pair is also asserted directly, not only counted, with the reason `Path3D` would be wrong:
`_stroke3d`'s own internal caller passes a bare point list, so `PathLike` is the honest type and
narrowing further only typechecks until you look at the callers.

### `debug_bezier_patches` is the third of a kind

It marks control points with native spheres and returns a `Bosl2Solid`, so it was never neutral.
Under `use_backend("sdf")` it got **halfway through** and failed on the combination:

> cannot combine a 'csg'-backend solid with a 'sdf'-backend solid

A true sentence about the wrong thing. Nothing in it says the helper is a CSG feature.

Three now, each announcing the same fact differently before being fixed:

| helper | how it used to fail |
|---|---|
| `path_extrude` / `path_extrude2d` (T51) | raw `AttributeError` about `_sdf_fn`, from inside |
| `Region.debug_region` (T53) | surfaced `text3d`'s own name, three frames down |
| `debug_bezier_patches` (T57) | blamed the union, halfway through |

All three build CSG regardless of the active backend; none of them said so. All three refuse under
their own names now.

T57 read the third of these as a fourth CSG-only helper and gave it a marker. **That was wrong,
and T58 took it off** — see below.


## T58 — The adoption operation that was not needed ✅

**§12.2 item 23. A-1, A-6. 4 known violations → 3.**

Asked for an adoption operation on `SolidBackend`, on my own claim from T57 that one would unblock
all four remaining edges. Measuring said otherwise — the four want four different things, and only
`beziers -> shapes3d` was adoption at all:

| edge | what it actually needs |
|---|---|
| `_helpers -> _native` | a raw native handle; adoption returns a wrapper, the opposite |
| `path3d -> _stroke3d` | nothing — typed honestly as `PathLike` in T57 |
| `skin -> sdf` | a façade `spiral_sweep`, which does not exist |
| `beziers -> shapes3d` | adoption — and it turned out not to |

There was also a design objection worth stating: A-1 exists so geometry modules need no backend, so
a module that composes natives *is* backend code. An `adopt()` at L1 would hide that rather than
fix it, and would have let `Extrudable` — which T52 established is backend machinery — be
relabelled as geometry.

### The one adoption case was a one-line bug

`debug_bezier_patches` ended with `result if isinstance(result, Bosl2Solid) else Bosl2Solid(result)`,
above a comment noting every piece is already a solid. Both are true and the conjunction is the
defect: an `SdfSolid` is not a `Bosl2Solid`, so it took the *else* branch and was re-wrapped into a
CSG wrapper — the helper returned a `CsgSolid` from inside `use_backend("sdf")`, an A-6 violation
the layering edge was holding in place.

The wrap had nothing to do. `_debug_tube` had always gone through `path_sweep`; the only native
reach was one control-point marker, now a façade `sphere`. **Deleting the wrap closed the edge,
fixed the defect, and let T57's `@backend_only("csg")` marker come off** — that marker gated a
one-line bug and would have made it permanent. What still refuses on sdf is the one real
obstruction: the patch surface is an open non-convex mesh, and the refusal names `polyhedron`.

## T59 — A cap that cannot be built refuses instead of coming out flat ✅

**§12.2 item 24. G-8, D-1.**

Set out to build `CapType.CIRCLE` and found four cap types quietly doing nothing. Measuring every
member against `BUTT` in each of the three consumers:

| type | sweep | 3D stroke | 2D stroke |
|---|---|---|---|
| `SPHERE` | dome | **silently flat** | **silently flat** |
| `CIRCLE` | refuses | refuses | **silently flat** |
| `LINE` / `X` | **silently flat** | **silently flat** | builds |

`SPHERE` is documented as a synonym of `ROUND` and was one only on the sweep. `LINE` and `X` were
found by the guard written for the first two — they matched `BUTT` in **all six** bound components,
their profile being a bare two-point line while 3-D caps are solids of revolution.

The structural cause is why the guard is a matrix and not a case: each consumer lists the members it
knows, every fall-through lands on a flat end, and **a butt cap is a perfectly good solid** — it
unions, renders, has a bounding box, so nothing downstream objects. `test_every_endcap_style_builds_3d`
asserted the decoration count was even so both ends agreed, and zero is even.

`caps.py`'s module note called `ROUND`/`SPHERE`/`CIRCLE` "scaffolding only — they resolve to flat
caps" while `ROUND` had been doming the sweep all along. Documentation describing a silent fallback
as intended behaviour is what kept it invisible four members deep.

## T60 — Freeze `ScrewSpec` ✅

**§12.2 item 25. O-5. The `NOT_FROZEN` list is empty.**

The exception's reason — an 88-line constructor parsing a trade name makes it "a refactor rather
than a decorator" — was an accurate observation with a conclusion that did not follow. The
constructor takes a *specification* and the eleven fields are what it derives, which is why the
generated `__init__` cannot express it (`pitch` is both an optional input and a resolved output).
That is what `frozen=True, init=False` is for.

The refactor the exception was waiting on did not depend on the freeze and was worth doing anyway:
the constructor is two phases sharing only the diameter, so `parts/screws.py`'s over-long function
budget went **2 → 1**.

`test_every_spec_object_is_frozen` scans decorators, so it passes any class carrying `frozen=True`
whether or not assignment raises. A negative control keeping the decorator and restoring
`__setattr__` **passed the scan**; a companion test now assigns and requires `FrozenInstanceError`.

## T61 — `VNF.from_field` takes an isovalue range ✅

**§12.2 item 26. G-8, S-31.**

The refusal was the whole of the gap. It advised meshing each threshold and subtracting the inner
surface from the outer — two passes, a boolean, and the orientation problem of a nested pair. The
band `lo <= f <= hi` is exactly `min(f - lo, hi - f) >= 0`, so it is **one** pass over a transformed
field. `[lo, inf]` leaves the field untouched, so the open-ended range and the bare threshold are
the same code path, and `from_metaballs` forwards its isovalue and hollows a blob for free.

**Where a refusal's own workaround is more work than the feature, measure it again** — the same
shape as T58's marker gating a one-line bug.

The instrument had to be analytic volume: bounds cannot tell a shell from the ball containing it,
and losing the cavity while getting the outer surface right is what a band implementation risks.
`f(p) = |p|` banded to `[5, 10]` matched `4/3 π (10³ - 5³)` to **0.06%**.

One defect was written and caught during the build: for `[-inf, hi]` the region is `f <= hi`, and
negating the *threshold* gives `f >= -hi`, the whole bounding box — a perfectly good closed mesh of
the wrong solid. The field is what must be negated.

## T62 — The teardrop angle is the overhang, not its complement ✅

**§12.2 item 27. S-2b.**

`effective_clip` returned `min(clip_angle, 90 - angle)` under a docstring saying, in the same
sentence, that a teardrop "may not overhang by more than its angle". Both cannot hold: the rim's
arc is swept `clip` degrees from its widest point, and that sweep **is** the overhang from
vertical. Measured, `teardrop=30` leaned **58 degrees** — so asking for a gentler overhang gave a
steeper one, and `teardrop=30` was less printable than the bare flag.

Three things kept it invisible:

* **45 is the fixed point of `90 - angle`**, and `teardrop=True` means 45, so the flag form cannot
  show it.
* **A test asserted `effective_clip(90, 30) == 60`** — restating the implementation, so it could
  never disagree with it.
* **`test_a_teardrop_rounding_clips_the_overhang` never measured an angle**, despite its name: it
  asserted the bounds were unchanged and the program text differed, true of nearly any edit.

T45's "written once and both backends read it" was half true — `effective_clip` existed and SDF
called it, while `cyl_profile` kept the formula inline — so correcting the shared function moved
the SDF rim and left the CSG rim where it was. The rule lives in `pybosl2._helpers` now, neutral
ground: the obvious repair would have had a CSG shape module import from the SDF backend to learn
what an angle means.

## T63 — `cuboid(teardrop=)` on both backends ✅

**§12.2 item 28. PAR-1, S-2b. Option parity: 2 → 0.**

It stood at 176 when this campaign started measuring. The last two were `cuboid`/`cube`'s
`teardrop`, at parity only in that neither backend had it.

The construction is one observation: below the clip height **every horizontal slice is the same
slice**, a rectangle inset by the rounding and grown back by `rounding·cos(lean)`. So CSG unions a
prism of that slice and the SDF holds `z` at the clip plane, which extrudes it downward for free.

**The two backends do not produce identical geometry, and that is stated rather than smoothed
over.** CSG rounds by minkowski with a *faceted* sphere, so cutting at the exact lean leaves the
straddling facet partly exposed — `teardrop=60` measured **61.88 degrees**, over the ceiling it had
just been asked to hold. CSG snaps down to a facet boundary; the SDF field is exact. Parity is that
both respect the ceiling, not that both land on the same micron.

Two combinations refuse by name on both backends. The dangerous one is a restricted edge set: the
bottom edges need not be rounded, so the slice below the clip is not the cuboid's cross-section and
the fill would bulge outside the solid — while still being a closed, plausible shape.

Three guards written against this gap had each predicted their own retirement in their docstrings,
and all three came due at once.

## T64 — The file about keeping the record honest had stopped keeping it ✅

**§12.2 item 29. B2-1, DOC-2.**

`TASKS.md` opens by calling itself "the contract between this file and the spec" and closes with
the section below, naming the two ways it goes stale and saying to fix them in the same commit as
the code. It then stopped at T57 while the spec narrative reached T63, and its last entry
contradicted the code it described — it said the `beziers -> shapes3d` edge "stays", which T58 had
closed. **The prose about honesty was written by the process that was not following it.** That is
what makes prose a poor guard: it states an intention, and nothing reads it back.

### The drift was hiding a plainer error

The teardrop-inversion task was written up as **T62** in three source comments and **T63** in the
spec — one task under two numbers, with T62 missing from the narrative and a hole in the sequence.
Nothing could have noticed, because nothing compared the two records.

### What the guard checks, and what it deliberately does not

`tests/test_task_log_is_current.py` compares the two records rather than their contents. A test
asking whether an entry *describes* its task would be checking prose against prose; what it can
check is that neither record silently drops a task the other has, and that the numbering has no
holes — which is what would have caught the split at the moment it was made, without needing to
know which record was right.

The reverse direction is a ratchet, not a rule: nineteen tasks predate the narrative's habit of
citing numbers, and rewriting the spec's history to satisfy a test would be the test dictating the
record instead of checking it.

*It caught its own commit — the spec paragraph went in first and the test failed until this entry
existed.*

## T65 — The two strokes draw the same cap in the same place ✅

**§12.2 item 30. PAR-4, S-19a, C-20.**

Went looking at `CapType.CIRCLE` and found the 3-D stroke drawing every *other* cap wrong. The two
strokes share `caps.py` and then build independently, so each is a check on the other — and
nothing had ever compared them. **A 20mm arrow-capped stroke measured 20.1mm in 2-D and 30mm in
3-D**, for three compounding reasons:

| defect | effect |
|---|---|
| the 3-D cap profile was transposed | every cap revolved about its own width — `ARROW` 10mm long, 7mm radius, instead of 7 long and 5 radius |
| the 3-D stroke never trimmed | the arrow's *base* sat on the point it marks, not its tip |
| `trim_ends` was silently 2-D | ragged output on a 3-D path, and the trim measured along the XY shadow |

`endcap_polys` documents its frame — "X is the line direction, Y is perpendicular" — and
`rotate_extrude` reads X as the radius and Y as the height. `endcap_trim`'s docstring says what it
is for; only `_stroke2d` called it, and `trim_ends` could not have answered in three dimensions if
it had.

Fixed, **all eleven decorative caps agree between the two dimensions to three decimals**. The
agreement is the guard, and it needs no external reference — which matters, because BOSL2's source
is not vendored here and the port's own two spellings were the only evidence available.

### It found a fourth defect at once

`_DEFAULTS` gives `DOT` `length=2.0` against `ROUND`'s `1.0`, making a dot twice a round cap.
`endcap_polys`' DOT branch used a bare `s` where every branch around it uses `s * length`, so in
2-D a dot was exactly the size of a round cap — the one thing it is not meant to be — while the
3-D stroke hardcoded the doubling and was right by accident.

### One test was re-derived rather than re-fitted

The sweep shares `endcap_geometry_3d`, so its decorative caps moved too.
`test_linear_sweep_decorative_cap` asserted a 20×20 square's envelope was unchanged by an arrow
cap, which held only while the cap was too narrow. A solid of revolution on a square profile
reaches the circumscribed circle — 20·√2, the diagonal exactly.

## T66 — `CapType.CIRCLE`, the last unbuilt member ✅

**§12.2 item 31. G-8, S-19a. `KNOWN_GAPS` is empty.**

The difficulty was never the geometry. `_DEFAULTS` gives `CIRCLE` `length=1.0, width=1.0` —
*identical* to `ROUND` — so the table never said what distinguished them, and the only
distinguishing information anywhere in the port was one hyphenated word in a docstring:
round-over. BOSL2's source is not vendored here, so there was nothing to check a construction
against, which is why this outlived every other gap.

### The specification is derivable, which is why it could be built at all

A round-over is a flat end whose rim is filleted by `p`. At `p = s` the two fillets meet, the flat
vanishes, and the outline is a semicircle — exactly `ROUND`'s cap. At `p = 0` there is no fillet
and it is `BUTT`. So `length` is the fillet radius over the half-width and `CIRCLE` is the family
`ROUND` is the extreme of, pinned at both ends by shapes the port already builds.

| cap | reach past the endpoint |
|---|---|
| `BUTT` | 0.00 |
| `CIRCLE` p=0.25 | 0.50 |
| `CIRCLE` p=0.50 | 1.00 |
| `CIRCLE` p=0.75 | 1.50 |
| `CIRCLE` p=1.00 | 2.00 |
| `ROUND` | 2.00 |

Identical in both dimensions, on a width-4 stroke.

### A control caught the guard measuring the wrong thing

Centring both arcs on the axis turns the outline into a lens with no flat at all — and a lens of
radius `p` **reaches exactly as far** as a round-over of radius `p`, so every extent-based test
passed it. The defining feature is the part that does not move: the end face stays square across
`|y| <= s - p`. Asserted on the outline now, with the companion that the flat vanishes exactly
once, at the value where the family ends. Same class of miss as T59's even-count and T63's
arithmetic-restating assertion.

## T67 — A dimension left out is not a dimension set to zero ✅

**§12.2 item 32. D-4, G-8. D-4 gains its first enforcement.**

D-4 says `None` means "not supplied, decide for me" and never "off", and that off is `0`.
`CapSpec` had it exactly backwards: every numeric field defaulted to `0.0`, so a spec built by
naming the one thing the caller cared about declared every *other* dimension off.

| construction | drew |
|---|---|
| `CapType.ARROW` | an arrow |
| `CapSpec(CapType.ARROW)` | **nothing** |
| `CapSpec(CapType.ARROW, color="red")` | **nothing** |
| `CapSpec(CapType.ARROW, length=3.5)` | **nothing** — `width` was still 0, and size is `length * width` |

A cap with no dimensions is not an error: `endcap_polys` returns a five-point polygon of zero size,
which unions to nothing.

`normalize_one` was the other half and said so itself — its docstring promised a "fully-resolved"
`CapSpec` and, one sentence later, that a `CapSpec` is "returned unchanged". **The fix nearly
stopped one layer short:** moving the defaults to `None` corrected every caller that went through
`normalize_one` and left `endcap_polys` reading `None` as zero for anyone who did not. It resolves
unconditionally now, which is cheap because resolution is idempotent.

### The interesting half is that D-4 had no instrument

`enforced_by = []` — a rule in the registry that nothing checked, sitting beside code that
contradicted it. The guard asserts both directions: filling *every* unset field would put the
right cap on the page while quietly ignoring a caller who asked for none of it, so an explicit `0`
still means off.

### A test re-derived three times

`test_linear_sweep_decorative_cap` asserted a 20x20x10 envelope unchanged by an arrow cap. T65
found the profile transposed and re-fitted it to the circumscribed circle; T67 found `spec.width`
was 0, so the head was unscaled **and the arrow had no length at all** — which is why "a flat cap
must not add height" had looked true. It was never flat. Each re-fit attached the test to numbers
a defect had produced, so the numbers outlived the fix. Every figure is derived from ARROW's table
entry now.

## T68 — A docstring is RST, and nothing was reading it as RST ✅

**§12.2 item 33. DOC-2.**

Reported from a CI log, not found by a gate:

```
caps.py:docstring of pybosl2.caps:12: ERROR: Unexpected indentation.
caps.py:docstring of pybosl2.caps:13: WARNING: Block quote ends without a blank line.
```

A list item whose continuation line was indented deeper than the line above it, when a one-line
entry grew into two. The docs build with Sphinx and napoleon, so a docstring is not free text —
and every local gate reads docstrings as prose.

### The instrument was wrong twice before it was right

* Feeding raw docstrings to `docutils` reports **441** diagnostics, essentially all of them
  Google-style `Args:` blocks that `napoleon` would have rewritten first. That noisy an
  instrument would never be run.
* Walking the package by name picks up any **stale copy installed in site-packages** — here a
  v0.7.8 with the pre-rename `_sdf` layout, reporting a defect in a file no one can edit. It sent
  me looking for it in the working tree.

Napoleon first, then docutils, and only modules whose file is inside the repository.

### Measured properly: the reported fault was fixed, three others were not

| where | fault |
|---|---|
| `caps.py` module docstring | the reported one — already corrected at HEAD |
| `sdf.shapes3d.cuboid` | the `Args:` block was **scrambled** — `except_edges`' closing text stranded after `trimcorners`' four-line description |
| `textures.texture` | numpydoc section underlines (`-------`) inside a Google-style docstring, read as three too-short title underlines |
| `sdf.paths.as_points` | `` `.tolist()`ed `` — inline markup cannot be closed when a letter follows |

The scrambled `Args:` block had been read past several times in this campaign, twice while
editing that very docstring. Prose survives being out of order in a way markup does not.

### The check is narrow on purpose

It fails on diagnostics that mean the *structure* was misread, and ignores Sphinx-only roles
(`:class:`, `:func:`, `:mod:`) that bare docutils cannot resolve — a missing target is a different
problem with a different fix, and including it would bury the structural faults.

## T69 — The dead links T68 set aside ✅

**§12.2 item 34. DOC-2.**

T68's check ignored Sphinx roles whose targets do not exist, calling them "a different problem
with a different fix" — true, and the reason to do it next rather than never. Of **938** role
references in the package, **18 were dead links**.

Thirteen were names that had moved module while the reference stayed put:

| stale | actual |
|---|---|
| `pybosl2.paths.Path2D` / `Path3D` (+ four methods) | `pybosl2.path2d` / `pybosl2.path3d` |
| `pybosl2.enums.Anchor` | `pybosl2._edges_lang.Anchor` |
| `pybosl2.constants.Vector` | `pybosl2.points.Vector` |
| `pybosl2.shapes3d.CsgSolid.bounds` | `pybosl2.shapes3d.base.CsgSolid.bounds` |
| `pybosl2.skin.linear_sweep` / `path_sweep` | `pybosl2.skin.Sweepable.*` |
| `pybosl2.miscellaneous.Miscellaneous.minkowski_difference` | `pybosl2.miscellaneous.minkowski_difference` |

The other five pointed at things deleted outright — a `_path_math` module, a `drawing` module,
`CsgSolid.groove_edges`, `solid._given`, a `Bosl2Shape` class — and were reworded rather than
repointed, because a reference with no target is a claim about the code that is no longer true.

### Why none had been noticed

The same reason T68's fault was not: a role that fails to resolve is a *warning* in a build no
local gate runs, and it reads perfectly well in the source. `:class:`pybosl2.paths.Path2D`` looks
exactly as correct as `:class:`pybosl2.path2d.Path2D``. Renaming a module is a refactor that mypy,
the tests and ruff all approve of; the docstrings mentioning it are prose to every one of them.

### The resolver is checked in both directions

It walks a dotted name inwards from the longest importable prefix, so a method and a class are
answerable without knowing which parts are modules, and `getattr` triggers lazy re-exports exactly
as a reader following the link would. A resolver that answered "yes" to everything would pass the
whole scan in silence, so it is asserted to say **no** to the exact stale reference this task
fixed.

## T70 — Run the examples ✅

**§12.2 item 35. DOC-5, Q-6.**

The 322 `.. pythonscad-example::` snippets were checked three ways and none of them ran the code:

| existing check | what it does |
|---|---|
| `tests/validate_examples.py` | compiles, resolves imports and names |
| `tests/test_docstring_examples.py` | `mypy --strict` over each example |
| the docs build | renders the source; on failure **warns and renders it anyway** |

That last row is the problem. A broken example ships as documentation minus its viewer, and the
reader who copies it finds out first.

**Two of 322 failed, and only one was a defect** — the useful result, because the value here is
the gate rather than the yield. `osimport("part.stl")` referenced a file that exists nowhere, so
it could never have worked for anyone. The other needs the PythonSCAD app's `roof`, already
recorded as `APP_ONLY` in `tests/test_declared_surface.py` for the same reason.

### Fixing it turned up a second defect it had been hiding

Writing the mesh first and importing it back **still failed**: `osimport` does not resolve relative
paths at all, while its docstring promised they resolved "against the PROCESS working directory,
not the calling module". Measured, a bare name fails with the file in the process working directory
*and* with it in the directory the interpreter started in. The claim was about the native layer and
the native layer does not honour it. Both spellings of `osimport` say what is true now.

### The pattern, one layer out

A docstring describing behaviour nobody exercises drifts from the code exactly as `caps.py`'s
"scaffolding only" note did (T59) and `effective_clip`'s self-contradicting sentence did (T62).
Here the drifting documentation *was* the example, and the check that catches it takes eleven
seconds.

## T71 — Parity is a promise to the type checker too ✅

**§12.2 item 36. PAR-1, C-10, O-6b.**

T63 closed the last option gap by *calling* both spellings. Calling is not the whole contract.

**Twenty-four SDF constructors declared `anchor: Sequence[float]`** — a plain vector, which O-6b
names explicitly as the thing an anchor must not be — and the annotation was **false**. Those
functions accept an `Anchor` and always have:

```
sdf.cuboid([20, 20, 20], anchor=Anchor.TOP)   # builds
mypy --strict: Argument "anchor" to "cuboid" has incompatible type "Anchor";
               expected "Sequence[float]"
```

`orient` in the same signatures, two lines away, was already `Anchor | Sequence[float]`. That is
what makes it an oversight rather than a decision.

### The scan had a scope hole, and the fix separates two rules

`CALLABLES` covers the exported surface — `__all__` plus the lazy table — which is right for the
**tier-order** rules (they are about the call surface a user sees) and wrong for the **type**
rule. A type is wrong wherever it is written; mypy reads every signature. Of the sdf package,
`CALLABLES` reached exactly one module. O-6b now runs over every signature, with validators
exempt by name: `require_anchor(anchor: object)` takes `object` so it can reject anything.

### The new parity guard found the mirror defect on its first run

`cuboid` on the **CSG** side typed `anchor: Anchor` and `orient: Anchor`, rejecting the vector the
SDF side accepts — alone among every sibling in its own file. Its two `# type: ignore[arg-type]`
comments turned out to be at `cuboid`'s *own* internal call sites: the narrow annotation had been
unworkable from the moment it was written, and the author suppressed the consequence rather than
widening the type. Both suppressions are gone.

### Two guards, deliberately complementary

| guard | reads | blind to |
|---|---|---|
| widened O-6b scan | annotations | a signature consistent with itself but not its opposite number |
| backend type parity | `mypy --strict` over user-style calls | a parameter that is merely unidiomatic |

`cuboid: Anchor` passes the first and fails the second, which is why it took the second to find.

## T72 — From a sample to a sweep ✅

**§12.2 item 37. PAR-1, C-10.**

T71 checked eight hand-picked calls, which is how a sample fails: it covers what its author
thought of. Comparing **every** parameter shared by both backends' spelling of the same
constructor turned up **35 disagreements**, in three families — all of them T71's defect again,
an annotation narrower than the behaviour.

| family | count | the call that works and did not type-check |
|---|---|---|
| `list[float]` on an input parameter | 51 | `cyl(shift=(2, 1))` |
| `prismoid`'s rim parameters | 6 | `prismoid(chamfer=[1,2,1,2])` |
| the concrete `Point` on an input | 12 | `cuboid(p1=[0,0,0])` |

`list` is invariant, so `list[float]` rejects a tuple. Nineteen of the fifty-one were in the SDF
backend and thirty-two outside it, so it was not one backend's habit. `Sequence[float]` is the
input type; `list[float]` stays right for a **return**, and the guard checks parameters only —
with a companion assertion that the package still returns lists, so it cannot start passing
because they went away. `PointLike`, the alias that exists for exactly the `p1=` case, was sitting
unused beside `Point` in `pybosl2.points`.

### What is not a defect, which bounds the rule

Twenty shared parameters still differ by a `| None`, and they are correct: the façade resolves
`None` before either backend sees it, so `cuboid(rounding=None)` and `wedge(anchor=None)` build on
both backends through `pybosl2.solid` (A-10). Reaching a backend module directly with an
undeclared `None` is a call mypy already refuses — type and behaviour agree there. So the
assertion is shape-only, with the nullability count as a ratchet.

The two declared differences are both the SDF side being **wider**, the harmless direction. The
dangerous direction has no rows and may not gain any.

## T73 — The domain-named `Any` list is empty ✅

**§12.2 item 38. C-20, C-7a, PAR-1. 18 → 0.**

Every one had an honest type already written down somewhere:

| parameter | the type that existed |
|---|---|
| `polyhedron(points=)` | the coordinate sequence a `VNF` hands it |
| `stroke_3d(path=)` | the `PathLike` its 2-D twin was given in T56 |
| `distribute_on_path(path=)` | the `Path3D` **the CSG spelling had declared all along** |

Two were the annotation being *wrong* rather than missing: `Region(paths=)` needed a name that did
not exist (`RegionLike`, now declared where its members resolve), and the bottlecap profile helpers
were annotated `-> Turtle2D` while returning `Path2D` — the call ends `.points()`, four lines below
the annotation, and nothing had read both.

### A hole in T72's own guard, one day old

T72 forbids `list[...]` on an input parameter. Its scan said `if not name.startswith("_")`, which
silently excluded every **dunder** — so `VNF(vertices=[(0,0,0), ...])` still failed `mypy --strict`
a task after the rule that forbids it was written. Sixteen constructors and operators were behind
it. The negative control is the pair: the same defect, invisible to the narrow scan and caught by
the widened one.

`INVARIANT_BY_DESIGN`, created empty in T72, stayed empty: every candidate was a stored attribute
**aliasing the caller's sequence** — a bug in its own right, since the caller's list is theirs to
mutate afterwards — and the fix is `list(row)` at the assignment, not a narrower parameter.

### An existing guard became visible, and was right twice

PLAN T-4b requires a points parameter to be a `Path` guarded by `require_path()`. `Any` is not read
as a polyline, so both had been invisible to it.

* **`polyhedron`** — the rule is *wrong* here. `faces` holds indices into `points`, so `points` is
  an unordered vertex **pool**; the rule's own words are "an ordered set of points". Recorded in
  `NOT_A_POLYLINE` with the reason, plus a test that the row is still one the scan reports.
* **`stroke_3d`** — adding the guard **created a parity gap**: the CSG twin takes a `PathLike` and
  accepts raw points, so requiring a `Path3D` on the SDF side alone refuses a call that works on
  the other backend. Recorded in `STILL_RAW` as debt the pair converts together.

## T74 — The positional-tier figure was twelve too high ✅

**§12.2 item 39. P-5, D-1, T-9a. 114 → 102.**

PLAN T-9a says "everything **past the subject argument** goes after a bare `*`". The scan flagged
any tier name in a positional slot, including position 0 — so `shape.align(Anchor.TOP, child)` and
`resolve_anchor(anchor)`, where the anchor *is* the subject, were counted as violations.

The exemption is exercised in both directions, because it is the one place this scan can be
quietly weakened: widen it by one and the count drops without a line of code changing.

### The conversion was attempted, measured, and reverted

Inserting the bare `*` across all 102 is mechanical — 95 are a one-line insert — and only **34**
call sites in the whole repository reach a tier position. But it makes a class of callable worse:

| callable | why the rule mis-fires |
|---|---|
| `resolve_facets(fn, fa, fs)` | every parameter is a tier; the rule puts `*` after `fn` |
| `set_defaults(fn, fa, fs, res)` | same |
| `Facets.resolved(fn, fa, fs, res)` | same |

Each internal call becomes `resolve_facets(fn, fa=fa, fs=fs)` — noise in service of a rule about
callers not depending on positional order, where the caller is this package.

**So the remaining debt is two kinds, not one**, and a single count conflates them: constructors
where placement trails real shape arguments (what P-5 is about), and resolvers whose subject *is*
the tier. A first attempt at separating them by heuristic drifted toward "the cases that broke" —
how an exemption list becomes a dumping ground — so it was reverted rather than shipped with a
rule nobody could restate.

## T75 — Tiers behind the star ✅

**§12.2 item 40. P-5, D-1, T-9a. 102 → 0.**

The conversion T74 measured. 102 exported callables put `anchor`, `spin`, `orient`, `center`,
`fn`, `fa`, `fs`, `res` and `convexity` behind a bare `*` wherever they trail a real shape
argument. `cuboid(...).with_nominal_size([1,1,1], Anchor.TOP)` and `pco1881_neck(32, 6)` are
refused now; the keyword forms are unchanged. Ten call sites inside the package and two in the
tests moved to keyword form.

### The exemption T74 could not state

A callable is a **resolver** when *every* positional parameter is a tier — so there is no shape
argument for them to trail — **and** it builds no geometry.

The second half is what keeps this from being a list of whatever was inconvenient:

| callable | all tiers? | builds geometry? | exempt |
|---|---|---|---|
| `resolve_facets(fn, fa, fs)` | yes | no | yes |
| `set_defaults(fn, fa, fs, res)` | yes | no | yes |
| `BottleCaps.pco1881_neck(fn, fa, fs)` | yes | **yes** | **no** |

A constructor whose only parameters are tiers is still a constructor, and `pco1881_neck(32)` is
exactly the call T-9a prevents.

The test asserts the exempt set by name — but **only the four where the exemption does work**.
Nine callables satisfy `_resolves_tiers`; five take a single tier and are already the subject
argument, so they are exempt twice over. Asserting all nine would look stricter and test less.

### Two guards changed shape at zero

The per-file ratchet parametrizes over files carrying debt, so with none left it parametrizes
over nothing — right for a ratchet, wrong for a finished rule, since a scan returning an empty
result *for any reason* would pass it. The rule is stated directly now, with a floor on how many
callables the walk must reach.

### A control that measured nothing, then did

Removing the exemption's geometry half alone changes nothing: the code is already compliant.
Removing it **and** un-converting `pco1881_neck` is what shows it load-bearing. A control that
plants only the guard's weakening, on code with no defect left to find, measures nothing.

## T76 — A public signature names its parameters ✅

**§12.2 item 41. New requirement SPEC P-5b. C-20, T-6c.**

`**kwargs` on a public callable accepts anything and documents nothing. A variadic is permitted
only where the operation is genuinely n-ary, and must carry the element type: `*shapes: Solid`
says what it accepts, `*args: Any` says only "several of something".

This is P-5 from the other side — P-5 governs *where* a parameter may appear, P-5b whether it
appears at all. The bare `*` separator is explicitly not an instance of it and is required by D-1.

The rule landed with its guard, not as prose: T71 found D-4 carrying `enforced_by = []` beside
code that contradicted it for the life of the project. Baseline **27** `**kwargs` and **30**
untyped `*args`.

### Measuring why they were loose beat counting them

21 of the 27 are on `Shape`/`Solid`, and PLAN T-6c licenses `Any` where the two backends "differ
in ways the checker cannot reconcile". Nineteen differ; most not irreconcilably:

| | count | what it means |
|---|---|---|
| opaque on **both** sides | 4 | nobody wrote either |
| opaque on **SDF only** | 8 | an implementation that abdicated, not a conflict |
| opaque on **CSG only** | 1 | same |
| spelled out on both | 6 | declarable today — five were |

### The sixth is the one worth keeping

`Shape.distribute_on_path` takes a `Path2D` in two dimensions and a `Path3D` in three, and
parameters are contravariant — so `Path2D | Path3D` is **wider** than either implementation
accepts and every class stops conforming. Declaring it broke a documented 2-D example, which is
what caught it. Genuinely T-6c's case, earned by measurement rather than assumed, and it now
carries the comment T-6c asks for and never had.

Two more needed `Self` rather than `Solid`: `chain_hull` and `minkowski_difference` take shapes of
*their own* backend, since a CSG solid and an SDF one cannot be combined (A-6). `Solid` promised a
cross-backend call neither honours.

## T77 — The variadic was never the obstacle ✅

**§12.2 item 42. P-5b, C-20, T-6c. 22 → 14 `**kwargs`, 25 → 17 untyped `*args`.**

T76 called these eight "an SDF implementation that abdicated". They are **refusal stubs** —
`def round_edges(self, *_args, **_kwargs) -> NoReturn` calling `self._refuse(...)` — variadic
because a refusal does not care what it was passed.

That is a good reason for the *implementation* and never was one for the protocol: **a
`(*args, **kwargs)` implementation is maximally permissive, so it satisfies whatever the protocol
declares.** All eight are declared from the CSG spelling now and not one refusal stub changed.

### The first attempt changed them, and the cost was the signal

Giving each refusal the full parameter list produced **forty** `ARG002 Unused method argument`
warnings — a refusal ignores its arguments by definition. Checking the premise took four lines: a
protocol, a variadic implementation, `mypy --strict`, and it passes.

```
Solid.round_edges(radius=2)        type-checks
Solid.round_edges(radius="two")    caught
```

C-20's worked example, on an operation the protocol had declared as `*args: Any` — which could
express neither.

### Declaring an operation pulls it into other rules' scope

`CsgSolid.face_profile` is **not** in the tier scan's exported scope (`__all__` plus the lazy
table), so T75 never reached it, and four of these still had `radius`, `fn`, `fa`, `fs` trailing
positionally. The protocol declaration *is* in scope, so writing it surfaced them. Both spellings
converted.

The asymmetry that let them drift is worth naming: a more permissive implementation satisfies a
stricter protocol, so mypy is content when the concrete class takes positionally what the protocol
declares keyword-only. A caller holding a `Solid` gets the rule; one holding a `CsgSolid` does
not. A negative control confirms it — removing the `*` from the CSG original alone is not caught.

## T78 — Protocol and implementation may not drift ✅

**§12.2 item 43. C-20, P-5, D-1.**

The gap T77 named. Fifteen members had drifted: `Solid.wrap(radius, *, fn)` against
`CsgSolid.wrap(radius, fn)`, so a caller holding a `Solid` got P-5's rule and a caller holding a
`CsgSolid` did not.

Two scopes stopped short of each other:

| | why it missed |
|---|---|
| the tier scan | covers the *exported* surface — `__all__` plus the lazy table — which `CsgSolid` is not in |
| `mypy` | **a more permissive implementation satisfies a stricter protocol** — invisible by construction, not oversight |

### The first version of the scan got two things wrong

* A member still declared `(*args, **kwargs)` constrains nothing. Treating it as "zero positional"
  demanded every implementation make *all* parameters keyword-only; it rewrote
  `distribute_on_path` and `partition` that way and the distributor tests caught it.
* Matching by member **name** over-matches: `BezierPatch.vnf(splinesteps)` is a different
  operation from `Shape.vnf()`, and a `BezierPatch` is not a `Shape`. Scoped now to the four
  classes `tests/test_shape_contract.py` walks, for the same reason it keeps a list.

### `wrap` had a third spelling

`_shape.pyi` declared `wrap(self, radius, fn)`, drifted from both the protocol and the class —
which is what a hand-written stub beside a real class is for. **mypy catches that one and the new
scan does not**, so the two are recorded as complementary rather than one stretched to cover the
other: the scan reads `.py` sources, and a stub's job is to disagree with them loudly.

### The control that did not bite in T77

Removing the `*` from `CsgSolid.face_profile` passed unremarked a task ago. It fails now, which is
the whole of what this task was for.

## T79 — P-5b down to three ✅

**§12.2 item 44. P-5b, C-20, B-9. 14 → 4 `**kwargs`, 17 → 7 untyped `*args`.**

Ten more protocol members declared, and all but two needed no judgement:

| members | why it was easy |
|---|---|
| `repair`, `to_csg`, `to_sdf` | **no parameters** on either backend |
| `xflip`, `yflip` | `(self, x: float = 0.0)` on both, identically |
| `rotate_extrude` | agrees but for the SDF backend's own `res`, which B-9 exempts |
| `minkowski`, `Solid.hull`, `Flat.hull` | the `Self` case from T76 — each backend takes its own kind (A-6) |

They were not hard problems held back by a hard problem; they sat behind one row of a ratchet that
did not distinguish them.

### `partition` needed measuring, and the measurement was wrong — corrected in T81

Both backends list the same ten parameter *names*. The SDF spelling declared `cutsize: float` and
`cutpath: str` where CSG takes `float | Sequence[float]` and `str | Path2D`. Passing the wider
forms raised `TypeError`, which was read as confirming the narrow types.

**It confirmed nothing.** The scalar form raises too, and so does `partition()` with no arguments:
the method forwards to `to_csg()`, and a field cannot be meshed without libfive. See T81.

### Declaring an operation keeps pulling it into other rules' scope

Third time now. T77 found T75's tier rule had never reached `CsgSolid`. Here, giving
`Flat.rotate_extrude` its `fn`/`fa`/`fs` put it under **R-4** (every facet parameter must say that
omitting it inherits the ambient default), and `offset`/`xflip`/`yflip` gained parameters and so
came under **D-P4**'s `Args:` requirement.

Each was a real omission the moment the signature stopped being `**kwargs`. A guard cannot check
what a signature does not say — the rules were all in force, and the opaque signature was standing
outside all of them at once.

### What is left, and why

| member | reason |
|---|---|
| `Shape.rotate`, `BaseShape.rotate` | the **CSG implementation** is itself `(*a, **k)` — the abdication is one layer down |
| `Shape.distribute_on_path` | the contravariance case T76 measured |
| `Flat.offset` | **two rules collide** — see below |

`Flat.offset` is the interesting one. `offset(radius=)` rounds the corners, so **R-1** requires the
facet controls with it; the SDF side has none, because a field is sampled by `res`, not by
fragments (**B-9**). Declaring `fn` makes `SdfShape2D` stop conforming and declaring the pair
without it breaks R-1, so it stays loose with the reason written down. It was declared first and
the facet rule caught it — which is the fourth time in three tasks that writing a signature pulled
it into a rule it had been standing outside.

## T80 — The abdication was one layer down ✅

**§12.2 item 45. P-5b, C-20. 4 → 2 `**kwargs`, 7 → 5 untyped `*args`.**

`Shape.rotate` could not be declared on the protocol because there was nothing to declare *from*:
the CSG implementation was `(*a: object, **k: object)` too. Reading it settled the question — the
body only ever touches `a` and `v`, the two the SDF backend had declared all along.

Every call site agreed: **131 calls**, all one or two positional arguments. The three passing
`origin=` turned out to be **shapely's** `affinity.rotate`, not this one.

### Typing it surfaced two more spellings of the same method

* `CsgShape2D.rotate` had its own `(*a, **k)` override that re-derived the angle by inspecting the
  variadic — `len(a) == 1 and isinstance(a[0], (int, float))`, then `"a" in k`, then the 3-vector
  case. That is the parameter list written out as control flow; with real parameters it is three
  lines.
* `Flat.rotate(a)` declared no `v` at all, so the protocol's `rotate(a, v)` did not fit it.

Four spellings of one operation, each slightly different, none checkable against the others until
one of them said what it took.

### It is a retyping, not a redesign

All five documented call forms behave identically afterwards — bare angle, 3-vector, angle with
axis, `a=`, and `a=` with `v=`. `Shape.rotate(a="forty-five")` is caught now.

### A control re-confirmed T78's division of labour

Reverting the `.pyi` stub to `(*a, **k)` **passes the signature scan and fails mypy** — exactly as
recorded when that pair was established. Worth re-running rather than assuming: it is the kind of
claim that stops being true quietly.

### What is left

| member | reason |
|---|---|
| `Shape.distribute_on_path` | the contravariance case T76 measured |
| `Flat.offset` | R-1 and B-9 collide, as T79 recorded |

## T81 — A probe that could not distinguish ✅

**§12.2 item 46. PAR-1, C-10, B-9. Corrects T79.**

`SdfSolid.partition` declared `cutsize: float` and `cutpath: str` against CSG's
`float | Sequence[float]` and `str | Path2D`, on the evidence that the wider forms raised
`TypeError`. They do.

**So does the scalar form. So does `partition()` with no arguments.**

The method is `self.to_csg().partition(**everything)`, and a field cannot be meshed without
libfive, which this environment does not have. The probe answered "raises" for every input, and
"raises for the wide form" was read as "refuses the wide form". Widened back to what it forwards
to.

### The evidence was already written down

`test_partition_returns_two_parts` carries a skip marker reading *"no libfive: a meshed SDF solid
cannot enter the CSG operators"* — the sentence that says the probe cannot work. It was not
consulted, and that skip is one of the five the suite reports on every run.

### The guard is static, because the defect is in the method

A runtime probe against a backend whose dependency is absent tells you nothing about that backend,
so no runtime check fixes this. What is checkable without running anything is the claim: a
parameter forwarded untouched is a claim about the **callee**, and may not be narrower than the
callee's. Read off the AST — which keyword arguments pass through as themselves — and it fails on
exactly the annotation T79 wrote.

### Twice now, and they failed differently

| task | probe | outcome |
|---|---|---|
| T71 | `anchor: Sequence[float]` vs an `Anchor` that builds | **disproved** the narrow type, correctly |
| T79 | `cutsize: float` vs a sequence that raises | proved nothing — the operation cannot run here |

The difference is whether the code path is reachable in the environment doing the testing. A skip
marker is where that is recorded.

## T82 — A missing engine says which engine ✅

**§12.2 item 47. E-1, E-2, E-4, M-3. New error: `BackendRuntimeMissingError`.**

Following T81's method outward — *which* operations cannot run without their engine — turned up
five, and asking what a caller without libfive actually sees turned up better:

```
use_backend("sdf")        succeeds
cuboid([20, 20, 20])      succeeds -> SdfSolid
      .vnf()              ModuleNotFoundError: No module named 'libfive'
```

Four frames down, naming neither pybosl2, nor which backend, nor what to install. A caller builds
a whole model before anything says the engine is missing. **The CSG side said the same about
`pythonscad`.**

### M-3 is why, and M-3 is right

Keeping both engines out of the import path is deliberate: `import pybosl2` works with neither
installed. But deferring an import **moves** the failure rather than removing it, and nothing was
waiting at the other end. The rule says both halves now, and each lazy handle converts the
`ModuleNotFoundError` into a `BackendRuntimeMissingError` naming the backend, the engine and the
install command. One error class, two call sites.

It derives from `ModuleNotFoundError` **as well as** `Bosl2Error` — the pairing `Bosl2ValueError`
uses. `except Bosl2Error` catches it (E-1), and a caller who wrapped a render in
`except ModuleNotFoundError` is not broken by the improvement; `error.name` is set, because that
is the attribute such a caller reads.

### Why the suite could not see it

`tests/conftest.py` installs a libfive mock, so the import always succeeds here — invisible for
the same reason T81's probe was uninformative. Observing it took removing the mock deliberately.

One guard asserts M-3's *other* half in the same file: that the conversion did not drag either
engine into the import path. Every other assertion there would pass with the import moved to
module level, which is exactly the mistake worth guarding against.

## T83 — A ratchet that reaches zero must say so ✅

**§12.2 item 48. B2-1.**

The ratchets parametrize over the files carrying debt — which is what makes a failure name the
thing to fix, and what makes them stop at zero:

```
SKIPPED [1] tests/test_option_parity.py:138: got empty parameter set for (shape)
```

**Option parity has been at zero since T63; the domain-named `Any` measure since T73. Both had
been silently skipped on every run since.** T75 fixed this exact hole in the positional-tier rule
without recognising it as a class.

The success case and the broken-scan case report identically: a scan returning `{}` because its
walk stopped reaching the package looks the same as one with nothing left to find — and looks
like a *skip*, in a suite that reports five and had trained everyone to expect a few.

Five parametrizations had the hole; all five now carry `or ["(none)"]`, and the two at zero state
their rule directly. A placeholder parameter proves the test ran; only the assertion says anything
holds.

### The guard was built twice, and the first version was the mistake it prevents

Matching the **source** of each `parametrize` and guessing ratchet-vs-data-table — set operation?
filter? — flagged eight ordinary data tables, then seven after tuning, then a different seven.
That is a heuristic fitted to the cases it flags, which T74 named as how an exemption list becomes
a dumping ground.

The symptom is directly measurable: import each test module, read the `parametrize` marks, report
any whose argument list collects nothing. No pattern, no exceptions, no tuning as the suite grows.

### Its control needed the combination, for the third time

Neutering the scan alone changes nothing — with no defect present, a scan that finds nothing is
indistinguishable from one that cannot. Only *defect planted **and** scan neutered* shows which is
load-bearing. Same as T75's geometry check and T73's dunder exclusion, and worth stating as a
rule: **a control that plants only the guard's weakening, on clean code, measures nothing.**

## T84 — The façade forwards what it declares ✅

**§12.2 item 49. B-9, A-10, D-4, S-2.**

Went after the function-length budget — the largest measure left, at 88 — and found the number
mixes two things:

| kind | example |
|---|---|
| real multi-statement bodies | `skin._rounded_prism`, 204 lines, 41 statements |
| **a single statement** | `solid.py`'s five cylinder spellings, one `return` across 55 lines |

The five name **44 parameters twice**, once in the signature and once as a dict key. They cannot
be split, because there is nothing to split. A reader lowering that budget should know which five
will not come down.

### What they have instead is duplication nothing was watching

A parameter in the signature and missing from the forwarded dict is accepted and then **silently
dropped** — no error, no warning, the shape comes back as though it was never passed. D-4's
failure by a different road: not `None` misread as "off", but a value discarded between the door
and the workshop.

All 44 do reach the backend today. The guard keeps it so, across 20 forwarding constructors on
both façades, and its control plants the real defect rather than weakening the scan (T83's rule).

### Nineteen false positives, and the design decision behind them

The argument-group objects — `placement`, `treatment`, `selection`, `texturing` — are not dict
keys and are not meant to be: `_groups` takes them as keywords and resolves them into the dict in
place. A scan knowing only about dict keys sees a third of the parameters vanish. Checking both
routes is what makes the result mean anything.

### One number is not asserted, because it cannot be measured twice the same way

A package-wide count of single-statement over-long functions is not answerable by matching a
budget entry to a name: `sdf/shapes3d.py` defines **seven** nested closures all called `sdf_fn`,
so the lookup finds whichever the walk reaches last, and the count came out 5 or 7 depending. The
assertion is scoped to `solid.py`, where the claim is exact.

## T85 — One spelling of "untyped" ✅

**§12.2 item 50. C-20, D-2.**

The domain-named `Any` measure read **zero** because it checked one spelling. Four
`profile: object` parameters stood on the exported surface the whole time — `object` accepts
everything and names nothing, the same defect in a different word.

**The same file had counted `object` as untyped since T79**, twenty lines away, in the variadic
rule. Two scans, one file, two definitions of the thing they both measure.

A second blind spot: the scan read `node.args.args` and not `kwonlyargs`, so a domain-named
parameter moved behind the bare `*` — which **T75 did to a hundred of them** — would have left the
measure without ever being retyped. Nothing had, by luck rather than design.

### The missing type was in the module's own docstring

`miscellaneous.py` has always said a profile is "a native 2-D shape, a `Path2D`/`Region`, a
`Bosl2Solid` wrapping 2-D geometry, or a zero-argument factory" — four members, named, in prose,
while the signatures said `object`.

`ProfileLike` says it in the type now and is honest about its limit: one member is a raw FFI
handle with no type to give, so the union cannot be narrower than `Any` for the checker. **The
gain is for the reader, not for mypy** — worth saying plainly rather than implying the annotation
catches something it does not.

### D-2's eight, measured and mostly left alone

Seven are internal: backend-protocol plumbing carrying the façade's forwarding dict, and helpers
taking six positional operands. The one on the public surface is `extrude_from_to(profile, pt1,
pt2)`, and three operands is what the operation **is** — extrude this profile from here to there.
No default can invent a destination, and no argument group helps, because they are the operands
rather than the configuration. A rule's remedy has to fit the case, and here it does not.

## T86 — One concept, one definition ✅

**§12.2 item 51. B2-1, C-20.**

T85 found two scans in one file disagreeing about what "untyped" means. Asking whether that was a
one-off found **three separate lists of "parameter names that mean a path"**:

| where | names |
|---|---|
| `test_polyline_parameters.py::_POINTY` | 20 |
| `test_exports.py::_POLYLINE_PARAMETERS` | 8 |
| `test_signatures.py::DOMAIN_NAMES` (the C-20 rule) | **7** |

The widest knew `vertices`, `control_points`, `contour`; the narrowest none of them. Nothing had
slipped through — by luck, not design. Merging them immediately surfaced `inward_probe(poly: Any)`,
a shapely `Polygon` returning a `Point`, which the seven-name list could not see.

### T85's own fix was an instance of the defect

Widening one constant left **two** constants in that file meaning "untyped annotation", differing
by one member. The vocabulary is one module now — the names, what counts as untyped, and T81's
`NOT_A_POLYLINE` exemption, which two rules needed and only one knew. Widening the second rule's
name list surfaced the same three `polyhedron` signatures T81 had already adjudicated, which is
what a duplicated exemption costs.

### The guard is structural, not a list

A test module may not define a set shadowing one the shared vocabulary names. Importing is the fix;
a local redefinition is how sharing comes undone.

### Not every overlap is a defect

`TIERS`, `TESSELLATION` and `FACETS` all contain `fn`/`fa`/`fs` and are three different ideas —
every tier, the tessellation controls, the facet triple — so they stay three. The parts lists
overlap for the same reason. What distinguished the merged three is that they are the **same**
concept under different names, which is why one reading zero meant nothing.

## T87 — The dimensional split is earned ✅

**§12.2 item 52. C-22 — a MUST that carried no enforcer.**

C-22 says a member on `Flat` or `Solid` alone must be genuinely dimensional, and its statement
cites three examples of the defect:

| example | state |
|---|---|
| `spin` on `Flat` alone | fixed at some point |
| `xflip`/`yflip` on `Flat` alone | **still open** |
| `up`/`down` on `Solid` alone | genuinely dimensional — recorded with the reason |

The rule had been pointing at `xflip` in the requirements registry with `enforced_by = []` beside
it. Same shape as T71's D-4, and the second time this campaign has found a requirement stating a
defect nobody was reading.

### The asymmetry was sharper than "not implemented"

All four implementations carried `xflip_copy`, `yflip_copy` and `zflip_copy` — inherited from
`Distributable`, so present in both dimensions by construction — while the plain flips were
written per-dimension and only 2-D got them. **A solid could make a mirrored copy of itself and
could not simply flip.** The `*_copy` forms beside it made the gap invisible to anyone reading the
class for "can this mirror?".

### `zflip` is absent everywhere and is not this rule's business

`zflip_copy` exists on all four and the plain form on none — an inconsistency of its own, not an
asymmetry *between dimensions*. Recorded rather than folded in: quietly widening a task to
whatever is nearby is how a rule's scope stops meaning anything.

### The allowlist asks for the dimension, not the history

Thirty-five members stay one-sided with a reason each — `linear_extrude` is the crossing itself,
`vnf` and `export` need a mesh, the half-cuts need a third axis. The test that keeps it honest is
the one asserting `xflip` is **not** in it: an allowlist entry is one edit away from excusing
exactly what the rule points at, which is how the original defect would have survived a guard
written less carefully.

## T88 — Strokes scale together ✅

**§12.2 item 53. S-25 — a MUST that carried no enforcer.**

Two claims. The trimming one already had a guard under another name: T65 established that an
arrow's tip lands on the point it was given, so that file is named in the requirement rather than
duplicated.

### The scaling clause fails at the default settings, and that is not a defect

| width | overhang / (width/2), default `fn` | with `fn=64` |
|---|---|---|
| 2 | 0.809 | 0.999 |
| 4 | 0.832 | 0.999 |
| 8 | 0.971 | 0.999 |

`fa`/`fs` give a larger sphere more facets, and an inscribed polyhedron approaches its ideal as
the count rises — so a stroke twice as wide is more than twice as close to its own ideal.
**A scaling rule measured without fixing the tessellation measures the tessellation**, which is
B-9's distinction arriving in a rule that does not mention it.

## T89 — Masks cut what they name ✅

**§12.2 item 54. S-28 — a MUST that carried no enforcer. Two geometry defects found.**

The task arrived as a coverage report naming four lines: `xflip`/`yflip` on both backends, added
in T87 and never called. They were real, and the fix was two tests. Asking what *else* was in that
position — declared, exported, and invoked by nothing — found **six of 87 protocol members**, one
of which was a property-access artefact. Exercising the other five is `tests/test_untested_protocol_members.py`.

### Reading `cove_edges` closely enough to call it found the defect

| mask | area at r=3 | what the name promises |
|---|---|---|
| `roundover` | 1.99 | corner less the quarter-disc — **1.99** ✅ |
| `cove` | 1.99 | the quarter-disc — **7.13** ❌ |
| `groove` (w=3) | 0.06 | width × depth — **4.53** ❌ |

`Mask2D.cove` swept its arc about `(radius, radius)` over 180°–270°, which is `Mask2D.roundover`'s
arc *exactly*. The two returned the same polygon; cove's only difference was two duplicated
vertices. So `cove_edges` rounded. A cove's arc is centred on the corner, so it bulges away and the
mask scoops the corner out.

`Mask2D.groove` traced the channel's outline — up one wall, along the floor, down the other, then
back around an outer rectangle one `excess` bigger — which closes into a frame `excess` thick
enclosing nothing. It cut **2.4mm³ off a 30×30×20 box where a roundover of the same size took
396**, and the area stayed ~0.06 at every width. The channel just needed filling.

### A mask's area is not a free parameter

A mask is a cutter cross-section: whatever the polygon encloses is what gets removed. That makes
every profile's area a closed form, and it is the only property that distinguishes a correct
profile from one that builds, exports and cuts *something else*. Nothing downstream reports the
difference, and the constructor spellings everyone tests do not go through the masks at all.

### Fifth time a defect was invisible to every test that looked at one thing at a time

Cove's area was **self-consistent** — it was a correct roundover. Every question a single profile
can be asked, it answered. What located it was comparing the profiles *to each other*, so the guard
asserts both: each area against its closed form, and no two profiles equal as polygons (compared
with duplicates collapsed, since duplicates are how cove hid). The control planting cove's old arc
trips both assertions; the one planting groove's outline trips the area.

S-28's own clause — constructor and mask agreeing — is the third assertion, and it holds:
`cuboid(rounding=3)` against the same cut as a mask differs by 0.20%, chamfer by 0.27%.

### The one test that touched `groove` asserted its vertex count

`test_mask2d_groove` checked `len(path) == 8` and passed the whole time the profile was wrong —
eight being exactly what it takes to trace a channel's outline. A vertex count cannot tell a cutter
from a scratch, and it is the assertion most likely to be reached for when a shape has no obvious
scalar. It now asserts the two numbers the caller supplied: the span is the width, the floor is at
the depth reference.

### A third defect, measured and left for its own task

Asking whether each profile is a *simple* polygon — shoelace area against even-odd fill, which
agree iff the loop does not cross itself — separates five from one:

| mask | shoelace | filled |
|---|---|---|
| roundover / cove / chamfer / groove / step | — | agree to 0.3% |
| `tear` | 1.110 | **2.903** |

`Mask2D.tear(3)` also reaches `x=5.12` and `y=-1.24` on a corner every other profile keeps inside
`[-0.01, 3]`. The source says why: the arc sweeps 135° past 180° rather than 45°, and the tip is
placed at `r * (1 - sqrt(2))` — negative — where the arc it should meet ends at `r * (1 - 1/sqrt(2))`.
A cutter that crosses itself has no interior, so *what it removes* is undefined.

It is **not** fixed here. The correct profile is a question about BOSL2's teardrop convention, not
about this polygon, and guessing it is how the other two got written. It is a `strict=True` xfail
carrying the measurement, so fixing it must delete the entry rather than quietly pass.

### Two of the three failures in writing this were mine, not the code's

`intersect` takes an `AttachTag`, not a solid — `&` is the boolean. And the edge treatments are
lazy, so `chamfer_edges(...)` without `.realize()` returns a solid with the treatment merely
attached and measures nothing. Both looked like defects for as long as it took to read the
signature. The third was the real one.

## T90 — The teardrop mask leans 45 degrees ✅

**§12.2 item 55. S-28. Closes the defect T89 measured and left.**

T89 found `Mask2D.tear`'s polygon crossing itself and did not guess at the fix, landing it as a
`strict=True` xfail carrying the measurement. The convention was in the repo the whole time:
`os_teardrop` in `pybosl2/skin.py` says a teardrop "transitions from a 1/8th circle into a straight
line at `max_angle` degrees relative to the vertical wall", and generates exactly that.

| | was | is |
|---|---|---|
| arc sweep off the wall | 135° | **45°** |
| tip | `r(1 − √2)` = −1.24 | `2r(1 − 1/√2)` = **+1.76** |
| shoelace vs filled area | 1.110 vs 2.903 | **1.787 vs 1.784** |
| bounds at r=3 | x to 5.12, y to −1.24 | **inside [−0.01, 3]** |
| steepest lean from vertical | — | **45.00°** |

The tip was the *negative* of the point the arc has to meet: `1 − √2` where `1 − 1/√2` was wanted.
Sweeping 135° carries the arc back out around the far side of the centre, which is where x = 5.12
came from, and the negative tip then closed the loop across itself.

### T89's groove fix reached further than it looked

`Mask3D.groove` extrudes `Mask2D.groove`, so the 3-D cutter was carrying the same defect:
**0.804mm³ where it should be 80.4** — a hundredfold — for `width=4` on a 10mm cube. Measured by
putting the old profile back rather than inferred from the call graph. Nothing in the 3-D family
had its own defect; it inherited one, which is the case a per-class test suite is least likely to
find, because each class looks correct against its own expectations.

### The strict xfail did its job, visibly

Fixing `masking.py` turned the entry into `XPASS(strict)` — a failure — so the record could not
rot into a quiet pass. That is the whole reason to prefer a strict xfail carrying a measurement
over a comment or a backlog row: it is the only form of "known defect" that breaks when the defect
goes away.

### The control that justifies the third assertion

Three of the four assertions on `tear` fire on the original defect. The fourth is earned by a
different control: leaving the arc correct and setting `_MAX_LEAN` to 60 gives a profile that is a
simple polygon, sits inside its corner, and is **unprintable**. Only the overhang measurement
catches it — T62's measurement, which was written for the constructor spelling and never reached
the mask.

## T91 — Every part builds ✅

**§12.2 item 56. C-14a — a MUST that carried no enforcer.**

C-14a is written as a docstring rule: `.shape` means the finished `Solid`/`Flat` on a part and the
**raw native handle** on a backend wrapper, and docstrings must say which. Asserting it on the
objects costs nothing on top of building them, and building them was the part nobody was doing.

### Nothing built every part on the backend that works

| test | what it does with a part | what it would notice |
|---|---|---|
| `test_parts_are_lazy` | constructs it | that it built something too early |
| `test_parts_backend_coverage` | builds it **on SDF** | that it fails where it should refuse |
| — | builds it on CSG | *nothing did this* |

Twelve parts are listed CSG-only, so on SDF they refuse — and **a refusal that arrives first makes
every argument behind it unfalsifiable**. Both modules passed `"trapezoidal"` as `ThreadedRod`'s
*profile*, which is a list of `[x, y]` points in pitch units. `__init__` accepted it, because
iterating a string yields characters and `[list(row) for row in profile]` turns it into
`[['t'], ['r'], …]`; `shape` then raised a raw `ValueError` from a different method than the one
called wrongly. Neither module was ever in a position to see it.

`test_threading.py` builds the same parts correctly with a real profile, so the parts were never
broken — the *fixtures* were, in the one place nothing could check them.

### The two copies were the mechanism

Both modules carried their own discovery walk and their own argument table, identical in effect.
The wrong profile was in both. They now share `tests/part_fixtures.py`, which is also what the new
test needs — a third copy was the alternative.

### What C-14a is enforced as, and what it is not

The prose clause is enforced as an **annotation** requirement rather than literally: 49 of the 51
`shape` docstrings name no type at all, while all 51 annotations do, so requiring the docstrings to
repeat the signature would add prose without adding information. The object-level invariant — a
part's `.shape` is never a `PyOpenSCAD` — is the one with teeth, because a part handing back its
wrapper's handle would *mostly work*. The wrapper side's own wording stays a review obligation, and
the note in the registry says so rather than claiming the whole rule.

### The repo's own meta-guard caught this task's first draft

`test_every_part_builds_on_the_csg_backend` opened as `assert built is not None`, and
`tests/test_assertion_quality.py::test_no_test_asserts_only_that_a_result_exists` failed it by
name. It was right: a part that builds an *empty* solid returns something. It now asserts the
extent, and all 51 are positive on all three axes. A guard written to stop this being written was
the thing that stopped it.

### Controls

Restoring the `"trapezoidal"` string fails four tests; making one part `return self._solid.shape`
instead of `self._solid` fails three, including the native-handle assertion on the part that did
not otherwise break.

## T92 — A cache is a cache because of what it holds ✅

**§12.2 item 1. C-14 / O-2. Two entries on a shrink-only list were never defects.**

`EAGER_PARTS` lists the parts that build geometry in `__init__`, and the figure it produces is
quoted in SPEC §12.2. It said 8. Six is right.

| `_shape` after `__init__` | parts | eager? |
|---|---|---|
| `CsgSolid` / `Path2D` in a cache | HoseSegment, ManfrottoRC2Plate, PhillipsMask, RobertsonMask, SparseCuboid, Rack2d | yes |
| `NutShape` — **an enum** | `Nut`, `ThreadedNut` | **no** |

The detector was `getattr(part, cache) is not None` over the names `_shape`, `_solid`,
`_geometry`. But `_shape` is equally the obvious name for a *parameter*: `Nut` and `ThreadedNut`
both take `shape: NutShape` and store it as `self._shape`. An enum assigned in `__init__` read as
a solid built in `__init__`.

### A false entry on a shrink-only list stays forever

The list is documented as only shrinking, and that is what makes this worse than a wrong number.
Anyone who set out to convert `Nut` to laziness would find it already lazy, find nothing to fix,
and leave the entry alone — there is no step in the process at which a false positive comes off.
The two other places that asked the same question (`test_reading_a_derived_property_never_triggers_a_build`
and the `Screw` example) carried the same raw check, so the mistake was three-for-three.

The fix is to ask what the attribute *holds*: geometry is a `pybosl2` object that is not an `Enum`.

### The same artefact had already corrupted the next measurement

Measuring S-46 — how many parts answer a dimension without building — first gave **15 parts and 27
properties**. With the corrected detector it is **13 and 16**, and all 16 sit on the six genuinely
eager parts, where a set cache is expected rather than a finding. The first run also attributed
every property read *after* the first build to the build, because the cache stays set; re-reading
with a fresh instance per property was the other half. Two instrument errors in one probe, both
found by disbelieving a number before using it.

### Controls

Making a part build in `__init__` for real is caught (the count goes 6 → 7). Restoring the
name-based detector brings back exactly `Nut` and `ThreadedNut` and the count goes back to 8.

## T93 — A part answers without building ✅

**§12.2 item 57. S-46 — a MUST that carried no enforcer.**

The spec objects existed and the parts tests read dimensions off them, so the rule looked kept.
Nothing required a *new* part to do it, and **seven had no public property at all**: five cubetruss
parts, `Worm` and `Rack2d`. Their arguments went into an opaque `self._args` tuple, under this
comment:

> The spec above is all a caller needs to *measure* this part; the geometry below is deferred to
> `shape` (SPEC C-14, PLAN O-2).

True of the parts it was copied from. False where it had landed — there was no spec above, only a
tuple. They now resolve their dimensions in `__init__`, which costs nothing, and `_build` uses what
`__init__` already worked out rather than recomputing it.

### Two clauses, because S-46 and C-14 own half each

| clause | owner | applies to |
|---|---|---|
| exposes at least one queryable dimension | S-46 | all 51 |
| answers its **whole** catalogue without building | S-46 | the 45 not on `EAGER_PARTS` |
| the two sets agree exactly | both | the seam |

The third is the one that matters: without it a part could lose its laziness and stay green by
being eager, or gain laziness and leave the ratchet overstating the gap — which is exactly what
T92 found sitting in `EAGER_PARTS` for two entries.

### "At least one" survived the defect it was meant to catch

The second clause first asked whether *any* property could be read without building. The control —
plant a build inside one property of a part that has four — **passed**. Three clean dimensions were
enough to satisfy it. Requiring every property is what makes the control fail, and it holds today
with no exceptions.

### A third scope hole in a scan, in three tasks

`vars(cls)` sees only a class's own properties. It counted `HerringboneGear` as exposing nothing
when it inherits `SpurGear`'s entire catalogue, putting the gap at 13 instead of 12. That is the
same shape as T92's cache-by-name and T92's read-after-build: the instrument was wrong three
separate ways before the number was worth acting on, and each was found by disbelieving it first.

## T94 — Every turtle command is honest ✅

**§12.2 item 58. E-1, E-4, E-P2. Four defects in one 161-line dispatch.**

Reached from the function-length ratchet rather than a requirement: `Turtle3D._command` is 161
lines and `_compound` 160, and a dispatch chain that long has room for the cases nobody wrote a
test for. G-8 already says why the guard has to be a matrix — *a per-case test only ever finds the
case it was written for*. The matrix found four.

| command | what came out | should be |
|---|---|---|
| `rot` | bare `ValueError` from a matmul | `Bosl2ValueError` naming the command |
| `arctodir` | bare `ValueError` from `rot_from_to4` | ditto |
| `arcrot` | bare `IndexError` from `rot_decode` | ditto |
| `arcxrot` | **`NaN`, no exception at all** | a refusal |

Three `assert sz is not None` also validated `cmd.size` — a caller's value — at an `-O`-erasable
assert (E-4, E-P2).

### `arcxrot` was broken from the default heading

Both arc branches divided by `‖projv‖`, the heading with the turn axis projected out. That is zero
exactly when the turtle already points along the axis it is turning about. **`arcxrot` turns about
`[1, 0, 0]`, and the turtle starts pointing along `[1, 0, 0]`** — so the *first* `arcxrot` in a
program divided by zero and wrote `NaN` into every transform it produced. No exception, no warning
a caller would see, just an unusable turtle.

This is why the matrix asserts the state is **finite** and not merely that nothing was raised. A
command that returns normally having written `NaN` passes every test that only asks whether it
threw. The two arc branches now share one guarded helper instead of each carrying the division.

### The bare-assert guard had a scope hole, and it was one line wide

`test_no_bare_assert_stands_in_for_validation` only inspected asserts touching the enclosing
function's **parameters**. `_command`'s parameters are `cmd` and `index`; `sz = cmd.size` is a
local. Three asserts on caller data, invisible.

Widening to *all* locals would flag **46**, nearly all legitimate `is not None` narrowing after a
computation. Widening to locals bound **straight** to a parameter or one of its attributes, with
nothing in between, flags exactly **3** — these three. The distinction is the one the rule already
makes: once a value has been through a computation the assert narrows a result; bound directly, it
still screens an argument.

### Controls

Removing the zero-length guard fails `ARCXROT` and the named NaN test; removing `rot`'s shape check
fails `ROT`; restoring one `assert sz is not None` is caught by the widened scan, which named the
file, the line and the variable.

## T95 — The matrix had the hole it was written to close ✅

**§12.2 item 59. E-1, E-4. Corrects T94.**

T94 built a matrix over every `TurtleCommandType`, on both turtles, and found four defects. It
built each command with `is_compound` left at its default `False`. So all 40 cases went down
`_command`, and **`_compound` — the other 160-line branch — was never entered.**

It carried the same two defects, selected by the *other* axis:

| compound `rotation_type` | what came out |
|---|---|
| `ROT` | bare `IndexError` from `rot_decode` |
| `TODIR` | bare `ValueError` from `rot_from_to4` |

On all nine arc commands: **18 combinations**, none of them reachable by enumerating command types.

### A matrix over one axis of a two-axis dispatch is a per-case test wearing a loop

That is the same criticism T94 made of the code it was fixing. The dispatch takes `cmd_type` *and*
`rotation_type`; enumerating one of them is not a matrix, it just looks like one from the test
report — 80 cases passing, an entire branch untouched. Both axes are enumerated now, 880 cases.

### The four sites are now one validator

`rot` and `arcrot` want a rotation matrix; `arctodir` and a compound `todir` want a direction
vector. Four call sites had the same missing check — two in each dispatch — and T94 fixed two of
them with two copies of the same code, which is how the other two stayed invisible. One
`_rotation_spec` serves all four.

### A parametrization that reaches nothing is the failure mode, so it is asserted

`test_the_compound_branch_is_actually_being_entered` spies on `_compound` and requires a compound
command to arrive there. Without it, a change to what `is_compound` means would route all 880 cases
back down `_command` and the whole compound half would go quietly vacuous — which is precisely what
had already happened once, silently, for the run this task exists to correct. The control confirms
it: disabling the compound branch fails that test and nothing else.

## T96 — The pointy vocabulary missed `corner` ✅

**§12.2 item 60. C-7a, T-4b.**

Reached from the length ratchet again: `path2d.arc` is 154 lines with 18 parameters and five
documented calling conventions. Probing each convention against what it promises geometrically
found the conventions sound — and the plumbing around them not.

| | |
|---|---|
| `arc(corner=)` | three points typed `Sequence[Sequence[float]]` — raw points in a public signature, which C-7a forbids |
| `arc(points=[P0, P1])` in the docstring | a call `require_path` **refuses** |

Same for `flat.circle(corner=)` and `shapes2d.circle(corner=)`. All three now take a `Path2D` and
call `require_path` on it; `flat.circle` is recorded as guarded by delegation, as its `points`
already was.

### Why two enforced guards both missed it

C-7a and T-4b are enforced by `tests/test_polyline_parameters.py`, and **both are keyed on
`DOMAIN_NAMES`** — the shared vocabulary of parameter names that mean an ordered set of points.
`corner` was not in it. A name-based scan cannot report a name it does not know, and nothing
executes docstring prose, so the wrong example sat beside the unguarded parameter undisturbed.

### The limit is real, so it is written down rather than papered over

The obvious fix — add every name with the raw-points *shape* — is wrong. Eighty-nine public
parameters match that shape and most are not polylines at all: `bbox` is a min/max pair, `faces`
are index lists, `matrix`/`transforms` are matrices, `data`/`field` are height grids. Worse, the
same name differs by site: **`path_text(top=)` is an up vector while `rounded_prism(top=)` is a
profile**, and `_trunc_cube(corner=)` is a single point. So names are added only after reading each
use, never by pattern, and the vocabulary now says so.

Left unconverted, deliberately and named: `rounded_prism(top=)`, `path_join(other_paths=)` and
`trim_ends(body=)` are genuinely pointy and genuinely out of scope for a task about `corner`.

### A measurement error I made and caught

`endpoint=False` looked like a silently ignored parameter — 17 points either way. It is not: it
asks `arc_points` for `count + 1` and drops the last, so the *count* is unchanged and the
*spacing* is not. The last point lands at 84.71° instead of 90°. I had compared lengths, which is
not what the parameter promises. Checked before changing anything.

### Controls

Reverting `corner` to a raw annotation is caught by name. Removing `corner` from the vocabulary is
caught too — by the stale-delegation check, since the row recording `flat.circle::corner` then
refers to a parameter the scan no longer reports. The vocabulary cannot shrink in silence.

## T97 — Two styles, one test ✅

**§12.2 item 61. G-8. A test gap, not a code defect — and the code is correct.**

`VNF.vertex_array` picks a per-cell triangulation from a ten-member enum, and every member had its
own test. Each asserts the same six facts — vertex count, face count, validity, z-bounds, volume.
On the 3×3 warped grid they share, **those six are identical for `MIN_EDGE` and `MIN_AREA`**.

Making `MIN_AREA` compute `MIN_EDGE`'s criterion leaves the whole suite green: **75 passed.**

### The code is right; I measured before concluding otherwise

* All ten styles produce distinct triangulations — verified on a six-surface panel.
* `MIN_AREA` never triangulates to more area than `MIN_EDGE` — 600 random grids, no violation.

So this adds no fix. It adds the assertion that was missing, and says so.

### Why the shared fixture could never separate them

Over a **height field on a regular x/y lattice** — which the 3×3 warped grid is, and which
`heightfield` builds — the shortest diagonal is always also the least-area diagonal. `MIN_EDGE` and
`MIN_AREA` are genuinely the same function there. They part company only on a general quad grid,
the kind a sweep or a skin produces:

| cell corners | grids tried | separated |
|---|---|---|
| height field, 3×3 | 400 random | **0** |
| height field, 4×4 | 600 random | 1 (same total area) |
| free in all three axes | 8000 random | **934, `MIN_AREA` better every time** |

A fixture cannot distinguish two criteria that coincide on every input it can express. One
separating cell is kept as a constant, so the test is deterministic and says what it is for.

### A panel of one surface would have been worse than none

On a symmetric saddle, `DEFAULT`/`CONVEX`, `ALT`/`CONCAVE` **and** `MIN_EDGE`/`MIN_AREA` all
coincide — three false positives from one fixture. That is a property of the saddle, not the
styles, and it is why the guard requires each pair to be separated by *some* surface in a panel
chosen for curvature sign and symmetry rather than asserting on a single grid.

### Controls

Aliasing `MIN_AREA` to `MIN_EDGE`: the old tests pass, the new guard fails on exactly the pair and
the area assertion. Aliasing `CONCAVE` to `CONVEX`: caught by the pair that names them. The first
control is the whole argument for the task.

## T98 — One enum, two vocabularies ✅

**§12.2 item 62. E-1, E-2, G-8.**

Asked the enum-matrix question of **every** behaviour-selecting enum rather than one more by hand.
Thirty-three enums; four with a public dispatch site and few enough members to probe exhaustively.
Three came back clean — `SweepMethod` (3 distinct volumes), `RoundingMethod`, `MinkowskiJoin` — and
`PartitionCutType` did not.

### What was wrong

A misspelt pattern escaped the library's error family. `PartitionCutType(cutpath)` raises a **bare
`ValueError`**, so `cutpath="jigwas"` came out of the enum rather than from `pybosl2`, and
`except Bosl2Error` missed it (E-1). It now refuses as a `Bosl2ValueError` that names the eight
tiling patterns (E-2).

And the enum's docstring read *"Cut profile style for `partition` and `partition_mask`"* while four
of its twelve members cannot be used with `partition_mask` at all. **One enum serving two
vocabularies**, saying so nowhere.

### I got the second half wrong first, and a test told me

Four members — `square`, `triangle`, `halfsine`, `semicircle` — refuse as mask cutpaths. I read that
as G-8's case (an advertised member nobody built) and changed the refusal to
`Bosl2NotImplementedError`. That broke `test_section_only_cut_types_are_refused_as_mask_subpaths`,
whose docstring says: *"These exist as partition_path sections but have no tiling form; say so
rather than guess."*

**A category difference is not unfinished work.** Framing it as a gap promises a feature that is not
coming. The decision had already been made deliberately and the test was holding it; breaking the
test is what showed me. Reverted — it stays a `Bosl2ValueError`. What was genuinely wrong was the
*message*: "unsupported cut type … use a PartitionCutType member or its name", read by a caller who
had passed exactly that.

That existing test pinned the literal substring `unsupported cut type`, so a strictly better
message read as a different reason — **the same weakness T62 corrected for the backend refusals**.
It matches on meaning now.

### Two of my probes were wrong before either finding was real

| probe | what it reported | why |
|---|---|---|
| `(vertex count, volume)` | `comb` == `finger` | a symmetric cut removes the same volume at any flank angle — 2° vs 20° — exactly T97's trap |
| `partition_mask(l=…)` | **every** pair collapsed | wrong keyword, so all twelve raised identically |

A probe where everything fails the same way reports perfect agreement. Compared on vertex
positions, `comb` and `finger` differ.

### Controls

Un-catching the enum's `ValueError` fails the family test. Restoring the vague wording fails eight.
Dropping a pattern from the enum docstring fails the agreement test, and so does adding a tiling
one to it — both directions.

## T99 — The budget's justification, checked ✅

**§12.2 item 63. PAR-1, E-1. Budget 20 → 19.**

`DIFFERENCE_BUDGET = 20` records shared parameters whose annotations differ between the backends,
tolerated on one stated ground:

> all of them a `| None` the façade normalises before either backend sees it

That is a claim about behaviour, sitting in a comment, read by nothing. **Nineteen of the twenty
held. `heightfield.size` did not.** Its CSG spelling defaulted to `(100, 100)` rather than `None`,
so the `None` its SDF twin accepts reached a subscript as
`TypeError: 'NoneType' object is not subscriptable`. The budget had been recording a *behavioural*
difference as a spelling one.

### I read the table backwards first

The rows are `(name, parameter, sdf, csg)`. I printed them labelled `csg, sdf` and spent three
probes concluding the dangerous direction was the common one, then testing the *wide* side of each
difference for a `None` it obviously accepts. Both conclusions were artefacts of the mislabelling.
Driving the probe from the table rather than from a hand-written list is what fixed it.

### The 247-parameter form was measured and not built

Checking every shared parameter where *either* side allows `None` — 247 of them — finds three raw
errors, and all three are the fixture's fault: `rect_tube.size1/2` get a three-element `size`, and
`heightfield.data` is a declared difference and required besides. A sweep that needs a per-shape
fixture to avoid false positives is not a sweep. The guard stays scoped to the rows the budget
actually tolerates, which is what its justification is about.

### The first control planted half the defect, so it measured nothing

Removing the normalisation while leaving the widened annotation makes the row *leave* the
difference list — so the guard, which checks only rows that still differ, had nothing to check and
passed. The defect is the pair: a narrow annotation **and** no normalisation. **T83's rule, met
again from a new direction** — a control has to reproduce the defect, not one of its halves.

## T100 — The SDF backend has a sweep, and it is not the façade's ✅

**§12.2 item 2. PAR-1. Coverage unchanged at 40 of 51. No fix — a reason corrected.**

`WireBundle`'s refusal read:

> sweeps each wire along the route with `path_sweep()`, and a swept tube that follows bends is a
> non-convex mesh with no distance-field form

The first clause is true of the CSG implementation. The second looked false: **the SDF backend has
its own `path_sweep`, it builds a round profile along a bent route as a field, and the backend
registry already exposes it under that name.** Nothing asks — `Path3D.path_sweep` meshes and calls
`polyhedron()` whatever backend is active. That is the shape of T41's finding, where `texture=` was
declared impossible by three records that had read the CSG signature rather than the CSG code.

### It is not that finding, and I had to build the fix to find out

I routed the façade to the native sweep and `WireBundle` built on both backends with agreeing
extents. Then I offset the profile from its origin — which is exactly what hex-packing the wires
does — and the two sweeps are not the same function:

| route, offset | façade (mesh) centre | `sdf.path_sweep` centre |
|---|---|---|
| straight, 0 | `[10, 0, 0]` | `[10, 0, 0]` |
| straight, 3 | `[10, 0, **+3**]` | `[10, **−3**, 0]` |
| bent, 0 | `[10.32, 9.68, 0]` | `[14.6, 5.4, 0]` |

On a straight route the façade sends the profile's y to world **z** and the native sweep to world
**−y**. On a bent route they do not agree about where the solid *is*. **The sizes match in every
row**, so the agreeing-extents check I had been pleased with would have passed all of it.

So the delegation is reverted. Dispatching would have built every wire in the wrong plane on one
backend, silently — the thing `polyhedron()`'s own refusal promises not to do.

### What landed is the corrected reason, and the measurement

The gap stands, but its stated reason was wrong: not that a swept tube has no distance-field form —
it plainly has one — but that **the backend's own sweep does not build the same solid.** Closing it
means reconciling two sweeps, not routing to one. The refusal now says that.

A `strict=True` xfail carries the numbers, with a second test pinning *which* disagreement is
present so a move to some third convention cannot pass as progress. Not fixed here because
guessing a frame convention is how T89's two mask profiles came to be wrong.

**The other reason given — "only its analytic box can be read" — was false, and T119 replaced the
comparison.** A matching box is indeed not evidence of a matching field, but the field evaluates to
exact signed distances, so the two solids can be compared at the CSG mesh's own vertices. Asked that
way: the straight route differs by *exactly* a −90° turn about X (0.0000 at all 48 vertices), and the
bent route is not a rigid motion at all, the worst departure being +0.3162 behind the route's start.

### The instrument that nearly let it through

My first check was `bounds().size`, on both backends, and it agreed to 1.5mm. The centres differ by
3mm on the same call. **Fourth time this session a size-or-volume signature hid a shape
difference** — T97's `MIN_EDGE`/`MIN_AREA`, T98's `comb`/`finger`, T99's inverted columns, and
this. Extent is the measurement that survives being wrong.

## T101 — A sweep never returns NaN ✅

**§12.2 item 64. E-1, E-2, E-4. Closes the two gaps T100 named, and a third behind them.**

T100 measured two `path_sweep(tangent=)` defects and left them recorded. Fixing them found a worse
one.

| input | before |
|---|---|
| `tangent=` shorter than the path | raw `IndexError` naming a numpy axis |
| `tangent=` uniform, right length | raw `ZeroDivisionError` |
| a path with a **repeated point** | **built a solid with `[nan, nan, nan]` bounds** |

The first two are rude. The third is silent — the sweep **returned**, so nothing raised and nothing
warned, and the caller held a solid that measures as nothing. **T94's `arcxrot` in a different
file**, which is why the guard asserts finiteness as well as asking what was raised: a test that
only checks for an exception passes every row above.

### Each cause is arithmetic on a vector with no length

* `% npts` makes a short `tangent=` index *legal*, so the failure surfaced inside numpy rather than
  at the call that was wrong.
* `v2 @ v2` is zero exactly when the reflected tangent already **is** the next tangent, so the
  second reflection of the double-reflection frame is the identity. A degenerate case of the
  algorithm, not a bad input — and uniform tangents are the obvious thing to pass. A 2-D tangent
  becomes one once padded to three components.
* `v1 @ v1` is zero when two path points coincide. That one propagates `NaN` rather than raising,
  because numpy divides a float array by zero instead of refusing.

### Refused, not deduplicated — and the difference matters

`Path3D.deduplicate()` exists and the refusal names it. Dropping the point silently would have been
easier and wrong: it **renumbers the path**, and `tangent=` and the per-point forms of `scale=` and
`normal=` are matched against that numbering. A silent dedup turns a correct call into a length
mismatch, or applies the wrong value at every point after the duplicate. The guard checks the named
fix reproduces the *hand-written clean path's* answer, not merely that it builds.

### My first control proved less than it looked

Removing the repeated-point guard failed only the test that names the refusal. The general
assertion — *no sweep returns NaN* — stayed green, because its route list held a near-coincident
pair (1e-7 apart) and no exact duplicate. **The general form is the one that would have caught this
class before anyone knew to look for it**, so it has to contain the case. Added; the control now
fails both.

### The length check then found a real geometry defect

Requiring one tangent per path point broke `test_stl_render.py::test_sweep`. The route had **no**
duplicates — `Bezier.sweep` was passing **n+1** tangents.

It builds the list segment by segment, and consecutive segments share a junction that `path_curve`
emits **once**. Both copies of the junction tangent were kept, so the list ran one long and
**every tangent after the first junction was paired with the wrong path point.** At the junction a
frame built from `tangent[i]` sat 15.2° off the path's local direction where `tangent[i+1]` sat
1.25° off.

Surplus at the end of a list indexed `[i % npts]` is read by nothing, so a quiet misalignment was
the only symptom — and the one test that renders this exact call asserts `ntris > 0` and
`volume > 0`, both of which a misaligned sweep satisfies perfectly.

### Two copies of the loop, and fixing one revealed the other

`sweep` and `sweep_transforms` carry the same five lines. I fixed `sweep`, and the count check
still reported a mismatch — which is how the second was found. A duplicated loop is a duplicated
defect, the same shape as T100's four rotation-validation sites.

### Asserted by refinement, not by tolerance

A correctly paired tangent list is wrong only by discretisation, so its error **halves** as the
step count doubles: **3.65° → 1.81° → 0.90°**. A list shifted by one point stays wrong by about the
turn between neighbouring points however fine the sampling. That distinction is the assertion —
a fixed tolerance would pass either at a coarse enough setting.

### Three instrument errors before any of this was measured

* The obvious bezier path is **not C1-continuous** at its junction, so the curve's own tangent
  legitimately differs from the local chord by half the corner angle. Measuring it put the "error"
  at 48° both before and after the fix. The guard uses a path built to be smooth there.
* A probe script run as `python3 /abs/path/measure.py` has **its own directory** on `sys.path[0]`,
  not the working tree — so `import pybosl2` loaded the **installed** copy and reported the same
  numbers with the fix present and absent. **T68's stale-install trap**, in a new disguise.
* Reconstructing the tangent list by hand to measure "before" gave 9.70° against 6.25°, because my
  reconstruction hardcoded `endpoint`. The number worth quoting is the one taken from the call
  itself.

### Measured and left

An exact reversal (`out and straight back`) refuses with `Cannot normalize a zero vector` — in the
`Bosl2Error` family, so the contract holds, but the message names neither `path_sweep` nor the path.
Recorded here rather than chased.

## T102 — The facet arithmetic lives in one place ✅

**§12.2 item 65. R-P3 — a requirement that named its own failure mode and carried no enforcer.**

T100 and T101 each found a duplicated block carrying a duplicated defect, so I asked it of the
whole package: 31 function pairs share >80% of their body. Most are legitimately parallel — the
boolean operators, the set operations. One pair had **different names**: `Path2D._offset_segs` and
`sdf.paths._frag_count`, near-identical bodies. That is three implementations of OpenSCAD's
`$fn`/`$fa`/`$fs` rule, counting `_helpers.frag_count`.

### The copies had drifted in the one way that matters

`frag_count` fills in the ambient `use_defaults(...)` values before OpenSCAD's own `$fa=12/$fs=2`.
The copies went straight to the fallbacks.

| | |
|---|---|
| `offset(radius=5)` under `use_defaults(fn=64)` | **20 points** |
| `offset(radius=5, fn=64)`, no ambient block | **68 points** |

The same 64; one of them honoured. R-P3 names this exactly: *"new leaf constructors SHOULD route
through those rather than re-implementing the `$fa`/`$fs` arithmetic."*

### Enforced two ways

| check | catches |
|---|---|
| the arithmetic appears in exactly one function | a new copy, cheaply and exactly — R-P3's own wording |
| the resolvers agree under an ambient block | a fourth copy that happens to delegate right, and the behaviour the rule is *for* |

### The sweeping version was measured and rejected

Asking all **52** public callables that take `fn=` whether their vertex count responds to
`use_defaults(fn=8)` against `fn=64`: **43 unbuildable** from generic arguments, and **5 false
positives** — `cube`, `cuboid`, `prismoid`, `rect_tube`, `regular_prism` are flat-faced, so `fn`
legitimately changes nothing. Given a `rounding=`, every one responds (cuboid: 48 → 2176 vertices).
A sweep needing a per-shape fixture to avoid false positives is not a sweep — **T99's verdict on its
own 247-parameter form, reached again.**

### G-5 removed a second copy once already

R-P3's note already said, before this task: *"Resolving once at the point of use is a structural
habit; **nothing counts the resolution sites**. G-5 removed the second implementation of the rule
itself."*

So a copy was found and deleted once, the note recorded that nothing was counting, and **two more
grew back.** Deleting a duplicate does not stop duplication; counting does. That sentence was the
task sitting in its own note, unread, exactly as S-28's note had been naming its missing test in
T89.

### The repo caught me citing the wrong layer

Every citation I wrote said **SPEC R-P3**. It is `PLAN-R-P3` — a mechanics-layer rule, not a
contract one — and `test_every_qualified_citation_resolves` named all six sites. Two layers, two
prefixes, and a plausible-looking citation that resolves to nothing; the only reason it is not now
sitting in the source is that something reads citations back.

### `fa` cannot be used to test this

At radius 5 the `fs` term dominates every plausible `fa`, so `use_defaults(fa=3)` reports 16 whether
the block is read or not. The parametrisation uses `fn` and `fs` and says why — a case that cannot
distinguish pass from fail is worse than no case, because it looks like coverage.

## T103 — Eleven refusals, two different claims ✅

**§12.2 item 2. PAR-1, B-5. No coverage change — a reason corrected and a category split.**

T100 flagged this and warned against assuming: the other ten CSG-only parts were not re-examined,
and *"that is a claim about their reasons, which is exactly the kind this task just falsified."*

All eleven cited the same mechanism — built as a VNF, and a non-convex mesh has no distance-field
form. Asking T100's question of each: **does the SDF backend have a primitive that builds this
shape, which nothing is asking?**

### The witness was in the same file

`spiral_sweep` exists on both backends. `ThreadHelix` routes a helical thread through it:

| | csg | sdf |
|---|---|---|
| `ThreadHelix` | builds, 10×10×10 | **builds, 10×10×10** |
| `ThreadedRod` | builds | refuses: *"a non-convex mesh has no distance-field form"* |

A helical thread demonstrably **has** a distance-field form. `ThreadedRod`, `ThreadedNut`, `Nut`
and `Screw` build a hand-rolled VNF grid instead — a fact about the part, not about the shape.

### The guard was right to object, and its own docstring said why

Correcting the four reasons broke `test_each_refusal_names_non_convexity`, because §12.2 accepted
non-convexity as the *only* reason. Its docstring already warned that a different reason *"would be
a gap that **could** be closed, hiding inside one that cannot"* — which is precisely what these
were. **The right alarm, the wrong conclusion.** So the two claims are now separate lists:

* **six shape gaps** — unclosable, B-5;
* **five route gaps** — closable, `ROUTE_ONLY_PARTS`, with `WireBundle` joining the four by T100's
  measurement.

And `test_a_route_gap_is_one_the_backend_could_build` asserts the witness, so the distinction is
measured rather than declared. Without it the split is two lists and a comment — the arrangement
that let the false reason stand.

### Not attempted, and why

Replacing a precise thread grid with a sweep is a geometry change, and libfive is stubbed here, so
an SDF solid meshes to nothing. The two `spiral_sweep` implementations agree on size *and* centre
with an asymmetric profile — better evidence than `path_sweep` gave — but **a box is still a size
signature**, and that has hidden a shape difference four times this session. Named, not guessed.

**Two of the three reasons given here were wrong, which T119 measured.** `inside()` does not return
`False` everywhere — it reads the field and answers correctly — and the analytic box is not all that
can be read, because the field evaluates to exact signed distances. Only the meshing clause holds.
`tests/field_probe.py` now compares a CSG mesh against an SDF field at the mesh's vertices, which is
the comparison a thread grid needs, so what remains is the geometry work itself.

### Three other duplicate pairs checked and clean

`round_edges`/`cove_edges` (volumes 7577 vs 6617 — cove removes more, as T89's fix requires),
`xcyl`/`ycyl`/`zcyl` (each aligned to its own axis), `_m_xrot`/`_m_zrot` (each rotating about its
own). The duplication audit found one real defect, T102's, and three negative results.

## T104 — The enum sweep had skipped one ✅

**§12.2 item 66. S-21, G-8.**

T98 swept every behaviour-selecting enum for members sharing behaviour, and reported `OSType` as
having **no public dispatch site**. It looked for the enum in a *signature*; `OSType` reaches
`offset_sweep` inside an `OSProfile` descriptor, built by the six `os_*` factories. **A scope hole
in my own sweep**, found by asking its question of the one enum it had skipped.

### What it was hiding

Making `os_teardrop` compute `os_circle`'s arc leaves the whole suite green: **481 passed**,
identical volume. Every existing assertion is either about the descriptor's fields
(`d["type"] == "circle"`, `d["r"] == 3.0`) or that the swept volume shrank — and both survive one
treatment becoming another.

Disabling the branch outright **is** caught: it falls through to no treatment, the volume stops
shrinking, and `test_offset_sweep_teardrop` fails. Becoming a *different* treatment is the case
nothing covered — T97's `MIN_EDGE`/`MIN_AREA` exactly.

### Why this one matters more than a tessellation choice

`os_teardrop` exists because an FDM printer cannot bridge past a given lean. Measured on the
underside:

| treatment | steepest lean from vertical |
|---|---|
| `os_circle` | **87.20°** — unprintable |
| `os_teardrop` | **45.01°** — capped at `max_angle` |
| `os_chamfer` | 45.00° |

A teardrop quietly turned into a circle leaves an 87° underside where 45 was asked for: a part that
does not print, reported by nothing. T62's inverted `effective_clip` and T90's `Mask2D.tear`, a
third time.

### Measuring the wrong end proved nothing

My first probe read the *top* treatment and put teardrop and chamfer at an identical **86.19°** —
because a top treatment leans the same way whatever it is, and the flat cap dominates. The angle is
about the underside. **S-21's only enforcer was `test_exports.py`**, which checks the six objects
exist; an existence check for a requirement about behaviour.

### The parametrisation is earned by a control

45 is both `os_teardrop`'s default *and* `os_chamfer`'s natural bevel, so a single reading at 45
cannot tell a working cap from a coincidence. Pinning `max_angle` at 45 — dropping the argument —
passes the 45 case and fails 20, 30 and 60.

## T105 — The eight enums the sweep dismissed ✅

**§12.2 item 67. G-8. A dead branch, two undocumented synonyms, one gap recorded.**

T98's sweep reported **ten** enums as having no public dispatch site, looking for each in a
signature. T98 investigated one (`PartitionCutType`, reached as a `str`) and T104 another
(`OSType`, reached inside a descriptor). **Eight were left dismissed by a probe now known to
under-report.** Asking the question of those eight:

| enum | result |
|---|---|
| `PlatonicSolid` | 5 members, all distinct ✅ |
| `ScrewHeadType` | **`SOCKET == SOCKET_RIBBED`, `PAN == ROUND`** |
| `ScrewDriveType` | **`NONE == SLOT`** |
| `SparseAxis`, `HoseType` | my fixture errors, not findings |

### `SLOT` cut nothing, and its builder was unreachable

`_build_drive_recess` has a `SLOT` branch — carrying a `width = size if size else ...` fallback —
and nothing could reach it. Every head branch in `_resolve_head` resolves `drive_size`/`drive_depth`
**only for `HEX`**, so a slot arrived with both `None`, hit the `not size or not depth` early
return, and produced **no recess at all**. A slotted screw was identical to an undriven one.

The fallback inside the dead branch is the tell: it guards against a missing size that the early
return had already made impossible. Resolved once after the head dispatch, so it works for all
eight heads — proportional to the shank, because a slot is; the hex sizes come from the socket and
button tables and a slot's do not.

### Two synonyms, deliberate and unsaid

`SOCKET_RIBBED` builds as `SOCKET` (the ribbing is a knurl no table describes) and `ROUND` builds
as `PAN`. The dispatch groups them with `head in (...)`, so this is intended — but nothing said so,
which is exactly what G-8 required for `CapType.SPHERE`. Documented on the enum now, and asserted,
so the claim and the code cannot drift apart.

### One gap measured and deliberately not closed

`drive=HEX` is silently ignored on `HEX`, `PAN`, `ROUND` and `FLAT` heads. On a hex head that is
**correct** — the drive is a wrench on the head. On the other three it is a gap, and whether a
countersunk head should carry a hex socket is a question about **screw standards**, not about
dispatch. Listed with its reason in `HEX_DRIVE_NOT_CUT`, which only shrinks, rather than guessed at.
Closing a gap by inventing a dimension is how T89's mask profiles came to be wrong.

## T106 — Two enums that changed nothing ✅

**§12.2 item 68. S-20, G-8. A scalar indexed as a list, and an argument never read.**

T104 generalised to a question: which requirements are *behavioural claims* enforced only by an
*existence* check? Twenty-four, most legitimately so — A-7 "a name in `__all__` must resolve" **is**
an existence rule. S-20 is not:

> Sweeps take their cross-section orientation method, sampling type, and skin vertex-matching
> method as enums (`SweepMethod`, `SamplingType`, `SkinMethod`), never as strings.

True of the signatures, and that was the whole of its enforcement. **Two of the three enums were
inert.**

| | |
|---|---|
| `if method[i - 1] == SkinMethod.DIRECT:` | indexes the **scalar**. `SkinMethod` is a `StrEnum`, so `SkinMethod.DIRECT[0]` is `'d'` — always false, the `DIRECT` branch dead, **every skin reindexed** |
| `sampling` | normalised to `LENGTH` on one line, never read again |

`method_list` was built two lines above the dispatch *for exactly this* and used only in the
validation loop. `subdivide_path` has carried the LENGTH/SEGMENT distinction under the same two
names the whole time.

All four method×sampling combinations built one solid. They build four now, and the controls
separate the causes exactly: the index typo makes `DIRECT` and `REINDEX` agree to the last digit,
dropping the sampling argument makes `LENGTH` and `SEGMENT` agree.

### The fixture is most of why it survived — three ways

My first two attempts proved nothing, for three separate reasons:

1. **Regular polygons** inscribed in circles are uniformly spaced by arc length *and* by segment,
   so `LENGTH` and `SEGMENT` coincide.
2. They are already optimally aligned, so **reindexing is the identity**.
3. `refine` defaults to **1.0**, making the resample target equal the point count the profile
   already has — so no points are added and **no sampling method can matter, whatever profiles are
   passed.**

The third is the dangerous one: it disables the parameter for every fixture, not just a badly
chosen one. The guard asserts `REFINE > 1.0` in its own right.

### The default path's geometry changed and nothing noticed

`DIRECT` is the default, and it stopped reindexing. **124 existing skin and VNF tests still pass.**
That is not reassurance — it is the measurement of the gap.

## T107 — Wrapped twice, and a crash at every size ✅

**§12.2 item 69. C-14a, E-1. Three defects in one function family.**

Two sweeps first, both **negative**, reported as such: T106's "scalar normalised then indexed
un-normalised" has no remaining instances (the one hit was `scale[0]` inside an `isinstance` guard,
with `scale_list` matched by name coincidence), and string operations on enum-typed parameters found
four sites, all correct — `modes[axis]` indexes a `Sequence[EdgeMode]`, and `_ptn_sect`'s annotation
explicitly includes `str`.

Then `ruler`, from the length ratchet.

### `labels=True` crashed at every size

`TypeError: invalid argument left to operator`, unconditionally. `ruler` is a **native** builder —
`pieces` is declared `list[PyOpenSCAD]` and the ticks come from `_ocube` — but the label pieces come
back from the façade's `linear_extrude` as `CsgSolid` wrappers and were appended as such. The list
alternated native and wrapped, so `base | p` fell through to pythonscad's own operator with an
argument it does not understand.

Text was never the problem. It builds, bounds and extrudes; all **110** label strings were created
successfully before the union failed. Four wrong hypotheses died first — colour, `convexity`,
`valign="baseline"`, and piece count — each eliminated by measurement before the real cause showed
up in a trace of the frame's locals.

### `ruler` was wrapped twice, so it could not be meshed

`return Bosl2Solid(_finish3(...))` — and `_finish3` is declared `-> Bosl2Solid` and already wraps.
So `ruler(...).shape` was a `CsgSolid`, `.vnf()` reached `.mesh` on a wrapper, and the ruler could
not be meshed or exported **at all**. Every other `_finish3` caller in the file returns it directly.

`partition_cut_mask` did the same — and there the extra wrap was **how the function satisfied its
own `-> Bosl2Solid` annotation**, so removing it surfaced a genuine typing question that the
`@backend_only("csg")` decorator answers.

### Why `mypy --strict` cannot see it

`PyOpenSCAD` is an untyped third-party class, so the wrapper's `shape` parameter accepts anything.
A wrapper passed where a native handle belongs type-checks cleanly. T71/T72's false-`Any` class,
arriving through a dependency rather than our own annotation.

### The static form reaches everything the runtime one cannot

T107's runtime sweep inspects only what it can build, and **83 of the top-level callables cannot be
built from generic arguments**. `ruler` was missed twice over — unbuildable *and* not exported at
the top level. So the same invariant is also checked by reading the source: no wrapper constructor
may be handed a value that already returns a wrapper.

It finds **zero** remaining instances, and replanting both T107 defects it names them by file and
line. Four legitimate cases are exempt with the fact that justifies each: `self.shape.<extrude>` is
the *native* handle's own method (C-14a), and `_opolygon` is `native("polygon")` — verified by
building all three `Mask3D` cutters and both `shapes2d` extrudes, which come back with a
`PyOpenSCAD` inside and mesh. A second test fails if an exemption stops matching anything, since an
exemption that matches nothing silently stops exempting.

### T91 stopped one layer short

T91 enforced C-14a on all 51 **parts**. `ruler` is a top-level constructor, so it was outside that
guard — and it broke the invariant from the other side: not a native handle escaping as `.shape`,
but a wrapper sitting where the handle should be. Same requirement, opposite direction, and the
guard only looked one way.

The labels are now measurable: 200.00 mm³ plain against **200.81** labelled. A bounds comparison
cannot see them — they sit inside the envelope — which is why the assertion is on volume.

## T108 — A joint that adds material ✅

**§12.2 item 70. S-2b. Two anomalies measured, neither guessed at.**

`rounded_prism` is the largest function in the package at 204 lines. Probing each option found all
three joints live and both BOSL2 aliases working (`joint_bot`, `k_sides`) — and two numbers that
cannot be right.

### A bigger joint adds material

Equal top and bottom joints on a 20×20 square prism, 20 high:

| joint | 0.01 | 3 | 6 | 7 | 9 |
|---|---|---|---|---|---|
| volume | 7984 | 4615 | **3740** | 3818 | 4234 |

It bottoms out at 6 and climbs. **A rounding cannot add material**, so past some size the surfaces
are self-intersecting — BOSL2 validates that the joints fit rather than building it. The limit is
not derivable from outside: 7 and 9 both fit inside the height *and* the half-width, so inventing a
threshold would be guessing.

### The two ends do not round alike

| | material removed |
|---|---|
| `joint_top=2` only | **138 mm³** |
| `joint_bottom=2` only | **2720 mm³** |

Twenty times as much, and mirrored in z the point sets do not match. The docstrings say "Joint
distance at the top" and "at the bottom" — nothing documents a difference.

### Why neither is fixed

With the joints **equal** the solid *is* properly z-mirror symmetric, which is asserted and passes.
So the code mirrors correctly under simultaneous mirroring and the two parameters nonetheless differ
in scale — a narrower fault than "top and bottom are swapped", and deciding which of the two is
correct is a question about BOSL2's `rounded_prism` semantics. **That is the guess T89's mask
profiles and T100's reverted sweep were both made of.** Six `strict=True` xfails carry the numbers,
so a fix cannot land quietly and a partial one cannot pass.

What is asserted positively and holds: every joint and alias is live, the solid is symmetric when
the joints match, and within 1–6 the rounding is monotone and shrinking.

### Two instruments discarded on the way

A "max x at each z" silhouette read 10.0 at both ends of a top-rounded prism, which looked like the
rounding not happening — it is an artefact of a *square*, whose corners sit at x=10 across a range
of y. And the first asymmetry reading compared one-sided volumes without mirroring, which cannot
distinguish a scale difference from a swap. Both replaced before anything was concluded.

## T109 — A halfspace that never closed ✅

**§12.2 item 71. S-2b, G-8. Three chained defects, each masking the next.**

`VNF.halfspace` documents `closed=True` as "triangulate and close the cut face", and it is the
default. **It closed nothing.**

| # | defect |
|---|---|
| 1 | `cut_edges.append((fv, fv + 1))` fired at *both* intersection sites, so each clipped face emitted two edges — the second joining its own vertex to the **next** face's, and on the last face to an index past the end. A cube gave the open chain `(4,5), (5,6), …, (11,12)` where the rim is four edges. |
| 2 | Fixed, the edges were right and still **disjoint**: `(4,5), (6,7), (8,9), (10,11)` — four segments sharing no endpoint, because each face made its *own* intersection points. A cut point lies on one original edge shared by two faces, so it must be one vertex. |
| 3 | With the rim closing, the cap was wound the same way for both halves, so `keep=False`'s faced inwards. |

Each masked the next: fixing any one alone changed nothing measurable.

### Why nobody noticed

`volume()` sums signed tetrahedra from the origin, and **an open face lying in a plane through the
origin contributes nothing.** So a cut through the centre gave the right answer from a non-manifold
mesh — and every existing test cut through the origin. Off-centre, a 20-cube cut at z=5 measured
2666.67 instead of 2000, and a cut at the top face measured **1333.33 where it must be 0**.

Now exact at every offset, and `keep + drop == whole` on all twelve shape×plane combinations
including a non-axis-aligned plane.

### I guessed twice and stopped guessing

Exit→entry and entry→exit for the rim direction: 17 failures and 11. Both wrong, because each
interacts with the cap winding. So I removed both guesses — pair the cut points without caring
about direction, and set the cap's facing from the **plane normal**, which is a computation. Then I
had the normal inverted too (`+n` where the kept half's boundary faces `−n`), and the arithmetic
named it: the error was exactly `2 × area × d / 3`, which is what one flipped face costs in a
divergence volume.

### A function I wrote and then deleted

I added an undirected rim chainer, because the directed one provably fails on
`(4,5), (6,7), (7,4), (6,5)`. With the vertex sharing in place that input no longer arises, and the
negative control could not make the directed version fail. **Code I cannot make a control fail
against does not stay.** Reverted; the note in the source says why it is not there.

### One case named and left

A 24-facet cylinder cut by `[1, 1, 1, 2]` still leaves 12 open edges — and the rim is clean (21
segments, every vertex degree 2, one loop). The cause is elsewhere: clipped *side faces* are
fan-triangulated with an `area > _EPS` filter that discards near-degenerate slivers, and a diagonal
cut across a faceted wall makes them. Dropping a sliver leaves a crack. A tolerance chosen by hand
is how T89's masks went wrong, so it is a `strict=True` xfail. Its volume and partition still
measure correctly, **which is what makes such cracks easy to miss.**

## T110 — The on-plane vertex ✅

**§12.2 item 71 (continues T109). S-2b. A diagnosis, and two fixes withdrawn.**

T109 left one case xfailed and attributed it to the fan triangulation discarding slivers. That was
close and not right. **The cause is a mesh vertex lying exactly on the cut plane.**

A 24-facet cylinder cut by `[1, 1, 1, 2]` has a rim vertex at `(-8, 0, 10)`, and
`-8 + 0 + 10 = 2` satisfies the plane *exactly*. Such a vertex is excluded from the kept set — its
distance is `0`, not `> 0` — while the cut simultaneously lands on it from every edge that meets
there. Each of those edges makes its own copy, so the faces either side refer to **different
indices for the same position**, and 12 edges go unpaired. The measurement that found it: vertices
12 and 31 both at `(-8, 0, 10)`.

### Both fixes withdrawn, for different reasons

| attempt | result |
|---|---|
| share one vertex for the on-plane corner | keep side **12 → 25** unpaired, and the partition stopped balancing |
| deduplicate the clipped polygon's repeated corners | drop side 12 → 8, **but no control could make its absence fail** |

The first is worse because the shared point then disagrees with the drop side, which excludes that
vertex too. Reconciling them needs a decision about **which half an exactly-on-plane vertex belongs
to** — a convention, not a derivation.

The second genuinely helped and still went: the `area > _EPS` filter discards the degenerate
triangles before they reach the face list either way, so its absence is unobservable through the
public API. **T109 deleted its own undirected rim chainer on exactly that rule**, and the rule does
not bend because this time the code was mine and the improvement was real.

### What landed

Seven lines of comment in `vnf.py` and a rewritten note on the xfail. The diagnosis is the product:
T109 knew *which* case failed, T110 knows *why*, and the next person does not have to rediscover
that the rim is clean and the cap is correct.

### Three dropped-triangle hypotheses, in order

Thin slivers from a faceted wall (T109's guess) → **all 7 dropped triangles had a repeated vertex**,
so not thin, degenerate → duplicate points in the clipped polygon → **duplicate points with
different indices for the same position**, which is where the on-plane vertex came in. Each step
was a measurement, and only the last one explains the number.

## T111 — Four attempts, none kept ✅

**§12.2 item 71 (continues T109, T110). S-2b. A correction and four dead ends recorded.**

### T110's account was wrong on a fact

It said an on-plane vertex is "excluded from the kept set (its distance is 0, not > 0)". The masks
are `dists >= -_EPS` and `dists <= _EPS` — **closed** halfspaces. The vertex is included on *both*
sides. So the duplication was never about which half it belongs to: **the cut lands on a vertex that
is already kept and already has an index**, and a fresh one is appended at the same position anyway.

That correction looked like it would settle it. It did not.

### Four attempts, each measured on all twelve combinations

| attempt | result |
|---|---|
| a shared fresh vertex for the on-plane corner (T110) | keep 12 → **25** unpaired, partition broken |
| deduplicate the clipped polygon (T110) | drop 12 → 8, but **no control could make its absence fail** |
| reuse `vertex_map`'s index when the cut lands on a kept vertex | drop **8 → 0**, keep 12 → **19**, partition broken |
| the two together | unchanged at 19 — so that theory is wrong too |

The third is the derivation the closed masks actually imply, and it still fails. Every attempt that
fixes one side disturbs the other.

### Why this stopped here

Four hypotheses, four measurements, two regressions. By the fourth I was pattern-matching rather
than deriving — **the failure mode this campaign has spent twenty tasks documenting** — so the tree
is back at T110's committed state and the attempts are written into the xfail note.

The note now ends by naming the open question: *explain the 19.* No hypothesis has predicted that
number, and one that does will probably also say which fix is right. That is a better handoff than
a fifth guess.

### What this round produced

A factual correction to the record, and four dead ends someone would otherwise re-walk. The xfail
and its measurements are unchanged; nothing in `pybosl2/` moved.

## T112 — The undercut threshold is derived ✅

**§12.2 item 72. S-2b. No defect — a sophisticated correct behaviour, pinned.**

`_gear_tooth_profile` is 117 lines and the last big unexamined function. Probing it found the
geometry **right**, and right in a way worth recording.

An involute gear undercuts below a certain tooth count, and the remedy is to shift the profile
outward. The threshold is not a constant — it is `2 / sin²(pressure_angle)`:

| pressure angle | `2/sin²α` | first unshifted tooth count |
|---|---|---|
| 14.5° | 31.9 | **32** |
| 20° | 17.1 | **18** |
| 25° | 11.2 | **12** |

And one level deeper, a helical gear undercuts by its *virtual* pressure angle
`atan(tan α / cos β)`:

| helix | virtual α | limit | measured |
|---|---|---|---|
| 0° | 20.00° | 17.1 | **18** |
| 20° | 21.17° | 15.3 | **16** |
| 40° | 25.41° | 10.9 | **11** |

Exact in all six cases. The outer-to-pitch ratio departs from the unshifted `1 + 2/teeth` by 0.1125
at 8 teeth, 0.0080 at 16, 0.0007 at 17, and **exactly zero from 18 up**.

### What was missing

`test_low_tooth_gear_has_undercut_shift` asserted `auto_profile_shift(8) > 0.4` — one tooth count,
a loose bound, the default pressure angle. It would also pass with the threshold **hardcoded at
17**, with **every** gear shifted, or with the helical correction dropped. All three now fail:
4, 5 and 2 assertions respectively.

The assertions are on the *relationship*, not the numbers, so they survive a change of facet count
or addendum convention.

### A measurement deliberately not taken

The helical property is asserted on `auto_profile_shift` rather than on built geometry, because a
helix also twists the solid — an outer-diameter reading would measure two things at once. That is
T97's single-fixture mistake and T108's silhouette mistake, avoided by not making it.

### The session's score on this instrument

"Does every option change the output" has now been run on eleven functions. It found defects in
seven and nothing in four — `cylindrical_heightfield`, `heightfield`, the `os_*` treatments'
distinctness, and here. **A negative result from a sharp instrument is worth reporting**, and two
of the four turned into guards for behaviour that was correct and unprotected.

## T113 — Every quad wound inside out ✅

**§12.2 item 73. S-2b, G-8. Corrects T97, which measured the right thing and missed this.**

Probing `_offset_sweep`'s remaining options — 194 lines, the second-largest function — found
`style=QUAD` giving volume **2519** where the other nine styles all give **7852.6104**.

A style chooses how to split a surface. It cannot change what the surface encloses.

### Isolated, then explained by arithmetic

`VNF.vertex_array(caps=BUTT, style=QUAD)` on an 8-gon prism: **−339.41** against an exact
**1018.2338**. Negative — the whole solid inside out. And `volume()` is fine on quads: a cube as six
quads measures exactly 8.0, same as twelve triangles.

| | |
|---|---|
| `QUAD` emits | `[i1, i2, i3, i4]` |
| the triangle styles walk the same cell | `[i1, i3, i2]` + `[i1, i4, i3]` = **i1 → i4 → i3 → i2** |

The reverse. So every quad was wound against every other style. In `offset_sweep` the caps are
wound for the triangle convention, so they then disagreed with the walls — and the cap at z=20
contributes `400 × 20 / 3 = 2666`, a swing of 5333 when reversed: **7852 − 5333 = 2519**, the
observed figure exactly.

The fix is `[i1, i4, i3, i2]`, read off the triangles rather than guessed.

### T97 compared face sets, and a reversed winding leaves those alone

T97 asserted all ten styles produce *distinct triangulations* and that `MIN_AREA` beats `MIN_EDGE`
on area. Both still hold. Neither can see a winding flip, because the face **set** differs from the
others either way.

Worse, `test_vertex_array_quad_style` asserted `v.faces[0] == [0, 3, 4, 1]` — **pinning the
defect**. A test can hold a bug in place as firmly as it holds a contract, and the only way to tell
is to ask what property the number expresses.

So the new assertion is on the closed form: every style must measure the prism's exact volume. That
says *which* style is wrong, not merely that two disagree.

### Where this came from

`offset_sweep`'s `style=` option. T104 probed its `OSType` treatments and stopped there; the other
options went unexamined for nine tasks. **The same function, a different parameter.**

## T114 — A default that contradicts its own docstring ✅

**§12.2 item 74. B2-1, DOC-2.**

Following T113's "same function, different parameter" into the `style=` family found no second
QUAD-class defect — **nothing defaults to QUAD**, so that blast radius was limited to explicit
callers. But the sweep of `style` defaults turned up a `style='fg'` string and a `VnfStyle` spelled
unlike `VNFStyle`, and following the string led here.

`text3d` declared `language: str = "em"`. Its docstring says `(default "en")`, and both 2-D
spellings — `shapes2d.ops.text` and `flat.text` — use `"en"`. A one-character slip.

**Harmless today**, which is what let it sit: the geometry is byte-identical, because the text engine
ignores a language code it does not know. If the engine ever honours the field, 3-D text would shape
differently from 2-D for no documented reason, and the docstring would still say `"en"`.

### The scan took three attempts to be worth trusting

| attempt | flagged | why it was wrong |
|---|---|---|
| `default` matched loosely | **739 / 979** | it read the "s" out of *"use_defaults"* |
| the explicit `(default X)` form | **188 / 439** | almost all the **correct** pattern: signature `None`, docstring saying what `None` resolves to — "`height=None` (default 1)" — which is exactly what P-3 asks for |
| literal default vs literal claim | **3 / 249** | two are prose: `cube(chamfer=0)` documented "(default none)", and 0 *is* no chamfer |

One real defect out of 979 candidate readings. **The first two instruments would each have supported a confident wrong conclusion** — 739 "defects" or 188 — and the only thing separating them from the third is asking what the number means before acting on it.

### What the guard enforces, and what it leaves alone

Narrow on purpose: where a signature commits to a **literal** and the docstring names a **literal**,
they must agree. `None` defaults are P-3's business, and flagging them would have made this test a
188-entry allowlist instead of a rule.

### Left for later, measured

`VnfStyle = VNFStyle` is an alias at `vnf.py:718`, used by `nurbs.py` alone — two spellings of one
enum, which is C-21's "one concept, one name". And five `strokes='polygon'` parameters accept any
string, with anything but `"polygon"` silently meaning `"ignore"`. Both real, neither this task.

## T115 — The two things T114 named ✅

**§12.2 item 75. E-4, C-21, B2-2.**

T114 measured both and left them. Leaving them indefinitely would have been the thing this campaign
keeps catching in other people's notes.

### A typo that silently dropped geometry

`strokes` was compared only against `"polygon"`; every other value fell through to the `"ignore"`
branch. So a misspelling did not fail — it changed the answer:

| `strokes=` | regions returned |
|---|---|
| `"polygon"` | **2** |
| `"ignore"` | 1 |
| `"polygn"` | **1**, silently |

Five public entries took it and none validated. All four reachable ones refuse by name now,
including `Region.from_svg`, which forwards. It stays a `str` rather than becoming an enum: the
public signatures are the compatibility surface, and widening them is an API change, not a fix.

### One concept with two names, and a union of a type with itself

`vnf.py` aliased `VnfStyle = VNFStyle`, exported **only the alias** in its `__all__`, and annotated
one parameter `VNFStyle | VnfStyle`. That union reads as "either spelling" and means nothing — it is
only writable by someone who believed the two were different types, which is the evidence that this
was drift rather than a second vocabulary.

Twelve module-level class aliases exist and most are deliberate — `Bosl2Solid = CsgSolid`,
`Vector = Point`, `manfrotto_rc2_plate = ManfrottoRC2Plate`. Those pair a *different vocabulary*
with a class. This one differed only in the capitalisation of an acronym.

### mypy found the better half of it

Removing the alias made `nurbs.py`'s `from pybosl2.vnf import VNFStyle` fail: **`vnf.py` had never
exported the canonical spelling**, only the drifted one. So the import was reaching a name the
module did not advertise, and `nurbs.py` was the only module not taking `VNFStyle` from
`pybosl2.enums`, where the other five get it. Fixed by importing from the real home rather than by
adding a re-export.

### One assertion earns its place by a different route

`test_the_two_modes_give_different_answers` exists because the refusals above could otherwise be
satisfied by a guard on a parameter that changes nothing — **the case T106 found twice**. It pins
that `"polygon"` and `"ignore"` genuinely differ, so the validation is guarding something.

## T116 — The scan that missed its own sibling ✅

**§12.2 item 76. E-4, C-21.**

T115 fixed `strokes` and T114's scan had not found it, because that scan required a **`raise`
mentioning the parameter** — and a silent fall-through has none. Re-running without that condition:
27 options compared against exactly one literal.

Twenty-five are `is None` "derive the default" checks, which is P-3's own pattern. One was my own
helper. **One was new**: `rect(atype="box")`, compared only against `"perim"`.

| `atype=` | centre y of a rounded 20×10 rect anchored LEFT |
|---|---|
| `"box"` | 0.0 |
| `"perim"` | 2.0 |
| `"prim"` | **0.0, silently** |

### Its vocabulary is not the one the package already validates

There is an `AnchorType` enum — `hull`/`box`/`intersect` — and a `norm_atype` that validates against
it and raises for anything else. Routing `rect` through it would have looked like the obvious fix
and would have **rejected `"perim"`**: BOSL2 gives `rect()` a box/perimeter choice and the round
shapes a hull/intersect one, under the same parameter name. One name, two vocabularies, faithfully
ported.

So `rect` validates against its own pair. `NemaMountMask(atype=)` already did the same thing, and is
tested — the precedent was there.

### What the sweep's shape says

T114 asked "which options accept only their default" and required a raise. T115's defect had no
raise. T116 asked "which options are compared against exactly one literal" and found it. **Same
question, one condition less, and the condition was the thing hiding the answer** — which is the
fourth time this session a scan's own filter was the defect.

### Measured and left

`flat.rect` — the sanctioned façade — does not take `atype` at all, while `shapes2d.square.rect`
does. So the option is unreachable through the door the spec tells callers to use. Adding it is an
API change rather than a fix, and it is recorded here rather than done.

### Third time a number looked like a defect and was a facet count

| task | the number | what it was |
|---|---|---|
| T63 | `teardrop=60` measured 61.88° | the facet straddling the clip plane |
| T84 | five "over-long" functions | one statement, 55 physical lines |
| T88 | the ratio drifting 0.809 → 0.971 | the adaptive facet count |


Each time the fix was to say which of the two things was being measured; each time treating the
number as the defect would have made the geometry worse.

### One control is about the experiment, not the code

Lowering the fixed facet count from 64 to 8 fails the tests. That is the point: the guard is only
meaningful while the tessellation is fine enough to be out of the way, and a later editor lowering
it for speed would be quietly re-measuring the thing the rule is not about.

## T117 — The guard that only asked once ✅

**§12.2 item 77. B-9, G-1, B-7, PAR-4.**

T116 found a defect by removing one clause from a scan. T117 asked the same question of a function
with **two branches**.

SPEC B-9 is enforced: `test_the_facade_forwards_what_it_declares` fails when a façade accepts a
parameter and forwards it nowhere. Every `flat` 2-D shape passed it. But each dispatches to one of
two primitives, and "forwards it nowhere" is satisfied by one branch:

| on the SDF backend | before | after |
|---|---|---|
| `anchor` takes effect | `rect` and `square` | all eight |
| `spin` takes effect | nothing | all eight |
| `realign` reaches the primitive | — | `regular_ngon`, `star` |
| `step` reaches the primitive | — | `star` |
| `inner_radius` / `inner_diameter` / `side` | not accepted at all | `regular_ngon`, both backends |

Eight of the nine two-branch façade shapes; `text` refuses on the SDF backend outright, which is
the honest answer and not a dropped option.

`anchor` and `spin` are the two parameters callers reach for most, and **every one of the eight
discarded at least one of them** without a word. `trapezoid2d` had an `anchor` parameter of its own whose entire
implementation was `_ = anchor`; the other `_ = ` markers in `sdf/` each carry a reason ("a preview
hint for the CSG renderer", "the field is continuous, so there are no slices to choose") and this
one carried none, so the parameter is gone rather than exempted.

### The fixture I wrote by hand missed two of the eight

The scan listed nine two-branch façades. The fixture was written out from the six I had been
measuring, and `circle` and `square` were not among them — `circle` discarded both `anchor` and
`spin` on the SDF backend, `square` discarded `spin`, in the same file as the six being fixed and
in the same way. **The scan had already named them.** The fixture is derived from the scan now, and
`text` — the ninth — is excluded with a reason: it refuses on the SDF backend outright, which is
the honest answer rather than a dropped option.

### Splitting the function narrowed my own scan, twice

`regular_ngon`'s body reached 53 code lines once the three size options were forwarded, over S-2's
limit of 50, on a file whose budget is 0. Extracting the SDF branch into `_regular_ngon_sdf` fixed
the budget and **put the primitive call one frame beyond the scan's reach**: the control that drops
`realign` went from failing two tests to failing one. Teaching the scan to follow module-private
helpers was not enough either, because the branch now forwards `realign=realign` *to the helper*,
so the keyword was present whether or not the helper passed it on. The scan asks which keywords
reach **the primitive call** — found by resolving the imported binding and matching the callee —
rather than which appear anywhere in the branch. Both controls fail two tests again.

A guard that quietly narrows when the code around it is tidied is worth more attention than one
that breaks, because nothing announces it. This one narrowed under a refactor I did myself, in the
same commit, to satisfy a different rule.

### Two of the first eleven fixtures could not have failed

Six controls were run against the first version of the guard and **five failed it**. The sixth —
swapping the helper's anchor and spin — passed with 44 tests green. The order test used `rect`, and
`rect2d` takes its own `anchor`, so the façade hands the helper no anchor for a rect and reversing
the helper cannot move a rect's box. It pins `trapezoid` against both spellings of the order now,
and asserts the two spellings differ before trusting the comparison.

The second: a **hexagon** is the one polygon where `side` and `inner_radius` both equal `radius`.
Measured at n=6, all three read 5.0 and all three would have been filed as aliases of each other —
which is how `star`'s `outer_radius`/`outer_diameter` *were* correctly filed, since those really are
spellings of `radius`. At n=5 they read 4.253, 6.180 and 5.000. **The fixture that flatters the
code is the one a symmetric shape hands you.**

### What the fix is not

`PyShape2D.reanchor` claimed to do "the same arithmetic the CSG 2-D shape does". It does not: it
reads the bounding box, and CSG anchors to the geometry. They agree for a rect or an ellipse and
diverge wherever an outline misses a corner of its box — a pentagon of radius 5 at `anchor=LEFT`
differs by exactly 2.939 in y, the y of the vertex CSG chooses over the box edge midpoint
`reanchor` uses. The docstring is corrected, and `ANCHOR_AGREEMENT` records per shape how far the
backends agree (both axes / the named axis / neither) as a table that may improve and never
regress. A companion test asserts the **centred** shapes are byte-identical across backends, so the
table cannot quietly start recording a shape mismatch as an anchor gap.

So this closes the silent-discard defect and leaves a measured parity gap in its place, which is
the honest trade: anchoring to the box beats discarding the anchor, and the residual is now a number
instead of a surprise.

### Plan rules

* `tests/test_the_flat_facade_places_what_it_accepts.py` asks the per-branch question of every
  two-branch façade in `flat.py` **and** `solid.py`, with a floor of 9 on how many it examined —
  without that floor a broken branch split would make the scan examine nothing and pass.
* Shape fixtures must be asymmetric under a 30° turn and under their own size options. A circle or
  a hexagon hides the defect behind its symmetry.
* The anchor table only improves. An entry moved the wrong way is a regression, not a re-measurement.


## T118 — The half of the question nobody asked ✅

**§12.2 item 21 (in 2-D), item 78. S-2b, PAR-5.**

T117 left a strict xfail: a circle of radius 5 spun 30 degrees reported a box 37% too wide. That
is §12.2 item 21's defect — `rotate` rebuilding the box from the rotated corners of the old box —
which T49 fixed for the 3-D solids and nobody had fixed for the 2-D shape.

The reason nobody had is the finding. `tests/test_sdf_bounds_are_tight.py` asks of every 3-D solid
whether it reaches the box it declares and whether any of it escapes. **The string "2d" does not
appear in it.** The whole 2-D half of the question had never been asked, and the answer was already
wrong — not in one place but in every rotation of every shape that does not fill its own box:

| turned | claimed margin it never occupies |
|---|---|
| circle r=5 at 45° | 2.07 |
| regular hexagon at 60° — onto itself, vertex for vertex | 2.17 |
| 5-point star at 72° | 3.45 |
| regular pentagon at 72° | 1.73 |

All now 0.00. The fix is the 2-D form of T49's: each constructor records the point it turns about
and the smallest turn that leaves it identical, and `rotate` keeps the box when the angle is a whole
number of steps. A 2-D rotation is always about the origin, so the record needs no direction —
`circle2d` and an equal-radius `ellipse2d` record `0`, having no smallest step; `regular_ngon2d` and
`star2d` record `360/n`; `rect2d` records 180, or 90 when it is square. `translate` carries the
point; everything else drops it.

### The width ratio was the wrong instrument and said +100%

The first measurement compared the width and length of the box before and after a turn, and
reported a 20x10 rect spun 90° as **+100% too wide**. It is exact. The ratio was comparing the
y-extent of a shape to the y-extent of the same shape rotated a quarter turn, which swaps the axes —
the number was arithmetic about my own fixture, not about the box.

Measuring the distance from the field to each face of its own box instead says what is true: the
rotated corner box is **exact at multiples of 90° for everything, and exact for a rectangle at any
angle**, which is why this survived so long. It is only wrong where an outline misses the corners of
its box. A guard built on the ratio would have "fixed" rectangles and never found the circle.

### The control that got away

Six controls; five failed the guard. The sixth recorded an n-gon's step as `180/n` instead of
`360/n` — **half** the true step — and passed. Every genuine step is still a whole multiple of half
a step, so every "turned onto itself" assertion held, while a pentagon turned 36° kept a box that
loses 0.955 off its left side. A step that is too small fails in the direction that **clips**.

So the suite asks the half-step question too. That is twice now that the escape half of this
question needed adding after the fact: item 21 records that two of four controls passed for want of
it in 3-D, and here it was present from the start and still had a fixture gap, because I had written
the escape cases for the shapes I was fixing rather than for the ways the record can be wrong.

### Plan rules

* The reach half and the escape half, over every case including the deliberately loose ones — a
  conservative box must still be conservative in the *safe* direction.
* `CONSERVATIVE` carries a figure per entry and only shrinks, and a separate test fails when an
  entry has quietly become tight, so a stale licence gets noticed rather than kept.
* Symmetry assertions check one step *and* two: keeping the box for the first and recomputing it
  for the second would pass a single-step test.
* Fixtures must include a shape whose symmetry is genuinely absent (a cut circle) and one whose
  centre is not the origin (a moved circle), because both are ways the record turns unsafe.


## T119 — The sentence that deferred four pieces of work ✅

**§12.2 item 79. PAR-1, B2-1.**

T118 needed to sample a 2-D field and found it evaluates to exact signed distances. That raised a
question about a sentence this campaign has repeated in four places, and used each time as a reason
to stop:

> libfive is stubbed, so an SDF solid meshes to nothing and `inside()` returns `False` everywhere,
> so only the analytic box can be read.

It has three clauses. **One is true.**

| clause | measured |
|---|---|
| an SDF solid meshes to nothing | **true** — 0 vertices |
| `inside()` returns `False` everywhere | **false** — a sphere of radius 7 says `True` at (3.9, 3.9, 3.9), `False` at (4.1, 4.1, 4.1) and `False` at the box corner (7, 7, 7); a drilled cube says `False` down the hole and `True` 2.1 off-axis |
| only the analytic box can be read | **false** — `_sdf_fn(lv.x(), lv.y(), lv.z())` is a symbolic tree and calling it returns the exact distance |

So the instrument the deferrals said did not exist: a CSG solid exposes `.vnf().vertices`, an SDF
solid exposes an exactly-evaluable field, and the two can be compared where both are defined — at
the mesh's own vertices. `tests/field_probe.py`.

### The comparison is one-sided, and that is what makes it exact

A tessellation of a curved surface **inscribes** it, so a vertex *inside* the field is faceting. A
rounded cylinder reads 0.2087 in at the default and then 0.0990, 0.0255, 0.0064, 0.0016 as `fn`
doubles from 16 — four times smaller per doubling, the quadratic convergence of an inscribed
polygon. A vertex *outside* the field cannot be faceting.

Across all 23 solids both backends build, the furthest-outside figure is exactly **0.000000**. So
the assertion needs no tolerance at all, and `test_the_backends_build_the_same_solid.py` asks the
question that sat between the two existing parity guards: `test_option_parity.py` asks whether both
backends *accept* the same options and `test_sdf_bounds_are_tight.py` asks whether a solid fills its
box; neither asked whether the same call builds the same shape. It does — now measured rather than
assumed, on a campaign whose own notes record a box hiding a shape difference four times.

### What it immediately sharpened

T100's two sweep xfails compared **box centres**, and its docstring said why that was all it could
do. On the field:

* the **straight** route differs by *exactly* a −90° turn about X — rotating the native sweep puts
  its field at **0.0000** on all 48 of the façade's vertices. T100's frame hypothesis, inferred from
  two centres, is now a measurement.
* the **bent** route is **not a rigid motion**. No turn about X matches (0° leaves 22 of 72 vertices
  outside and 22 inside, ±90° reach 19.17, 180° reaches 13.92), and the worst departure is
  **+0.3162 at [−0.316, −0.949, 0]** — behind the route's start, so an end-cap difference.

That is a smaller and more useful claim than "the two sweeps are different functions": reconciling
the frame fixes the straight route and leaves the bend. A new test pins each half, so the xfail
cannot be closed by rotating the native sweep and leaving the bend silently wrong.

### Plan rules

* Compare on the field, not the box. The box is a size signature and this campaign has four
  recorded cases of one hiding a shape difference.
* Assert only the outward direction. Inward is faceting; a test that treats it as a defect fails on
  the facet count, which has fooled this campaign three times.
* Keep the two controls that make the rest non-vacuous: the field must read −7, 0 and +1 at three
  known points on a sphere, and each shape must yield a real vertex list. A stubbed probe returning
  zeros, or an empty vertex list, otherwise passes everything.


## T120 — The caveat was right and the limitation was not ✅

**§12.2 item 80. PAR-1, S-46a.**

T103 reclassified four parts — `Nut`, `Screw`, `ThreadedNut`, `ThreadedRod` — from shape gaps to
**route** gaps, and deferred closing them with this note:

> The two `spiral_sweep` implementations agree on size *and* centre with an asymmetric profile —
> better evidence than `path_sweep` gave — but **a box is still a size signature**, and that has
> hidden a shape difference four times this session. Named, not guessed.

The caveat was exactly right. The limitation was not, and T119 is why: the field evaluates to exact
signed distances, so the two sweeps can be compared at the mesh's own vertices.

**They are the same solid.** Nine configurations, 1960 vertices — three profiles, 1 to 10 turns,
fractional turns, left-handed, `center=False` — and the furthest any vertex sits outside the other's
field is **0.0000**. Not within faceting; exactly zero, on both sides. So the size-signature caveat
is retired for this comparison.

### What is actually in the way

`ThreadedRod` does not use `spiral_sweep`. `_rod_solid` builds a vertex-array grid per thread start
and merges them at the VNF level, because — as its own docstring says — Manifold cannot CSG-union
coaxial helical solids. Its refusal says converting it "is a geometry change, not a dispatch one",
and that is true. The field probe says *how much* of one:

| rod | departing vertices | worst | distance in from an end plane |
|---|---|---|---|
| M20×2.5, 30mm | 48 / 1544 | 0.583 | 0.000–0.181 |
| M16×2.0, 24mm | 44 / 1344 | 0.462 | 0.000–0.134 |
| M10×1.5, 18/19.5/22.5mm | 28 / 832–1024 | 0.375 | 0.000–0.065 |

**The body of the rod matches exactly.** Every departure is within a fifth of a millimetre of a cut
end, where the grid carries material the sweep does not — the flush-cut ends the module header
records as BOSL2's un-ported blunt-start and lead-in machinery. So whoever closes this gap is
porting an end treatment, not a thread.

### I nearly recorded that from two lucky fixtures

The first reconstruction measured M20×2.5 and M16×2.0 — both exactly 12 turns — got 48 and 44
departures at the ends, and the conclusion was ready to write. A third rod, M10×1.5 at 13.33 turns,
departed on **50.9% of its vertices, reaching 9.971mm in from the ends**.

The hypothesis that followed — whole turns agree, fractional turns do not — was also wrong: 12 and
14 turns agreed, 13 and 15 did not. It is **parity**. The sweep's phase and the grid's line up under
one of two half-turn offsets, and which one depends on whether the turn count is odd or even. With
the offset chosen correctly every rod collapses to the same end-only residual.

So the phase error was in my reconstruction, not in either implementation — and two fixtures that
happened to share a turn count hid it. A part converted to the sweep route without getting this
right builds a thread **rotated half a turn for odd turn counts**, which no bounding box would
show, and which is exactly the class of defect the retired caveat was warning about. It is pinned
by `test_the_comparison_is_sensitive_to_half_a_turn`.

### Plan rules

* `END_ZONE` is 0.25 against measurements of 0.065–0.181, and is load-bearing: a control that
  picks the worse phase fails five tests on it. It cannot be satisfied by a thread wrong in the body.
* The profile fixtures are asymmetric. A symmetric tooth agrees under reflection as well as under
  equality, so it cannot tell a mirrored sweep from a matching one — held by a control that sweeps a
  mirrored tooth and must see it.
* Rod lengths must mix turn parities. Two fixtures at 12 turns is what hid the phase error.


## T121 — Building is not the same as having a field ✅

**§12.2 item 81. PAR-1, S-46a, S-2b.**

T119 made cross-backend geometry measurable and T120 used it on one deferred comparison. T121
pointed it at the parts, which had never been compared across backends on anything but a box — and
the first thing it found was not a disagreement but three parts whose SDF field **cannot be
evaluated at all**.

`test_parts_backend_coverage` measures "40 of the 51 parts build on either backend" by asking
whether `.shape` raises. It never evaluates the field that comes back, and nothing else did either,
for the reason T119 retired: an SDF solid meshes to nothing here, so the field looked unreadable.
So three parts passed backend coverage with a field that raises the moment anything looks at it.
`.shape` returned an `SdfSolid`, `bounds()` answered, and a user with libfive would have met an
exception on render.

| part | on evaluating its field |
|---|---|
| `Rack` | *polygon has no non-degenerate edges* |
| `RingGear` | *polygon decomposition recursed implausibly deep* |
| `TorxMask` | *polygon decomposition recursed implausibly deep* |

### Two defects, and the second was not the first

**`_convex_hull_indices` was a convexity filter, not a hull.** It walked the boundary dropping every
vertex whose turn was not strictly left, repeatedly. That is not a convex hull: dropping a vertex
can leave a neighbour that *was* convex looking concave, and a single pass can over-prune. On one of
`TorxMask`'s pockets eight points collapsed to **two** — four of them share a y and went as
collinear, and the cascade took the rest. A two-vertex "hull" has one stretch of boundary between
its two vertices, so the pocket extracted was the whole chain again, and the recursion stood still
on identical points until the depth guard fired. Replaced with Andrew's monotone chain, whose hull
of three or more non-collinear points always has three or more vertices — which is what makes every
pocket a strict sub-chain and the recursion finite.

That fixed `RingGear` and `TorxMask`. **`Rack` then failed differently, and its recursion was
correct**: 84 points → 78 → 74 → 70, peeling one tooth per level, needing about 21 levels against a
flat limit of 16. The limit was not a backstop against pathology, which is what its message claimed
— *is the outline self-intersecting?* — it was the defect. The allowance now comes from the
outline's own vertex count, because that is what bounds it once every pocket is a strict sub-chain.

All three now evaluate **and** match their CSG mesh exactly (0.0000).

### Two clauses I added that no control could fail

Alongside the fixes I added a no-progress guard (`len(chain) >= n`) and a coincident-points guard.
Controls for both **passed**, so by the rule that took out T109's rim chainer and T110's dedup,
both are gone. With a real hull neither case can arise, and defensive code for an impossible case is
indistinguishable from code that is never right.

I also briefly concluded one of them *was* load-bearing, on the strength of a two-minute timeout.
That was the compound shell command I had chained, not a hang: the scan runs in **2.7 seconds** with
37 of 37 fields evaluating. A timeout is evidence about the harness before it is evidence about the
code.

### Every timing I took was wrong, by up to 20x

Sizing the sample needed a cost measurement, and four runs in a row came back 94s, 305s, 267s and
95s. The ordering made no sense — adding a cap appeared to make the file three times *slower* — and
the inconsistency was the signal, because a full suite was running in another process during most of
them. Measured on an idle machine the file is **13s with the cap and 75s without**, so the cap earns
its place by 5.8x and the figures I had been reasoning from were noise.

A wall-clock number taken against a busy machine is not a measurement. Three of them in a row
looked consistent enough to act on, and I had already written a justification citing per-part
seconds that were pure contention.

### An existing guard caught the message change

`test_sdf_path_helper_rejections` pins the depth guard's refusal text, and the full suite failed on
it: the old message said only *recursed implausibly deep -- is the outline self-intersecting?* and
the new one names the depth reached, the outline it was reached on, and what that size allows. The
pin is updated rather than loosened, because the wording is the point -- the old text blamed the
outline for a limit that a rack's 84 points legitimately exceeded.

### Six parts whose backends build different geometry

Recorded in `DISAGREE`, with figures that may only fall:

| part | furthest a CSG vertex sits outside the SDF field |
|---|---|
| `ThreadHelix` | 2.50 |
| `RobertsonMask` | 2.01 |
| `KnuckleHinge` | 0.19 |
| `KnuckleHingePair` | 0.13 |
| `RingHook` | 0.12 |
| `SnapSocket` | 0.05 |

Faceting can only inscribe, so every one of these is a real difference rather than tessellation.
`ThreadHelix` is the instructive one and the one to look at next: all six of its departing vertices
sit on the **Z axis**, where its field reads +2.5 of empty space, and 34 of its 68 mesh vertices are
on that axis with every one referenced by a face. Each of the six needs its own investigation, so
they are named here rather than chased in this task.

> **T122 corrected this table.** One of the six was a real defect (`ThreadHelix`, fixed), one
> survived (`RobertsonMask`), and the remaining four were this paragraph's premise being applied
> past where it holds: *faceting can only inscribe* is true of a primitive's own mesh and false
> after a boolean. See [T122](#t122--the-thread-on-the-wrong-side-of-its-own-diameter).

### Plan rules

* Evaluate the field, do not merely build it. Backend coverage asks whether `.shape` raises; that
  is a weaker question than it reads as, and three parts lived in the gap.
* The sample is sized by measurement: full for a mesh up to `FULL_SAMPLE`, strided above it. Every
  part expensive enough to be strided agrees exactly, and all six watched disagreements have 4 to 22
  departing vertices out of 27 to 242 — under the threshold, so nothing being watched is strided.
  A part that starts disagreeing *and* has thousands of vertices is the known blind spot, and the
  fix then is to raise the cap for that part rather than widen it everywhere.
* `DISAGREE` entries carry a figure and shrink only, and a companion test fails when an entry has
  quietly reached zero, so a stale licence is noticed rather than kept.


## T122 — The thread on the wrong side of its own diameter ✅

**§12.2 item 81. PAR-1, S-46a, B2-1.**

T121 nominated `ThreadHelix` — the largest of its six recorded cross-backend disagreements, 2.50,
with all six departing vertices on the Z axis. The disagreement was real and was a symptom. The
cause is that the ridge was built on the **inside** of the diameter it was given.

`_build` referenced its swept section to the profile's *outermost* point:

```python
pmax = max(ys)
section = [[(py - pmax) * pitch, px * pitch] for px, py in prof]  # X <= 0: inward
```

BOSL2's `thread_helix` is explicit about the other direction — "the inner diameter (the base of the
threads for external threading) is `d` (so the total diameter is `d + 2*thread_depth`)" — and after
its `mirror([-1,1])` the profile's radial X runs from 0 at the base to `+thread_depth` at the crest.
The reason this port had it backwards is in the same file: `_trapezoidal_profile` is normalised
crest-at-zero, root at `-depth/pitch`, because `_thread_grid` cuts a **rod**, where the crest *is*
the rod surface. One helper, two conventions, and the part needing the other one was referencing
the wrong end of it. The fix is to reference the base instead:

```python
base = min(p[1] for p in prof)
section = [[(py - base) * pitch, px * pitch] for px, py in prof]
```

### What an inward ridge cost, measured

| claim | before | after |
|---|---|---|
| `ThreadHelix(d=20, pitch=4, depth=2)` radii | 8.0 … 10.0 | **10.0 … 12.0** |
| the docstring example's threaded cylinder, `d=20` | 20.0 wide | **25.0 wide** |
| PCO-1810 neck thread outer diameter (spec: 27.43) | **24.41** | 27.53 |
| PCO-1881 neck thread outer diameter (spec: 27.40) | **24.10** | 27.50 |
| PCO-1810 neck ridge vertices, before and after its two thread breaks | 276 → **276** | 276 → 394 |
| `ThreadHelix` furthest CSG vertex outside its SDF field | 2.50 | **0.0000** |
| the same with `thread_depth` 6 against a radius of 5 | 5.00 | **0.0000** |

Three of those are the part failing at its stated purpose — "a single helical thread ridge, for
adding threads onto your own cylinder". Its own rendering example,
`cyl(diameter=20, height=30) | ThreadHelix(d=20, pitch=5, turns=6).shape`, rendered a plain
cylinder, because the ridge was inside the cylinder it was being added to and `|` returns a solid
either way. Both bottle necks were built smooth: the thread sat inside the neck wall, where the
union swallowed it. And the neck's two thread breaks — prismoid cuts placed at `threadbase_d/2` and
reaching outward — removed nothing at all, because the ridge they were aimed at was inside them.

**Nothing in the suite could see any of it.** Every test in `tests/test_bottlecaps.py` was an
envelope test, and a neck's envelope is set by its 33mm support ring — 5.6mm wider than the thread
crest it is supposed to have. `test_thread_helix_builds` asserted the helix was `approx(20.0)` wide
with the comment *"the core diameter"*, which is the one number a ridge standing **on** a 20mm core
cannot have: the test pinned the defect while its own prose described the fix.

### The axis was the only place it could show up

Inward is the one direction in which a thread profile can reach the helix axis. The part fixture's
derived arguments are `ThreadHelix(10.0, 10.0)`, and `thread_depth` defaults to `pitch/2` = 5 = the
radius, so the root landed exactly on the axis — where a sweep parameterised by `atan2(y, x)` has
no angle, and the field answers differently depending on which side of a 1e-16 the vertex sits.
Hence +2.5 at six vertices and exact agreement everywhere else. Outward, the profile cannot reach
the axis however deep it is: `thread_depth=6` against a radius of 5 departed by 5.0 before and
agrees exactly now.

### A second defect, 3.2mm, in the cap that screws onto it

The two bottle variants spell the cap thread's diameter differently upstream — PCO-1810 computes
`thread_helix(d=thread_od - thread_depth*2)` from a local `thread_od = cap_id`, PCO-1881 passes the
literal `d=25.5` — and the transcription gave both a single field, `cap_thread_od`, then applied
PCO-1810's conversion to both. PCO-1881's internal thread was therefore built 3.2mm too small:
crest at 22.3mm, root 1.54mm clear of the 28.58mm bore, a ring floating inside the cap attached to
nothing. The field is `cap_thread_base_d` now and carries what upstream passes (25.38 and 25.5).
Both caps' roots now reach their bores and both crests come inside their necks' thread crests,
which are the two diameters an internal thread has to hit.

### Then the instrument's own premise failed

*Faceting can only inscribe, so a CSG vertex outside the field cannot be a tessellation artifact.*
That is the sentence T119 built the whole cross-backend comparison on, and it is true of a
primitive's own mesh. **It does not survive a boolean.** A union re-triangulates, and the vertices
it creates lie on neither input surface:

```
two helical ridges, each base ring at exactly radius 6.00000
their union's base ring reaches        5.94867  =  6 * cos(180/24)
```

Half a polygon step inside, in empty space as far as an exact field is concerned — and still a
facet artifact, still converging as 1/fn². Which is what the four small entries in T121's table
were doing all along:

| part | default | fn=24 | fn=48 | fn=96 | facet bound at fn=96 |
|---|---|---|---|---|---|
| `KnuckleHinge` | 0.19098 | 0.00000 | 0.00035 | 0.00000 | 0.01632 |
| `KnuckleHingePair` | 0.13384 | 0.02143 | 0.00728 | 0.00013 | 0.01632 |
| `RingHook` | 0.11555 | 0.02114 | 0.00806 | 0.00022 | 0.00599 |
| `SnapSocket` | 0.04966 | 0.00456 | 0.00140 | 0.00033 | 0.00433 |
| `RobertsonMask` | 2.00912 | 2.00799 | 2.00799 | 2.00799 | 0.00117 |

Four of the five converge to nothing; `RobertsonMask` does not move at all and exceeds its bound by
1700x. So `DISAGREE` goes from six rows to one, and the comparison **refines before it believes a
departure**: a part that departs is rebuilt at fn=96 and held to the sagitta of one polygon step at
its own radial reach — `(1 - cos(pi/sides)) * reach`, an allowance derived from the part's size
rather than chosen, as T121's recursion budget is derived from its outline's.

### Controls

| control | result |
|---|---|
| ridge referenced to `max` again (the old inward convention) | 11 tests fail across `test_threading.py` and `test_bottlecaps.py`, plus `test_every_part_field_evaluates.py::...[ThreadHelix]` |
| PCO-1810's conversion applied to PCO-1881's cap again | 2 tests fail |
| the refinement does not refine (`fn` ignored) | all four parts removed from `DISAGREE` fail — the refinement is load-bearing for exactly them |
| a fixed entry left in `DISAGREE` (`KnuckleHinge: 0.20`) | `test_no_recorded_disagreement_is_really_a_facet_artifact[KnuckleHinge]` fails |
| each thread-break fixture asserted against the *uncut* ridge first | the break test cannot pass by having nothing to cut |

### Plan rules

* A ridge's direction is a fact about the part's purpose, not a detail: a thread for adding to a
  cylinder has to grow away from it, and the only test that can tell is one that measures the radii
  the mesh occupies. An envelope cannot, when something wider sets the envelope.
* A shared profile helper carries a convention. When two callers need opposite ones, the conversion
  belongs at the call site and has to say which end it references, or the next caller gets whichever
  convention the helper happened to be written for.
* One field per upstream number. Where two variants spell the same dimension differently, a single
  field with one conversion silently gives one of them the other's arithmetic.
* **A one-sided criterion is one-sided for a reason; check that the reason still applies.** Faceting
  inscribes *a surface*. After a boolean there is no single surface to inscribe, and the artifact
  moves to the side the criterion treats as proof.
* Refine before recording a disagreement. A departure that falls as 1/fn² is the mesh; one that does
  not is the geometry. Nothing else distinguishes them, and the figure alone never did.


## T123 — The three tools nobody pinned ✅

**§12.2 item 81. Q-3, Q-1, E-5.**

The pull request was red and the working copy was green. `pytest` passed locally with
**8507 passed, 14 skipped, 10 xfailed**; the same commit in CI reported **26 failed** on every one
of 3.11, 3.12 and 3.13, plus a `ruff check .` failure on a file that had not been touched. Nothing
about the code differed. Three tools did, because three workflows install them unpinned and take
whatever released most recently.

| tool | local | CI | what it did |
|---|---|---|---|
| ruff | 0.16.0 (pinned in `.pre-commit-config.yaml`) | latest | `SIM102` grew to cover `elif` bodies → 1 lint error in `docs/_rstgen.py` |
| pytest | 9.1.1 | 9.2.0 | `approx` stopped accepting nested sequences → 10 failures in one test |
| pythonscad | 1.1.2 | 1.2.0 | `linear_extrude(scale=)` rejects a scalar → 7 failures; its stubs re-sign three functions → 9 more |

**A gate that is not reproducible is not a gate.** Each of these turns a branch red with no commit
behind it, and -- worse -- each is invisible to the person who can act on it. `ruff check .` was
clean on every machine in the project while being broken in CI.

### And a fourth reason `ruff check .` could not be trusted: the suite's own scratch file

`tests/test_backend_type_parity.py` writes the module it hands to mypy to
`REPO_ROOT/.mypy_parity_check.py` -- eleven times, for about a second each. `ruff check .` sees it
there (it is not ignored) and reports `D100` and `CPY001`. Measured with a poller: **174 of 174**
lint runs failed while that one file was in flight, and 0 of 271 after the scratch module moved to
a temporary directory. CI never saw it, because lint and the suite are separate jobs on separate
checkouts; what it did instead was report two errors, repeatedly, over several sessions, in a file
that no longer existed by the time anyone looked for it. An error nobody can reproduce teaches
people to disregard the gate, which is how the real one above went unnoticed.

What mypy resolves is decided by *cwd*, which stays at the repository root either way -- the
sibling gate this file's docstring says it reuses, `tests/test_docstring_examples.py`, has always
written its snippets to a `tmp_path_factory` directory. A poller over a full suite run found no
other test writing into the repository root, `tests/`, `pybosl2/` or `docs/` (0.4s sampling, 527s).

### ruff: pinned, with a test that keeps the two pins together

`.pre-commit-config.yaml` already declared `rev: v0.16.0`; `ci.yml` and `format.yml` installed
`ruff` unpinned. They install `ruff==0.16.0` now, and
`test_a_workflow_installing_ruff_pins_the_declared_version` fails if a workflow drops the pin or
pins a different version from the one the hook declares -- either way, one of the two would be
lying about what this repository lints with. `format.yml` matters most of the three: it *commits*
what it reformats.

The SIM102 finding is fixed as well rather than only pinned away, because it was a fair comment:
`_build_name_index` had the same `elif isinstance(...)` / `if <public>` pair twice, and both are
now one `_exported(node, all_list)` predicate. The refactor is proved inert -- both spellings
build the identical 322-name index.

### pytest: a nested `approx` that worked by accident

`test_a_turn_onto_itself_leaves_the_box_alone` compared `(list(mn), list(mx))` against
`pytest.approx` of the same shape. Nested sequences were supported up to 9.1 and raise
`TypeError: pytest.approx() does not support nested data structures` from 9.2. The comparison was
meaningful locally -- a changed box did fail it -- so this is not a weakened assertion, just one
spelled in a way one pytest release accepted and the next did not. It compares one flat sequence of
four numbers now, and the control (ignoring the symmetry record) still fails 14 tests.

### pythonscad: the TypeError that uncovered two silent no-ops

This is the one worth reading. `linear_extrude(scale=)` takes a number or an `[x, y]` pair in
OpenSCAD; PythonSCAD only ever acts on the pair. Up to 1.1.2 a scalar was **dropped silently**, and
`pybosl2/shapes2d/base.py` knew it -- it converts, with a comment saying why. Three call sites
reached the native extruder directly and passed the scalar through, so, measured on 1.1.2:

| call | built | should have built |
|---|---|---|
| `rounding_edge_mask(length=20, radius1=6, radius2=2)` | 6.1 x 6.1 at **both** ends | 6.1 tapering to 2.03 |
| `fillet(length=20, radius1=6, radius2=2)` | the same, via `rounding_edge_mask` | the same taper |
| `extrude_from_to(circle(radius=4), ..., scale=2)` | identical to `scale=1` | 7.88 → 15.77 |

The third is the function's **own docstring example**. A tapered edge mask that does not taper is
still a solid, still exports and still cuts something, which is the blind spot T89's groove and
T115's strokes sat in -- and `test_fillet_builds` only asked whether it built. From 1.2.0 the same
call raises `TypeError: Invalid linear_extrude scale parameter`, which is how a defect that had
been shipping quietly arrived as seven red tests.

The conversion is one helper now (`pybosl2._helpers.scale_pair`), used by every route to the native
extruder, and `tests/test_a_scalar_scale_tapers.py` measures the two ends of what each public
spelling builds -- four extrusion routes and two masks. The control that passes the scalar through
again fails six of its eight tests.

**Fixing the taper exposed a second defect in the same function.** `rounding_edge_mask` builds its
cross-section at the *larger* radius and scales down, so a mask asked to **grow** from `radius1` to
`radius2` was turned over afterwards -- with `rotate(180, [1, 0, 0])`, which reverses Y as well as
Z. The cutter came out in the **-Y quadrant** while every other spelling of the same mask sits in
+X/+Y, so it was aimed at the wrong side of its edge. Nothing could see it while the taper itself
was being dropped: both ends were the larger radius, and a mask that removes *something* near an
edge produces a rounded-looking cube. It is `mirror([0, 0, 1])` now -- Z only -- and the two radius
orders are each other's reverse, measured at both ends of both.

Two tests had to be corrected rather than adjusted, and both described the fix in their own prose:

* `test_extrude_from_to` asserted the solid was `approx(8.0)` wide -- the *unwidened* diameter --
  with the comment "widened by scale=2". It is 16 wide now, and the untapered case is asserted
  beside it.
* `test_edge_profile_asymmetric` asserted `not inside([9.9, 9.9, 0])` and `inside([9.8, 9.8, 0])`
  for "a shallow fillet -- 1mm here, so only the last 0.1mm goes". It measures the cut along the
  45-degree diagonal at three heights now: **0.4438, 0.6340, 0.8242**, and the ratio between the
  ends is `2.6 / 1.4` -- the mask's own radius ratio, which is the one form of the claim a facet
  count has no vote in.

### pythonscad: the stubs, bounded rather than guessed at

The remaining 9 failures are `test_backend_type_parity`, which is the only gate that type-checks
with the wheel installed and therefore the only one that sees its `.pyi` files change. 1.2.0
re-signs `osimport` (overloads), `cylinder` and `sphere`, which produces **29 errors in 9 files of
`pybosl2`** -- none of them about the two backends disagreeing, which is what that file exists to
report. The `test` extra is bounded at `pythonscad<1.2` with the reason written next to it, one
test states the bound in a single sentence instead of nine stack traces, and reconciling the stubs
is [T124](#t124--reconcile-the-pythonscad-120-stubs).

### Controls

| control | result |
|---|---|
| a workflow installs `ruff` unpinned | `test_a_workflow_installing_ruff_pins_the_declared_version[ci.yml]` fails |
| a workflow pins a ruff other than the hook's | the same test fails |
| `scale_pair` hands the native a scalar again | 6 of the 8 taper tests fail |
| the growing mask turned over about X again | `test_a_tapered_edge_mask_cuts_the_edge_it_is_aimed_at` fails; the taper-ratio test does **not**, which is why the quadrant needed its own assertion |
| the symmetry record is ignored | 14 bounds tests fail (the flattened `approx` still bites) |
| `_exported` re-expanded to the old nested `if` | ruff 0.17+ reports SIM102 again; the index is unchanged either way |

### Plan rules

* **Pin every tool a gate runs.** A lint rule set, an assertion library and a native wheel are all
  inputs to the gates; unpinned, they make the gate's verdict depend on the day it ran.
* One pin, one place. The version lives where the repository already declared it
  (`.pre-commit-config.yaml` for ruff, the `test` extra for the wheel), and a test keeps the copies
  together rather than a comment asking nicely.
* A version bound carries its reason and its task number, or the next person reads it as caution
  and widens it.
* **When an upgrade turns something red, ask what the old version was hiding.** Three of these
  failures were a parameter that had never done anything; the TypeError was the first thing to
  report a defect that every release had shipped.
* A fix that makes a dropped parameter real will break the tests written while it was dropped.
  Both of the two here asserted the no-op and *described the taper* in the same breath, which is
  the signature to look for -- a comment that does not match the number beside it.

## T124 — Reconcile the pythonscad 1.2.0 stubs ✅

**§12.2 item 81. PAR-1, Q-2.**

`pythonscad<1.2` in the `test` extra is a bound, not a verdict. 1.2.0's `.pyi` files disagree with
`pybosl2`'s calls in 29 places across 9 files, measured by
`tests/test_backend_type_parity.py` (the only gate that type-checks with the wheel present):

| shape of the error | count | example |
|---|---|---|
| a native handle arrives as `object` | 9 | `Argument 1 to "CsgSolid" has incompatible type "object"` |
| `osimport` overloads no longer match a kwargs dict | 2 | `No overload variant of "osimport" matches ...` |
| `cylinder` / `sphere` re-signed, so `**kwargs` mismatches | 2 | `expected "bool \| None"` |
| `multmatrix` wants `Sequence[Sequence[float]]`, gets `list[object]` | 2 | `pybosl2/shapes3d/cylinder.py:546` |
| `PyOpenSCAD` assigned to a `CsgSolid` variable | 8 | `pybosl2/shapes3d/cuboid.py:475` |
| `CsgSolid(None)` / `polygon(Path2D)` / `Returning Any` | 6 | `pybosl2/_stroke3d.py:256` |

Several look like this package being loose in ways the older stubs let pass, which is worth fixing
on its own account. The rest are genuine signature changes, and a few may not be satisfiable
against both stub versions at once -- in which case the question is which version the project
supports, and that is a decision rather than a fix.

### Closed, and the bound is off

**The published 1.2.0 cannot be installed on this machine, and its sdist cannot be built at all.**
It publishes **arm64-only** macOS wheels where 1.1.2 had `macosx_15_0_x86_64`, and the sdist is
missing three sets of files its own sources include, every one of them a `MANIFEST.in` pattern that
does not match what the build needs:

| shipped | misses | files |
|---|---|---|
| `include ./src/utils/*.h` | `.hpp` | `scope_guard.hpp`, included by `src/io/export.cc` |
| `include ./src/platform/*.h` | every `.mm` | `PlatformUtils-mac.mm`, added by `setup.py` on Darwin |
| `recursive-include ./submodules/ *.h *.hpp *.cpp` | `.inl` | 9 libfive template files under `src/render/brep/` |

The first breaks the build on *any* platform; the second on macOS specifically. Each was found by
a separate ~30-minute compile, which is why the fourth round began by resolving the whole include
graph statically -- 221 compiled sources, 475 files reached, and after the eleven files were
supplied exactly four unresolved includes remained, all false positives (a system boost header, a
generated one, a libtess2 internal, and a Tracy include behind an `#ifdef`).

Built with the files supplied and `ARCHFLAGS="-arch x86_64"` -- this interpreter is universal2, so
the default build compiles `-arch arm64 -arch x86_64` and would have failed at the link step
against x86_64-only Homebrew libraries. 33 minutes, and the vendored libfive is byte-identical to
`libfive/libfive@master` on a file that *is* shipped, so the `.inl` files fetched to fill the gap
are the right ones rather than a guess.

**What the real install then said.** `mypy --strict` reported **27 errors in 8 files** -- matching
the staged `MYPYPATH` reproduction exactly, which is what made a 3-minute verify loop possible --
and the full suite reported **8514 passed, 10 failed**, every failure in
`tests/test_backend_type_parity.py`. So nothing about 1.2.0's *runtime* troubles this package once
`scale_pair` is in place; the whole of the gap was the type surface.

| group | count | what it was |
|---|---|---|
| `CsgShape2D(child)` / `Bosl2Solid(child)` | 6 | `child: object` is the protocol's own parameter, so the faith belongs at the construction site as a `cast` |
| `_as_native_3d` returns | 3 | the function *is* the boundary; three casts say what its docstring says |
| `**kwargs` dicts | 3 | `dict[str, Any]`: the native takes one precise type per name, which no narrower value type describes |
| `_finish` / `_finish3` parameters | 3 | both accept a wrapper as well as a handle, and only `_finish` said so |
| the two shear matrices | 2 | `list[list[float]]`, not a join of `list[int]` and `list[float]` |
| `cuboid`'s `shape` variable | 8 | genuinely either kind; declared once before its first binding |
| `polygon(Path2D)`, `textmetrics["advance"][0]` | 2 | plain floats, and the narrowing spelled out |

**Two of the fixes are more than annotations.** `_finish3` never unwrapped, and
`CsgSolid.__init__` does not either, so the wrapper spelling was one step from a `Bosl2Solid` whose
`.shape` is a `Bosl2Solid` -- the hazard `_stroke3d` records hitting, where `.vnf()` fails on a
perfectly good solid. It unwraps now, like its 2-D twin. And `polygon()` is handed plain floats
rather than numpy rows, which is what every other native polygon call in the package already does.

**One attempt went the wrong way and is worth recording.** Narrowing `child: object` to
`CsgShape2D | PyOpenSCAD` on `position`/`align`/`attach` removed six errors and added **thirteen**:
an implementation may *widen* a parameter, never narrow it, so the `Solid` and `Flat` protocols
rejected the narrower signature. The parameter is `object` again and the cast sits at the
construction site, which is where the faith actually lives.

`pythonscad<1.2` is off the `test` extra, and
`test_nothing_caps_pythonscad_below_the_release_that_carries_typing` reads the cap back so the next
awkward stub release is not answered the same way.

### How it was found (the original entry)

**Do not start by widening the bound.** Install 1.2.0 in a scratch environment, run
`tests/test_backend_type_parity.py`, and work the list down; the bound comes off when the list is
empty, and `test_the_native_typing_this_gate_reads_is_present` is what says which contract your
environment checks.

Two things to know before starting. **1.2.0 publishes no macOS wheel** for this machine's platform
tag (`macosx_15_0_x86_64`, cp314) while 1.1.2 does, and its sdist compiles the OpenSCAD core, so a
scratch environment on macOS means a full C++ build; Linux has manylinux wheels for 3.11, 3.12 and
3.13. And the `scale_pair` fix from T123 is **verified against 1.1.2 by measurement and against
1.2.0 by reading its source** -- `src/python/py_extrude.cc` requires a two-element sequence -- so
running the taper tests against a real 1.2.0 is the first thing worth doing here, not the last.

One more thing this task should settle: `tests.yml`'s `typecheck` job installs `mypy numpy
typing-extensions` and **not** the wheel, so `mypy --strict pybosl2 tests` passes there with every
native symbol an `Any`. That is why CI's own mypy job was green while the parity test reported 29
errors from the same commit. Whatever version the bound ends at, the job that type-checks should
install what the gate is about.


## T125 — Upgrade the pinned tools, and refuse the solid that cannot be used ✅

**Requirement:** SPEC Q-3 (one declared version of each gate's tool), E-4 (bad input raises,
naming the fix).

The other half of [T123](#t123--the-three-tools-nobody-pinned). T123 pinned three unpinned tools
*at the versions already installed*; this took them forward instead — ruff 0.16.0 → 0.17.6, pytest
9.1.1 → 9.2.0, mypy 2.3.0 → 2.4.1, with the pins moved to the current releases in
`.pre-commit-config.yaml` (including `mirrors-mypy` v1.19.0 → v2.4.1, a full major behind),
`ci.yml` and `format.yml`.

**A fourth place installs ruff, and it was the one red on `main`.** `docs/Makefile`'s `tidy` target
runs `ruff check --fix . && ruff format .` after Sphinx, so the docs build is a lint gate — and its
ruff came from the `docs` extra's `>=0.4`, not from any workflow. `make html` failed on
`docs/_rstgen.py`, a file the docs build only reformats. So `tests/test_ci_gates.py` reads
`pyproject.toml` as well as the workflows: a scan of the workflows alone would never have looked
there, which is the point.

**`dashed_stroke` returned a solid that cannot be used.** `Bosl2Solid(None)` is not an empty solid
— `bounds()` raises, `vnf()` raises `AttributeError: 'NoneType' object has no attribute 'mesh'`,
and `|` raises a raw `TypeError` naming `NoneType`. Three violations of the error contract from one
return value, and `dashpat=[0, 0]` reached it. There is no usable empty solid to hand back (the
native `union([])` wraps to the same object), so a pattern with no length is refused where it is
given, with the message pinned.

Two details recorded rather than smoothed over. The second `Bosl2Solid(None)` site is unreachable —
a zero-length path, a pattern longer than the path, an all-off pattern and a `mindash` above every
dash each still produce a tube — so it is a refusal under `# pragma: no cover` carrying that list.
And the 2-D spelling answers the same input with an empty `Region`, which *is* usable, so the two
dimensions now differ deliberately and `Path3D.dashed_stroke`'s `Raises:` says so, rather than the
2-D side being changed to match.

Found by type-checking against pythonscad 1.2.0's stubs, which type `PyOpenSCAD` and so reject
`None` at that call. The remaining 11 errors in 4 files were closed by
[T124](#t124--reconcile-the-pythonscad-120-stubs).


## T126 — The cone that was two stepped cylinders ✅

**Requirement:** SPEC PAR-1 (the two backends build the same solid), PAR-5 (an identical call
places and shapes a solid identically on either backend).

T121 recorded six parts whose CSG mesh departed from their SDF field. T122 fixed one, showed four
to be facet artifacts of a boolean's re-triangulation, and left the sixth with its measurement:
`RobertsonMask`, 2.008mm, 22 of its 27 vertices outside the field, **unmoved at any resolution**.
That figure was the symptom of a defect in `cyl`.

### What was wrong

`RobertsonMask` cuts a square recess with `prismoid([m_bot, m_bot], [m_top, m_top]) & cyl(diameter1=0, diameter2=...)`.
Probed piece by piece, the prismoid agreed exactly, the cone agreed exactly *at its mesh vertices*,
and the intersection was 2.009 out — which is the radial distance of the prismoid's corner at that
height, the giveaway that the cone's field was reading as though it had no radius there.

`_cyl_edge_sdf` composes `max(wall, rim)`, where `rim` is the better of two per-end candidates and
each candidate is a corner in the `(radial - r_ref, |axial| - hb)` frame. `r_ref` is **that end's
own radius, read as a vertical half-width**. For `radius1 == radius2` that vertical line is the
wall itself, so the term was redundant and right, and that is the whole reason this survived:

| | `radial - r_ref` is | effect |
|---|---|---|
| a plain cylinder | the wall | correct, and redundant with `wall` |
| a taper | a vertical line through one rim | clamps that half to that rim's radius |

So a frustum was a pair of stepped cylinders: the bottom half cut to `radius1`, the top half to
`radius2`, each intersected with the wall. The half that ends at the **wider** rim is unharmed,
because there the clamp is looser than the wall. Measured on an 8-to-2 cone, `height=20`: the field
reads **+1.96 at a point 0.44 inside the solid**, and every probe below the mid-plane is wrong. With
`diameter1=0` the bottom half collapses onto the axis, which is the cone `RobertsonMask` cuts with.

### Why four guards could not see it

A cone's defect lives in the **interior of its wall**, and all four instruments looked only at ends:

| guard | what it samples | why that is all corners |
|---|---|---|
| `bounds()` on both backends | two analytic triples | a box cannot see inside itself, and both agree |
| `test_every_part_field_evaluates` | the CSG mesh's vertices | a cone's mesh is its apex and two end rings |
| `test_sdf_rim.py::_worst_on_profile` | the profile's vertices, plus midpoints of its **axis-aligned** segments | a cone's wall is the one straight segment that is *not* axis-aligned, so its midpoint was skipped |
| the recorded 2.008 itself | one number | it was filed as a known difference, not chased |

Every profile vertex those tests do sample is a point where `radial - r_ref == 0`, which reads zero
whether the term means anything or not. `_worst_on_profile`'s midpoint rule is the sharpest of
these and the closest to catching it: the rule admits a straight segment's midpoint and excludes a
curved one's, because a chord of an arc sits inside the true curve and that is faceting rather than
a defect — but it tests *axis-alignment* as a proxy for straightness, and a slanted wall is
straight.

### The fix

Measure the body from the wall line; leave each rim's treatment in the nominal frame BOSL2 states
it in. The two are different frames and conflating them is what went wrong in both directions:

* **The body** is `max(wall, end)`, the exact frustum — `_cylinder_sdf`, the path `shift=` takes,
  had this right all along.
* **A chamfer's cut plane** runs between `(r_ref - dx, hb)` and `(r_ref, hb - dy)` on the profile,
  both stated against the end radius, so the plane keeps `radial - r_ref`. (Measuring the plane
  from the wall instead moves the cut: it was the first thing tried, and it broke all five of
  T42's treated-taper cases.)
* **A rounding's fillet** is centred at `(r_ref - a, ±(hb - a))` — confirmed against `cyl_profile`,
  which puts an 8-to-4 cone's 2mm fillet centre at exactly `(6, -8)`, **1.94029 from the wall
  rather than 2**. So BOSL2's arc is tangent to the end face and merely *meets* the wall; it is not
  a tangent fillet, and the nominal frame is the right one. What that frame cannot carry is how far
  the solid reaches between the rims, so the rounded rectangle is unioned with the body stopping
  `a` short of the end face, and the final `max(wall, rim)` keeps the result inside the wall.

Because `radius1 == radius2` makes the wall distance reduce to `radial - radius1` exactly, **every
untapered cylinder evaluates identically** — which is most of what the suite builds. The chamfer
branch is the same expression term for term; the rounding branch gains a union term that cannot
change a value, because `{radial <= R} & {|axial| <= hb - a}` is a *subset* of the rounded
rectangle and for nested regions the larger one's distance is never the greater.

### The test

`tests/test_sdf_rim.py::test_the_solid_fills_the_profile_csg_revolves` asks the complementary
question to every existing probe: not "is each mesh vertex in the field?" but "is each point of the
solid in the field?". It sweeps the interior of the polygon CSG revolves, over twelve shapes —
plain, widening, narrowing, to a point, from a point, a shallow 8-to-8.5 taper, and the chamfered,
rounded and single-ended rims — plus all five cylinder spellings.

It is one-sided for the mirror image of the reason the vertex probe is. CSG revolves that polygon
*exactly*, so in the `(r, z)` half-plane the polygon is not an approximation of the solid — it is
the solid, up to the chord sagitta, and a rounding's chords are **inscribed** in its arc and can
only make the polygon smaller than the ideal shape. A point strictly inside the polygon is therefore
inside the ideal shape, and `field > 0` is the whole assertion, with no tolerance. The sagitta is
*measured*, not chosen: the same profile is rebuilt at `fn=512` and the two are compared by Hausdorff
distance, which is 0 for anything without an arc.

Two details the first version got wrong, both worth keeping: a 24×24 grid over round dimensions puts
sample points **exactly on** the slanted wall, where the field is correctly zero and shapely's
`contains` is happy to call them interior — hence `INTERIOR_FLOOR`. And a case asking for
`chamfer1` with `rounding2` is refused by the library, as BOSL2 refuses it, so that is not a shape
to test.

### Left open, with its measurement

`ARC_CLIPPED` in the same file: `max(wall, rim)` applies the wall as an *infinite* half-plane, while
BOSL2's profile stops the wall at the fillet's tangent point. On a cone that widens away from a
rounded end, the wall line falls inside the near-vertical arc and shaves it. 8-to-12 with a 2mm
rounding reads 0.000000; **8-to-20 with 3mm reads 0.51 and 4-to-20 reads 0.88**. The figures are
identical to six decimals before and after this task's fix, so it is a separate defect, and the fix
is for the rim candidate to own its own axial band rather than for the wall to be clipped globally.

> **T127 closed this**, and the entry's own second assertion — "this no longer reproduces, so
> delete its `ARC_CLIPPED` entry" — is what reported it. See
> [T127](#t127--the-wall-that-did-not-know-where-to-stop).


## T127 — The wall that did not know where to stop ✅

**Requirement:** SPEC PAR-5 (an identical call shapes a solid identically on either backend).

The defect [T126](#t126--the-cone-that-was-two-stepped-cylinders) measured and declined to fix,
with its numbers: `_cyl_edge_sdf` ended with `max(wall, rim)`, applying the wall as an **infinite
half-plane**. BOSL2's profile is a polygon — its wall *segment* ends at the fillet's tangent point
and the arc takes over from there. Near that point the arc is vertical, so on a cone that widens
away from a rounded end the wall line falls inside the arc and shaves it off.

It needs a steep taper and a large rounding to show at all:

| cone | rounding | worst \|field\| on the profile |
|---|---|---|
| 8-to-12 | 2mm | 0.000000 |
| 8-to-20 | 3mm | **0.51** |
| 4-to-20 | 3mm / 1mm | **0.88** |

### The fix

Each rim candidate owns its own **axial band** — the last `a` before the end face, where the
fillet rather than the wall is the boundary — so the wall constraint is relaxed exactly there and
nowhere else, and the global `max(wall, rim)` goes away because every candidate now carries the
wall itself.

### The obvious form of it was worse, and only a field dump showed that

Simply dropping the wall term from the rounded branch (`min(max(rounded, -qv), max(wall, qv))`)
also fixes the arc and **passes all 82 tests in the file**. Dumping the field over a 441-point
grid and diffing it against the previous commit is what caught the cost:

| case | values changed | worst | sign changes |
|---|---|---|---|
| plain cylinder | 0 / 441 | — | 0 |
| plain, rounded | **110 / 441** | **2.000000** | 0 |
| plain, clipped fillet | **110 / 441** | **2.000000** | 0 |

No sign changes anywhere, so the *solid* was identical and no test could object — but the field
now **underestimated depth inside a plain rounded cylinder by up to the rounding radius**, for a
shape that had nothing wrong with it. Writing the relaxation as `min(wall, -qv)` instead — which
as a distance is the union of "inside the wall" and "within `a` of the end face" — keeps the wall
binding everywhere else. The same dump then reports:

| case | values changed | worst | sign changes |
|---|---|---|---|
| plain, rounded / chamfered / clipped | **0 / 441** | — | 0 |
| 8-to-4 taper, rounded | 96 / 441 | 1.68 | 0 |
| 8-to-20 taper, rounded | 43 / 441 | 1.57 | **1** — `+0.154` to `-0.392` |

That one sign change is the shaved fillet coming back, and it is the only place the solid moves.

**The lesson is about the gate, not the arithmetic.** Every test in this file asks about the zero
set — "is the field zero on the profile", "is every interior point inside" — and two
implementations with identical zero sets and very different field quality are indistinguishable to
all of them. The zero set is not the whole contract: `S-19`'s offsets and shells read the
magnitude. A before-and-after dump of the field is cheap and is the only thing that saw it.

### And writing that down broke a different gate, correctly

`test_function_length.py` reported `sdf/shapes3d.py` at 8 over-long functions against a budget of
7 — the reasoning above, as inline comments, pushed `_cyl_edge_sdf` past 50 code lines. The gate's
own message says what to do: *"split it rather than commenting it into sections"* (PLAN S-2). So
the loop body is `_rounded_rim_sdf` and `_chamfered_rim_sdf`, one per treatment, each carrying its
reasoning in a **docstring** — which the gate deliberately does not count, because counting them
would make S-2 penalise documentation. Dumped over a 3087-point grid across seven shapes, the
split changes **0 values**: a decomposition and nothing else. The budget was not raised.


## T128 — Ask the filled question of the whole family ✅

**Requirement:** SPEC PAR-1 (the two backends build the same solid), PAR-5.

[T126](#t126--the-cone-that-was-two-stepped-cylinders) found that every tapered `cyl` on the SDF
backend had lost the half ending at its narrower rim, and that **four separate guards could not
see it**. The reason they could not is general, not specific to cylinders: all four ask about a
*surface*.

| instrument | what it samples |
|---|---|
| `bounds()` on both backends | two analytic triples |
| `tests/test_every_part_field_evaluates.py` | the CSG mesh's **vertices** |
| `tests/test_sdf_rim.py::_worst_on_profile` | the **profile** CSG revolves |
| the recorded 2.008 disagreement | one number, filed rather than chased |

Nothing asked whether the solid is **filled**. T126 closed that for cylinders, in the rim file
where the fix lived. This asks it of the whole primitive family, because the next one will not be
a cylinder.

### The test

`tests/test_every_solid_is_filled.py` sweeps each primitive's bounding box on a 13³ grid and
compares the SDF field's sign against the CSG solid's own `inside()`, **two-sided** — a solid that
is too *small* is precisely what nothing could see. The skipped band is the mesh's facet sagitta,
derived exactly as `_facet_bound` derives it, not chosen: inside that band the backends are
entitled to differ, since a tessellation inscribes, making a round shape's mesh slightly small and
a round *hole's* mesh slightly tight. Curves are meshed at `fn=64` so the band is small and
computable; left at the ambient default it would be 16x wider and swallow most of a small shape.

### The result is negative, and the instrument is calibrated

No other tapered primitive has the defect — `prismoid` (narrowing, widening, oblique, and to a
point), `regular_prism`, `pie_slice`, `tube`, `rect_tube`, `sphere` and `cuboid` all agree exactly.

That claim is worth nothing on its own, so the calibration was run against
`pybosl2/sdf/shapes3d.py` as it stood **before** T126, and is recorded in the file's docstring:

| row | points inside the mesh but outside the field | worst |
|---|---|---|
| `cyl narrowing` | 96 | +2.8650 |
| `cyl widening` | 96 | +2.8650 |
| `cyl to a point` | 52 | +3.4401 |
| `cyl rounded` | 84 | +2.3412 |
| `cyl chamfered` | 84 | +2.3412 |

**5 failed, 13 passed** — and the thirteen that pass include `cyl plain`, because an untapered
cylinder never had the defect. The instrument fires on exactly the shapes that were broken.

### Its known blind spot, stated

A defect thinner than the grid step is invisible here by construction. That is not hypothetical:
T126 recorded that the shallow 8-to-8.5 taper passed the rim file's area sweep for the same
reason, its missing sliver being 0.25mm against a 0.354mm step. Thin cylinder cases are pinned
sharply by `tests/test_sdf_rim.py`; this file is for catching a *whole missing region* in a shape
nobody thought to look at.


## T129 — The enum that refused its own values ✅

**Requirement:** PLAN X-3 (a new public callable arrives with three tests), SPEC E-5, O-6b.

X-3 was the **last `unenforced` requirement** in the registry — 234 enforced, 40 reviewed, 19
unenforced at T39, and this was the one left. Its three tests were each already enforced
package-wide:

| the third | enforced by |
|---|---|
| builds and is measurably right (X-8) | `test_assertion_quality.py::test_no_test_asserts_only_that_a_result_exists` |
| builds with the minimum arguments (Q-4) | `test_defaults.py::test_argument_free_constructors_either_build_or_explain` |
| its docstring example validates (Q-6) | `test_docstring_examples.py`, `validate_examples.py` |

None of them answers *"is this particular public name reached by any of them"*. So the gate
walks `pybosl2.__all__`, keeps the callables, and requires each to be used somewhere in the
suite. Paired with X-8 it means something: every public callable is reached **and** no test
merely asserts that a result exists. Either half alone is worthless — "is named in a test" is
exactly the existence-only coverage T13 spent a task deleting.

### What it found

**`StaggerMode` refused two of its own three values.** `grid_copies(stagger=)` is annotated
`bool | StaggerMode` and validated against `(False, True, StaggerMode.ALT)`:

| passed | before | after |
|---|---|---|
| `False` / `None` / `"none"` / `StaggerMode.NONE` | 9 copies / 9 / 9 / **raised** | 9 copies, all four |
| `True` / `"standard"` / `StaggerMode.STANDARD` | 5 copies / **raised** / **raised** | 5 copies, all three |
| `StaggerMode.ALT` / `"alt"` | 4 copies / 4 copies | unchanged |

The annotation promised all three enum values and mypy agreed, so this failed only at runtime,
and only for the two spellings a caller's editor suggests most readily. `"alt"` worked by
accident: a `StrEnum` member compares equal to its own string, which is also why `"none"` and
`"standard"` looked like they ought to.

**Widening the validation would not have fixed it.** The function tests `stagger is False` in
three separate places and an enum member is never `False`, so merely accepting
`StaggerMode.NONE` would have made "none" lay out a *staggered* grid. `_stagger_mode()`
normalises once at the top and the three sites read the normalised value.

This is the third enum defect of the campaign — T106 found two enums that changed nothing when
set, T98 found one carrying two vocabularies under one parameter name — and **all three were
enums no test touched.** An exported enum is the most discoverable thing in an API: a caller
sees `StaggerMode.STANDARD` in their completions and reasonably assumes it works.

### The gate took three attempts, and that is the interesting part

| scan | count reported | why it was wrong |
|---|---|---|
| the files as **text** | 5 | **It satisfied itself.** The gate's own docstring names the enums it found, so its prose counted as coverage — the test written to catch them would have masked them forever |
| the **AST's identifiers** | 7 | Too strict: this suite exercises real code through *source strings* — `_render(tmp_path, "roof(s2.square([20, 10]))")`, and `test_facets.py`'s `"isosurface.py::Metaball.sphere"` registry — so `roof` and `Metaball` were reported uncovered when they are nothing of the kind |
| identifiers **plus non-docstring string literals** | 2 | right: a docstring is a `Constant` that is the first statement of a module, class or function, which is exactly the line between prose and code here |

The last two, `OSType` and `jittered_poly`, got real tests rather than an exception entry, so
the allow-list is empty. Removing any one of the new tests makes the gate name the callable it
covered.

### The registry after this

**235 enforced, 40 reviewed, 1 withdrawn, 0 unenforced.**


## Keeping this file honest

The mapping table at the top is the contract between this file and the spec. Two ways it goes
stale, both cheap to prevent:

* A task lands but §12.2 keeps its row — fix by moving the row to §12.1 **in the same commit** as
  the code, per SPEC §13 rule 4.
* A new defect is found and only lands here — always add the §12.2 row first; this file never
  holds work the spec does not know about.

When a review turns up something new, the order is: reproduce it as a user would, add the §12.2
row citing the requirement it violates, then add the task here with its plan rules and its test.

## T130 — The rim that was measured against the wrong wall ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), PAR-4, PAR-5, B-9.

**Four defects, both backends, and the instrument that could not see any of them.**
`tests/test_sdf_rim.py` asks whether the SDF field is zero at every vertex of the profile
the CSG backend revolves. That is the sharpest cross-backend statement available and it is sound —
the profile is not an approximation of the CSG solid, it *is* the CSG solid. What it cannot ask is
whether the profile is right, and **nothing in this repository had ever compared a rim against the
`.scad` it was ported from.**

T42 measured the fillet centre on a tapered cone, found it on the vertical line through the
nominal radius, and recorded that as BOSL2's rule: *"BOSL2 puts a treated rim's inner endpoint at
the nominal end radius and runs the wall from there to the other end's endpoint … so a chamfered
cone's wall is not the line through its two nominal corners."* It read that off this library's own
`cyl_profile`. `_wall_line_sdf` then grew two per-end insets to tilt the wall onto the points the
rim had vacated, T126 matched the SDF fillet to the same centre, and T127 refined the agreement.
**Two backends agreeing is not evidence about BOSL2.**

### What BOSL2 actually does

`_cyl_path()` fits the fillet with `arc(r=, corner=[inner, corner, far end])`, which is tangent to
**both** legs, and runs a chamfer from the corner *along the wall*:

```
bottom = !approx(chamf1r,0) ? [[r1-chamf1r/scale, -l/2],
                               [r1,-l/2] + xscale(1/scale, polar_to_xy(chamf1l, 90+vang))]
       : !approx(round1,0)  ? xscale(1/scale, arc(r=abs(round1*unscale),
                                corner=[[r1*scale-2*roundlen1,-l/2],[r1*scale,-l/2],[r2*scale,l/2]]))
```

So a chamfer's far end lies on the line through the two nominal corners, exactly: on an 8-to-4
cone of height 20 with a 2mm chamfer it is `(7.607768, -8.038839)`, and `8 - 4 × 18.392233 / 20`
is `7.607768` to the last digit. The wall **is** that line, and the insets were a defect dressed
as a rule.

| what was wrong | worst measured error |
|---|---|
| a tapered `rounding`'s centre was at `radius - amount`, not the corner's incentre | 0.618674 on 8→4 with 2mm; **1.324908** on 10→2 with 3mm |
| a tapered `chamfer`'s far end was off the wall | 0.394150 at the default angle; **2.120046** on 4→8 at 60° |
| `from_end=` read as the cut's own hypotenuse, not measured along the side face | **0.585786 on a plain cylinder** at the default 45°; 1.732051 at 30° |
| `regular_prism`'s rim measured at the corners, not the faces | `rounding × (1/cos(π/n) − 1)`: 0.708 on a pentagon with 3mm, **2.000** on a triangle with 2mm |
| an ambient `fn` never reached a revolved surface at all | 30 facets at every ambient value, against 16/64/128 when passed explicitly |

The fillet centre has a closed form, and it reduces to `radius - amount` when `radius1 ==
radius2`, which is why **every straight-walled case came out byte-for-byte unchanged** — the same
property that made T42's chamfer-plane generalisation safe:

```
slant = hypot(radius2 - radius1, length)
bottom: radial = radius1 + amount × ((radius2 - radius1) - slant) / length,  axial = -length/2 + amount
top:    radial = radius2 - amount × ((radius2 - radius1) + slant) / length,  axial = +length/2 - amount
```

Checked against the transcription at 42 configurations, the worst disagreement is `1.8e-15`.

And checked the other way, against the superseded code: over **44 straight-wall profiles** —
every rounding, chamfer, chamfer angle, clip and teardrop combination this function draws — the
worst point-to-point move is `1.986e-15`, which is the law-of-sines form standing in for `tan` on
the same expression. `from_end=` is the one deliberate exception and moves by exactly the
0.585786 and 1.732051 below.

### `from_end=` was wrong on a plain cylinder, and that is the part worth keeping

T42 recorded that *"BOSL2 states a chamfer either as its radial leg with an angle
(`from_end=False`) or as the cut's own length split by that angle (`from_end=True`)"*. The second
half is not what BOSL2 says. The manual says `from_end` measures the chamfer *"along the side face
from the ends"*, and `_cyl_path` agrees: `chamf1l = abs(_chamf1)` when `from_end` is set — the leg
**along the wall** is the size, and the radial leg comes from the law of sines. At 45° on a
straight wall the two readings differ by `c × (1 - cos 45°)`, so `chamfer=2, from_end=True` cut
1.414mm in where it should cut 2mm.

**Nothing could have caught this but BOSL2.** It is not a taper case, so `bounds()` agrees, both
backends agree, and the field is zero on the profile — the profile was simply the wrong profile.
That is the argument for `tests/bosl2_cyl_path.py`: 160 lines transcribed from the `.scad`,
deliberately keeping BOSL2's own names and formula order so that reading the two side by side is
the check on the check.

### `regular_prism` and the one documented difference from `cyl`

BOSL2's own description says it: *"Chamfers and roundings for this module are **always** evaluated
relative to the faces of the prism and never at corners as is done by default in `cyl()`."* This
port's docstring claimed the opposite — *"Built the same way `cyl()` is … so it shares `cyl()`'s
exact rim geometry"* — because it called `cyl_profile`, which had no way to express the difference.
`_cyl_path` implements it by setting `scale = cos(180/n)`, fitting the treatment against `r·scale`
and then `xscale(1/scale)`-ing it back out; `cyl_profile` takes a `sides=` argument and does the
same, so every treatment it can draw inherits the frame.

**The SDF backend already had this right**, because `polygon_prism` offsets the polygon and a
distance field measures that perpendicular to the faces by construction. So this is the first
defect of the campaign where **CSG was wrong and SDF was right** — and the probe in
`test_the_backends_build_the_same_solid.py` would have reported it, since the CSG base ring sat
0.71mm outside the SDF field. It never did, because its `regular_prism` row was
`regular_prism(sides=7, height=10, radius=5)`: **plain**. Of the thirteen solids in that list
taking a rounding or a chamfer, eleven were only ever built plain, and on a plain prism the wall is
vertical and no rim frame can move it — T42's own blind spot, written down and then walked into
again.

### T127's band was right for the wrong reason

Moving the centre broke `test_the_solid_fills_the_profile_csg_revolves` on an 8-to-20 cone: a point
0.077 **inside** the wall read `+0.125`. T127 had the body give way to the fillet `a` short of the
end face, which is where the tangent point sits when the wall is vertical. On a taper it sits at
`a(1 + sin vang)` — 1.4565 rather than 3 here — so the 1.54mm above it was governed by neither the
fillet nor the wall. The band is measured now and passed in.

### A fourth defect, found by a test that should not have failed

Moving the wall onto the nominal cone made `test_every_solid_is_filled.py` report the SDF holding
material 0.043 outside the CSG mesh, where the band it allows is 0.012. The band is derived, not
chosen — `(1 - cos(pi/SIDES)) * reach` with `SIDES = 64`, the facet count the test sets with
`use_defaults(fn=64)` — and the points were on the **wall**, nowhere near a rim. The mesh it got
had **30 facets**:

| `cyl(radius1=10, radius2=4, height=20, rounding=2)` | facets |
|---|---|
| under `use_defaults(fn=16 / 64 / 128)` | **30 / 30 / 30** |
| with `fn=16 / 64 / 128` passed explicitly | 16 / 64 / 128 |

30 is `360/12`, the renderer's own `$fa` default. The native `rotate_extrude` distinguishes "not
given" from `None`, so passing `fn=None` **overrides** instead of deferring — and `cyl`'s treated
branch, `torus` and `onion` all forwarded their unresolved arguments straight through.
`_ocylinder` and `_osphere` have resolved first and dropped the `None`s since they were written;
`rotate_extrude` had no such wrapper. `_orevolve` is that wrapper (SPEC R-1, R-4).

**Counting the call sites found two more, and one was worse.** `stroke_3d`'s revolved endcaps
passed no facet arguments at all, so an ambient block never reached them. And
`Path2D.rotate_extrude()` — the spelling the parts catalogue uses, and the one whose docstring
says in as many words that *"omitted, the ambient `use_defaults(fn=...)` value applies"* — came
out at **19 facets under `fn=16`, `fn=64` and `fn=128` alike**. There the `None`s were already
dropped, correctly, so nothing overrode the renderer; what was missing is that `given_arguments`
removes an unset key before the backend sees it, so there was no `None` left to notice. The
resolution is unconditional now, because the absence of the key is exactly the case that needs it.
`tests/test_ambient_docs.py` has asserted since T30 that all 498 facet parameters *carry* that
sentence; nothing asked whether any of them was true.

Eight sites bound the native revolve and five called it. Four of the five dropped the ambient
block; `regular_prism` computed its own count and was right. The three that bound it without
calling it were left behind when their callers moved to `Path2D.rotate_extrude`. A gate now holds
the count at two doors — `_orevolve` and the CSG backend's own method — because each of these was
a perfectly reasonable line to write in isolation.

So an ambient `use_defaults(fn=128)` bought nothing on a rounded cylinder (30 facets), a torus
(30) or an onion (26), and the only way to get a smooth one was to pass `fn` at the call. **It was invisible
because the old wall sat 0.35mm further out** — the probe's grid points were comfortably inside the
coarse mesh, so a band computed for 64 facets was never tested against a mesh that had 30. Fixing
the wall is what brought the two into contact.

The sharper reading is about the band: `test_every_solid_is_filled.py` derives it from the facet
count it *asked for* rather than the one the mesh *has*, and its docstring says the band comes
"from the mesh's own facet sagitta". With `_orevolve` in place those are the same number again, and
the test needed no loosening — which is the only acceptable outcome, since widening a derived band
to accommodate a defect is how a measure stops measuring.

### How the thread was found

`tests/test_option_parity.py` has measured parity per option since T39 and reads **zero**. It asks
`c - s`: the options CSG takes that SDF lacks. PAR-4 is mutual, and the reverse direction was never
scanned — so when a backend is *ahead*, the gap is in the one the figure treats as the reference
and the figure still reads zero while the call refuses. Writing `_reverse_gaps()` found two:
`regular_prism`'s `outer_radius=`/`outer_diameter=`, BOSL2's `or=`/`od=`, built on SDF and never on
CSG. Reading BOSL2's `regular_prism` to confirm they were real is what turned up the face-frame
sentence, and `_cyl_path` from there.

**Two stale records closed with it.** T40's section said *"113 remain"* and T42's *"41 gaps"*; both
were closed by T43–T48 and T63, and the measure has read zero since. The design note is kept true
by `test_the_design_note_states_the_measured_gap`; the task log was not, so two `🔶` markers were
false and the next task to be picked off the queue by rank would have been one of them.

### What this leaves open

`cyl()` passes `n=segs(max(r1,r2))` and `noscale=!circum` to `_cyl_path`, so BOSL2 states **every**
cylinder's rim in the facet frame, not only a prism's. On a straight wall the two scalings cancel
exactly and the only residue is the wall-tangent height: `rounding × (1 - cos(π/n))`, which is
0.0076 at 36 facets and 0.0003 at 180, and converges away. That is the tessellation difference B-9
already carves out, and this port does not reproduce it. On a taper it does **not** converge, which
is the defect above, and that part is now closed. Recorded here rather than left implicit, because
"it converges away" is a claim and the figures are the evidence for it.

## T131 — The group wiring nothing counted ✅

**Requirement:** SPEC G-1 (a family that travels together is a group), G-6, G-7, B2-3.

**T30's counts were in the task log, not in a test.** It recorded `Placement` as "wired into all
19 façade solid constructors" and `EdgeTreatment` into "the 13 taking both `rounding` and
`chamfer`", and nothing measured either. That is the same shape as T40's *"113 remain"* and T42's
*"41 gaps"* — both of which were **nothing** by the time T130 reran the measure two tasks later.
G-1's own enforcement is a single test about 2-D placement; `tests/test_groups.py` checks that each
group exists, composes and refuses a conflict, and none of it asks **who accepts one**.

Measured, the counts held — and the scan found two constructors the "both members" reading had
hidden:

| constructor | takes | why it was skipped |
|---|---|---|
| `solid.teardrop` | `chamfer`, `chamfer1`, `chamfer2` | a teardrop's rim has no rounded form |
| `flat.regular_ngon` | `rounding` | a polygon's corners round, they do not chamfer |

Both were reasonable to skip while an edge treatment was *two independent sizes*, because half of
the group would have been inapplicable. **`EdgeTreatment` carries one kind and one size** (G-7), so
there is nothing inapplicable about it — and a caller holding one had to unpack it by hand, which
means asking *"is this a rounding or a chamfer?"*, the one question the group exists to answer for
them. The gate is stated over *any* member rather than all of them for exactly that reason.

They accept it now, and `resolve_edge_treatment` grew a `kinds=` argument so the kind a shape has
no form for is **refused by name** rather than quietly applied as the other one:

```
teardrop(): the treatment is a rounding, and teardrop() applies only a chamfer -- so there is no
size it could use. Pass EdgeTreatment.chamfer(...), or build the shape with a constructor that
rounds.
```

That is G-6's rule one level down — where a group means less to a *shape* than it can express, the
member it cannot honour is refused rather than dropped, because honouring a rounding by chamfering
instead is the silent wrong answer E-5 forbids.

### The refusal had no guard, and the control is how that surfaced

Reverting the `kinds` check left **every test in the suite passing**. So the four tests in
`TestEdgeTreatmentKindsAShapeCanApply` are the point rather than the decoration: two assert the
group is a spelling of the loose argument and not a second behaviour (a teardrop's chamfer really
removes material — 1192.30 mm³ plain, 1154.77 at `chamfer=1`, 1050.99 at `chamfer=2`), and two
assert the refusal. A fifth control, disabling the check so the wrong kind is honoured instead of
refused, fails the same two.

### The partition is asserted in both directions, and that is the part worth keeping

Nine public callables take `anchor`/`spin`/`orient` and do not accept `placement=`: `cone`,
`cross`, `heightfield`, `cylindrical_heightfield`, `text3d`, `hexagon`, `octagon`, `pentagon`,
`right_triangle`. Every one is `@backend_only("csg")`, and **every** group-accepting constructor is
a façade one. At 19-to-0 that is a design rather than drift, and the reason is B2-3: those
constructors are the BOSL2-faithful layer, where the loose spelling BOSL2 uses *is* the API, and a
group on one of them would offer portable ergonomics on a door that opens onto a single backend.

Nothing said so anywhere, which is why the measure reads 19 of 25 and looks like six missing until
you see what the six are. The gate asserts the partition both ways, so a group added to a
backend-only constructor fails with the two things to do instead — give the shape a façade entry,
or keep the loose spelling.

**`Facets` is the one group with a ceiling rather than a floor.** G-4 settled that resolution's
public answer is the ambient `use_defaults(fn=64)` block, not a group threaded through every call,
so 53 façade constructors take `fn`/`fa`/`fs` and **none** takes `facets=`. That assertion is the
only one in the file that fails by something being *added*.

### What this closes

[T30](#t30--group-the-arguments-that-travel-together) had four open items when T130 reran the
backlog, and three had already landed elsewhere: `Texturing` was blocked on `texture=` refusing
everywhere and T37/T41 built it (5 of 5 wired), the per-end variants and the façade's parameter
duplication both went to T31. `EdgeSelection` is wired into the 2 façade constructors taking the
pair. What was left was the measure, and this is it.

## T132 — The bound that stopped matching the solid ✅

**Requirement:** SPEC S-2b (every shape reports its bounds), PAR-5, B-9.

**[T130](#t130--the-rim-that-was-measured-against-the-wrong-wall)'s own fault, found by its own
reasoning.** Moving the fillet onto the corner's incentre was right, and it invalidated the bound
sitting next to the field. Under the superseded rule the centre sat at `radius - amount`, so the
arc's widest point **was** the nominal radius and `maxr = max(radius1, radius2)` was tight by
construction. With the centre on the incentre the widest ring moves inside it, and the bound went
on reporting the radius it was asked for:

| call | true widest | declared | over |
|---|---|---|---|
| `cyl(radius1=10, radius2=4, rounding=2)` | 9.311939 | 10.0 | **+0.688** |
| `cyl(radius1=10, radius2=4, rounding=3)` | 8.967908 | 10.0 | **+1.032** |
| `cyl(radius1=10, radius2=4, chamfer=2)` | 9.425304 | 10.0 | +0.575 |
| `cyl(radius1=20, radius2=2, rounding=1)` | 18.754638 | 20.0 | +1.245 |

`tests/test_sdf_bounds_are_tight.py` allows **0.35**, so this was up to three times the project's
own bar — and the two backends disagreed on `bounds()` by the same amount, because the CSG side
measures its box from the mesh it built.

### Three bounds lists would have caught it and none did

| list | what it has |
|---|---|
| `test_sdf_bounds_are_tight.py` | `cyl tapered` (no treatment), `cyl clipped rim` (straight wall) |
| `test_backend_matrix.py::SHARED_SHAPES` | no treated taper; keyed by constructor name, so it cannot hold two configurations of one shape |
| `test_every_solid_is_filled.py` | treated tapers, but it probes the *field*, not the declared box |

Every one pairs a taper with an untreated rim, or a treatment with a straight wall. **That is the
blind spot T130's own record describes** — *"what a list like this misses is a configuration, not a
shape"* — and T130 applied it to the field probe, where it added three treated `regular_prism`
rows, and not to the bounds lists. The lesson was in hand and used in one place out of four.

### The reach has a closed form, and the interesting part is which end it comes from

A fillet runs from the end face round to its tangent point on the wall, so it reaches its own
widest point **only at the wider end** — the end whose arc sweeps through the horizontal:

```
leans_away = vang < 0 if top else vang > 0
reach      = centre + amount            if leans_away
           = centre + amount·cos(vang)  otherwise
```

Dropping that distinction and always taking the tangent point makes the box **too small** on five
of the ten cases, which is the worse failure of the two: a box that does not contain its solid.
`rim_widest_radius` carries the rule, `_treated_maxr` applies it per end, and all three SDF bound
sites — `cylinder`, the `cyl`/`xcyl`/`ycyl`/`zcyl` axis builder, and `tube`'s outer wall — read it.

### Checked against the profile, not against a formula

`test_the_box_is_the_widest_ring_the_profile_reaches` compares the declared box to the largest
radial coordinate of the polygon the CSG backend revolves, over ten taper-and-treatment rows. The
bound and the geometry cannot drift together that way, since the profile *is* the solid in that
plane. All ten agree to **0.000000**, and the tolerance is one-sided because an arc's chords
inscribe it, so the profile reads a hair small at any finite facet count. A second test asserts the
premise separately — a 10-to-4 cone with a 2mm rounding reaches 9.311939, not 10 — so the pair
cannot pass by both sides being wrong together. Six treated-taper rows joined
`test_sdf_bounds_are_tight.py`, so the blind spot closes rather than this one case.


## T133 — The last three debt rows, and the six defects behind them ✅

**Requirement:** SPEC A-1 (a lower layer must not import a higher one), A-6, PAR-1, B-4, E-1, E-6.
**§12.2 item 22, concluded. `known_violations` 3 → 0.**

Three rows left in `spec/layers.toml`'s debt list, each with a stated reason for why the edge could
not close. **All three reasons were wrong, in three different ways** — which is the fourth
consecutive task in which a stated reason in that file has not survived being measured (T50, T52/T53,
T56, T58). The rows are gone and the file now says what each measurement found.

### `_helpers -> _native`: the reason answered a question nobody asked

The row said closing it meant building through the façade, which returns a wrapper rather than the
raw native handle every caller wants. That is true, and it assumes the coercion has to stay at L2.
**Measured, all four callers are at L3** — `shapes2d/base.py`, `shapes2d/ops.py` (twice) and
`miscellaneous.py` — so nothing at L2 was ever asking for it.

`as_native_2d` and `is_child_2d` moved to `pybosl2.shapes2d.base`, beside the `native("polygon")`
handle the coercion calls. **The edge closed with no rewrite at all.** Two pieces of prose had been
pointing at the right answer the whole time: `miscellaneous.py`'s docstring said
*"see `pybosl2.shapes2d._as_native_2d`, which this defers to"* while the function it named lived in
`_helpers`, and `ops.py`'s import block carried the comment *"Import base class and helper
functions from shapes2d.base"* above three imports from `_helpers`. **Stale prose is not only
wrong; it can be right about something nobody acted on.**

### `path3d -> _stroke3d`: the row described the one call that was correct

It named `Path3D.stroke`, which **already dispatched**: `get_backend().stroke(...)` whenever the
backend was not csg, and an import of the backend module only for the csg case — for which
`CsgBackend.stroke` declares the same method with the same signature, forwarding to the same
function. One line of dispatch instead of a branch, and the edge closed.

What the row did not name is `Path3D.dashed_stroke`, three methods below, which called
`dashed_stroke_3d` **unconditionally**. That function is `@builds_with("csg")`, so:

```python
with use_backend("sdf"):
    Path3D([...]).dashed_stroke(dashpat=[5, 2])  # -> CsgSolid, backend='csg'
```

A solid the other backend owns, from inside an `sdf` block, silently — while its own sibling one
screen above got it right. **A debt row is a place a reader looks for what is wrong with a module,
and this one pointed away from it.**

A dashed stroke is a dash table plus one ordinary stroke per dash, and only the stroke needs a
backend. The cutting is `dash_segments_3d` in `_helpers` now — plane-and-space arithmetic, the
`arc` finding from T50 over again — each dash goes through the dispatched `stroke`, and the
CSG-only duplicate in `_stroke3d` is deleted rather than kept and typed. The csg output is
unchanged: `test_drawing.py`'s cylinder and sphere counts pass untouched.

### `skin -> sdf`: in the right place for the wrong list

Its reason — a helical sweep has a closed-form distance field, and meshing one is B-5's lossy
conversion — **is a capability, not work nobody has got round to**, which is the exact distinction
T55 added `capability_edges` for. T55 moved three rows and left this one.

It is in `capability_edges` now with a test that pins the capability rather than the import:
under `use_backend("sdf")`, `Path2D.spiral_sweep` must be the backend's own field **to the last
bit**, measured over a 567-point lattice, with two controls — the grid can tell that helix from one
half a turn longer, and `to_sdf` refuses on a CSG solid outright, so **meshing is a one-way door**
and the import is the only route to the exactness. That last one is what makes it architecture:
without the edge the capability is not slower, it is gone.

### Six defects, one class, found by looking for the layering

| | under `use_backend("sdf")`, before |
|---|---|
| `Path3D.dashed_stroke` | `CsgSolid`, silently |
| `miscellaneous.extrude_from_to` | `CsgSolid`, silently |
| `miscellaneous.cylindrical_extrude` | `CsgSolid`, silently |
| `masking.rounding_edge_mask` | `CsgSolid`, silently |
| `miscellaneous.chain_hull` | `TypeError: Error during parsing hull. arguments must be solids or arrays` |
| `miscellaneous.minkowski_difference` | `Bosl2ValueError: bounds(): object has no native bounding box…` |

Six functions and four distinct ways of not saying it. Two of the three ways are ones this campaign
has already named: the raw native exception no `except Bosl2Error` can catch (T51) and the true
sentence about the wrong thing, three frames from the call (T53, T57).

**Two of them were duplicating an operation both backends already had.** `chain_hull` reached
`pythonscad.hull` while every solid has a `hull` method that works on either backend, and
`minkowski_difference` failed inside `_native_bounds` while the active backend's solid has the
operation of its own. T53's finding, again: *the same feature turned out to be written twice*, and
one of the copies was CSG-only.

**And `masking.rounding_edge_mask` is the one worth reading twice.** It sits in the module whose
own layering row says *"a mask cutter is built by whichever backend is active"*, three lines above
`chamfer_edge_mask`, whose docstring records this precise lesson:

> It is built as a turned prism rather than an extruded diamond polygon so that it works on either
> backend — `polygon().linear_extrude()` is a CSG-only construction, and this cutter is what
> `cubetruss` and `tripod_mounts` chamfer with, so it was the thing keeping them CSG-only.

Its sibling was still `_opolygon(cross).linear_extrude(...)` wrapped in `Bosl2Solid` by hand. **The
lesson was written down, next door, in the same file.** It builds through the façade now, and a
*tapered* cutter — which needs `linear_extrude(scale=)`, an argument the SDF extruder does not have
— refuses under its own name instead of reaching the extruder and raising a bare `TypeError` about
a keyword. `SdfShape2D.linear_extrude` declares `scale`, `twist` and `slices` for the same reason
`cyl` declares `teardrop` (B-9): a refusal should name what the caller wrote. That is T51's
`convexity` fix with the sign reversed — `convexity` is a renderer hint a field may ignore, and a
taper is a different surface, so one is accepted and ignored and the others are refused.

`SdfShape.minkowski_difference` was broken on its own account: it read
`self.to_csg().minkowski_difference(*diffs, size=size)`, **converting the receiver and leaving the
diffs as SDF shapes**, so the CSG implementation got a `PyShape` where it wanted a native solid and
raised `TypeError: invalid argument left to operator`. A conversion applied to one operand and not
the other is the shape of defect T58 found in `debug_bezier_patches`. It is a negative offset now,
which is what eroding a solid by a ball is — exact for the sphere it is almost always called with,
and measurably better than the CSG answer it used to borrow: a 20mm cube eroded by a 3mm sphere
reads 14.0 × 14.0 × 14.0, against the mesh's 14.0 × 14.2937 × 14.2937.

### The check that was missing, and the blind spot it has

Five of these had been found before, one per task, each by accident while looking at something else
(T50, T51, T53, T58, and now six at once). `tests/test_neutral_geometry_is_not_gated.py` checks the
**marked** functions — that nothing refuses for no reason — and **the converse had no check at
all**: a function that builds CSG whatever the backend and declares nothing. So five sat in the
code simultaneously, two of them in the module whose layering row claims the opposite.

`tests/test_a_neutral_call_does_not_hand_back_csg.py` asks it both ways, because neither way is
enough on its own:

* **statically**, every public callable returning a backend-owned solid that reaches native CSG —
  as an import, or as a call to a module-level native alias, or through a `@builds_with` helper —
  must say which backend it builds for. Seven entries of residue, all inside the CSG backend's own
  code, each with its reason, ratcheted and checked for staleness.
* **dynamically**, each of the six is called on both backends and the result is looked at: an
  sdf-backed solid, or a refusal naming the call. Never a `CsgSolid`.

The static half's blind spot is stated in the file rather than hidden: it sees a native reach
written as an import or an alias call, and not one arriving through a helper in another module —
which is why it misses `extrude_from_to`, whose only reach is
`_as_native_2d(profile).linear_extrude(...)`. **A scan that cannot say what it misses is worse than
one that can**, and the dynamic half is there because this one can.

Run against `main` before the fix: **7 failures** — all six calls, plus the static ratchet on four
of them. Three controls: the scan must see a planted violation in both spellings, must leave a
`@backend_only` function alone, and the dynamic half must be able to tell a foreign solid from a
native one.

### What is left on the layering

`known_violations` is **empty**, from 16 when this was first measured. Four were never debt
(typing-only), two closed by moving code to the layer it belonged in, one by dispatching through a
protocol door that already existed, one by deleting a hand-written wrap, three were counted twice,
one was already sanctioned by a check it had never been put to, and **four are capability edges**
with tests holding them in place. The ratchet reads 0, and a new upward runtime import now fails
the parametrised check with no list left to be added to.

Recorded here rather than guessed, and **closed by [T135](#t135--the-six-the-scan-was-told-to-skip)**:
`SdfSolid`'s `to_csg()`-based methods — `repair`, `oversample`, `separate`, `wrap`, `pull`,
`partition` — all returned a `CsgSolid` from inside `use_backend("sdf")`. Each said *"via CSG
conversion"* in its docstring, which is a declaration of sorts, and each was typed `-> PyShape`,
which is not. The new scan could not see them because they are in `pybosl2/sdf/`, which it skips.
`minkowski`'s half-of-the-bounding-diagonal radius was a second item: it read 1.73r for a sphere of
radius r, where the inscribed ball this task used for `minkowski_difference` reads exactly r.


## T134 — A cone was published as not watertight ✅

**Requirement:** SPEC S-55 (an unwatertight mesh is a bug the caller wants to hear about), DOC-1.

Two things were sitting in the open from earlier in this wave: `docs/specs/bottlecaps.rst` was
stale in the repository, and regenerating it flipped `pco1810_neck` to `"wt": false` **while
`part.vnf().is_watertight()` said `True` for the same part**. Two checks implementing the same
rule — every undirected edge shared by exactly two faces — disagreeing about one solid.

### Both were right about what they were given

`VNF.is_watertight()` reads `faces`, which are vertex **indices**, so it measures the mesh *this
library built*. `stl_metrics()` reads an STL, which is a triangle soup with no indices in it, so it
re-identifies shared vertices by position and measures *what the renderer tessellated that mesh
into*. **Two meshes, not two rules** — which is why no amount of reading the two implementations
side by side explained it. They are the same eight lines.

### The renderer's mesh has slivers in it, and the count could not survive one

Rendering the neck fresh gave 4038 triangles with **8 edges carrying four incident faces each**. An
edge with four faces looks like a non-manifold seam, and the eight of them sat in one plane at
z = 24.300 — which is exactly `support_h + neck_h - lip_h = 21 + 5 - 1.7`, the plane the thread's
`bottom_half()` cut lands in once it is raised. A plausible story about a CSG union touching along
a coplanar face, and wrong.

The mesh has **8 degenerate triangles**: two of the three vertices the same point. One of them is

```
(-1.3103, 12.4663, 24.3000)  (0.0000, 12.4663, 24.3000)  (0.0000, 12.4663, 24.3000)
```

A triangle like that covers no area and bounds nothing, and **its three edges are one edge listed
twice** — a side the mesh's two real faces already share. So the count goes from 2 to 4, and the
solid reads open. Dropping the eight slivers leaves 6045 edges, every one shared exactly twice.

**Rounding was the first suspect and the measurement cleared it.** `stl_metrics` fuses vertices by
`np.round(tris, 4)`, and rounding is a grid rather than a tolerance — two points a hair apart land
in different cells if they straddle a boundary. But the eight bad edges are stable at 3, 4, 5, 6
and 7 decimals, which no rounding artifact would be.

### It was never about the bottle

Run over the 93 meshes the spec pages ship:

| part | triangles | degenerate | edges miscounted | watertight |
|---|---|---|---|---|
| `cone(radius1=10, radius2=3, chamfer=1)` | 360 | **120** | 63 | False → **True** |
| `cylinder(radius=10, chamfer=2)` | 360 | **120** | 63 | False → **True** |
| `ball_bearing("r8")` | 2978 | 12 | 8 | False → **True** |
| `pco1810_neck()` | 4038 | 8 | 8 | False → **True** |

**A chamfered cylinder had been published as not watertight for as long as this function has
existed**, and so had a chamfered cone — a third of each one's triangles are slivers, from the fan
the chamfered rim is tessellated as. The plain cylinder beside them on the same page has none, so
it is the chamfer that produces them, not a cone's apex, which was the first guess.
Three of the seven `wt: false` entries in the metrics cache were this; the `wiring` ones are
genuinely open, and `shapes2d-squircle` has one real bad edge left after the slivers are dropped,
which is recorded rather than chased.

The fix is three lines: skip a triangle whose three vertices are not three distinct points.
`tests/test_the_watertight_measurement_is_sound.py` holds it with a tetrahedron — the smallest
closed manifold — plus one sliver laid on an existing edge, and three controls: an open mesh must
still read open, a mesh of nothing but slivers must not read closed, and the two cone meshes in the
cache must really carry the 120 slivers the table claims.

**The disagreement was the useful part.** `pco1810_neck`'s eight slivers are nothing — the
part was always watertight — but they were the only reason anybody looked, and 63 miscounted edges
on a cone were sitting behind them. A check whose two spellings agree is not evidence that either
is right; one that disagrees is evidence that something is worth reading.


## T135 — The six the scan was told to skip ✅

**Requirement:** SPEC A-6 (a call must not hand back a solid the other backend owns), B-5 (no
silent lossy conversion), B-9 (a render hint may be ignored; a geometry argument may not), A-10
(reach the façade, not a backend), E-1/E-6 (refuse under the caller's own name), PAR-1.

T133 closed `known_violations` to zero, added a scan for the defect class behind it, and recorded
what the scan could not see: `SdfSolid`'s six `to_csg()`-based methods. The scan skips
`pybosl2/sdf/` on the reasoning that reaching a native handle *inside* a backend module is that
module's job. True of a native handle; not true of the return value.

Measured in the real PythonSCAD app, inside `use_backend("sdf")`:

| call | returned |
|---|---|
| `block.repair()` | `CsgSolid` |
| `block.oversample(2)` | `CsgSolid` |
| `block.separate()` | `[CsgSolid]` |
| `block.wrap(20)` | `CsgSolid` |
| `block.pull([0,0,1], 2)` | `CsgSolid` |
| `block.partition()` | `(CsgSolid, CsgSolid)` |

Six for six. Each said *"via CSG conversion"* in its docstring, which tells a reader and not a
caller: what came back would not combine with the fields around it, and the failure surfaced as
`TypeError: invalid argument left to operator` from inside PythonSCAD, naming nothing the caller
had written.

### Four of the six never needed a mesh

The reason given for meshing was *"this operation needs mesh topology"*. Asked of each method
separately, it held twice.

- **`repair()`** heals mesh topology — gaps, non-manifold edges, flipped winding. A field has none
  to heal: the surface is wherever `f(p) == 0` and every query point is unambiguously in or out. It
  returns `self`, which is the answer `render()` three methods away had been giving all along, with
  the same sentence as its reason.
- **`oversample(sides)`** splits every triangle *sides*-fold. A field has no triangles until it is
  meshed and how finely is set then, so the count is a render hint and B-9 is explicit that a hint
  may be accepted and ignored. It returns `self`. Meshing made this the one call where asking for a
  **smoother** result silently coarsened everything after it.
- **`partition()`** is the interesting one. A split is two intersections with a cut mask and a
  translate — all of it on the shared contract. The only CSG-only part was the mask, and that was
  not even a capability: `_partition_mask_shape` imported `pythonscad.polygon` and
  `pythonscad.square` directly, while the cut path it fills is neutral arithmetic that already
  returns a `Path2D`. Built through the 2-D façade instead, every step is declared on both
  backends, so the mask for a field is a field. The split itself moved to
  `partitions.partition_solid`, which both `Partitionable.partition` and `SdfSolid.partition` now
  call: one implementation, not two.
- **`minkowski()`** was the second item T133 recorded. Dilating by a ball of radius *r* on a
  distance field is exactly `f(p) - r`, and it read the radius as half the bounding box's
  **diagonal** — the circumscribed ball, 1.73r for a sphere of radius r. So a 4 mm cube dilated by
  a 2 mm ball came out 10.93 across where the answer is 8, and the two directions disagreed with
  each other, because `minkowski_difference` has used the inscribed ball since T133. Eroding and
  re-dilating one solid by one sphere did not return the solid. Both read the inscribed ball now,
  and in the app a 60×60×20 block dilated by a radius-2 sphere measures exactly 64×64×24.

`separate()`, `wrap()` and `pull()` are the ones where the reason holds. Connectivity is a question
about shared edges; the native bend and stretch move vertices. All three refuse by name now, with
the `.to_csg()` route in the message — the door `__getattr__` has offered for every other mesh
operation all along, and which these six were quietly taking on the caller's behalf.

`wrap` and `pull` both *have* closed forms in principle — a cylindrical domain warp and an axis
clamp. Neither is written, because neither convention has been measured against the app, and
implementing one from the name would be a different solid wearing it. Recorded, not guessed.

### The mask was on the wrong backend, in both directions

Building the mask through the façade surfaced a second thing: the façade follows the *ambient*
backend, and `partition` is a method on a solid. `sdf.shapes3d.cuboid([20,20,10]).partition()` —
a solid built straight from a backend module, so the ambient backend is still `csg` — put an SDF
receiver against a CSG mask and `&` refused it. The same hazard had been latent on the CSG side,
where a `CsgSolid` held across a `use_backend("sdf")` boundary would have got an SDF mask. The mask
is built inside `use_backend(solid.backend)` now: a method asked about a solid builds on *that*
solid's backend.

### The tests were holding the defect in place

`tests/test_sdf_shapes3d.py::TestPassthroughMethods` had four lines reading `assert
repaired.backend == "csg"` — and the same for `wrap`, `pull` and `oversample`. The defect was not
unmeasured. It was **asserted**, from inside the SDF backend, under names like
`test_repair_delegates_to_csg`. A test holds a bug as firmly as it holds a feature, and the way to
tell which is to ask what the line claims about the contract: `backend == "csg"` inside
`use_backend("sdf")` claims that handing a caller the other backend's solid is this method's job.

Two more stale records went with them. `test_partition_returns_two_parts` and
`test_minkowski_difference_delegates` each carried a `needs_csg_operable_mesh` skip —
*"no libfive: a meshed SDF solid cannot enter the CSG operators"* — which
`tests/test_delegating_backends_accept_what_they_forward.py` was built around, because that
sentence is what would have prevented T79's wrong conclusion about `cutsize` and `cutpath`. The
marker was right about the environment and nobody asked the next question: **why was a field being
meshed to split it?** T133 removed the meshing from `minkowski_difference`; this removes it from
`partition`; nothing in that file meshes now, so the marker is gone. The lesson stays where it is
acted on, and the test that recorded the skip now holds the pair together instead — a `to_csg()`
back in the method would make the skip necessary again, and a skip without one would be recording
something that is not happening.

### The check, and what it costs

`tests/test_the_sdf_backend_does_not_hand_back_csg.py`, two halves like T133's and for the same
reason:

* **A dynamic sweep with no list of suspects.** It enumerates `SdfSolid`'s own methods — 53 of
  them — calls each inside `use_backend("sdf")`, and requires every returned shape, including each
  element of a returned list or tuple, to report `backend == "sdf"`, or a refusal naming the call.
  `UNSWEPT` holds the nine that return something other than geometry, each with its reason, and
  `ARGUMENTS` fills in the signatures that need a value. It depends on nobody having guessed which
  method is suspect, which is the whole point: five instances of this class were found one per
  task, each by accident.
* **A static ratchet on who crosses at all.** Any function in `pybosl2/sdf/` that calls `to_csg()`
  must be listed in `CROSSES_AND_RETURNS` with the reason its result comes back as a field. One
  entry survives: `SdfShape2D.hull`, which goes out through the 3-D hull's `projection` and returns
  a `polygon2d`. It catches what the sweep cannot reach — a module-level function, or a method
  whose arguments nobody filled in.

Run against `main`: **7 failures** — all six methods through the sweep, plus the static ratchet.
Three controls: the sweep must see a planted CSG solid and must not cry wolf on an SDF one, and the
static scan must see a planted crossing while leaving a function that never meshes alone. The
static scan strips docstrings before reading a body, which is the overmatch T133's first scan made
(82 hits, because `ast.unparse` carries the prose along with the code).

The `partitions -> flat` edge this adds is a `facade_bridges` row, not debt: the section's own
check — is the target a façade module? — passes, and a cutter built by whichever backend is active
is what A-10 asks for. It is the fourth row there, beside the two `masking` ones that say the same
thing about mask cutters.

### Measured

Both backends, `cuboid([60, 60, 20]).partition(spread=15, cutpath="dovetail")` in the real app:

| | pieces | piece bounds | piece centre | triangles | watertight |
|---|---|---|---|---|---|
| csg | `CsgSolid` ×2 | 60 × 35 × 20 | (0, 20, 0) | 60 | True |
| sdf | `SdfSolid` ×2 | 60 × 35 × 20 | (0, 20, 0) | 75264 | True |

Same box, same place, each backend's own representation — the triangle counts are what a polyhedral
cut and a meshed field respectively produce, and both close.


## T136 — A bound that over-claimed after a turn ✅

**Requirement:** SPEC S-2b (every shape reports its bounds, and the bound is measured against the
field), PAR-5 (the two backends agree about the same solid), S-46a/PAR-1 (T14's last recorded
open item).

T14 left one thing recorded and unclosed, and the record named the fix:

> **Open: a rotated non-box shape reports a conservative SDF box.** `TrussFoot` and `TrussJoiner`
> turn their octagonal plugs half a facet [...] The octagonal prism comes out 31.36 across where
> CSG measures 22.17. [...] Closing it properly means carrying the profile outline on the shape,
> the way `cuboid_size` is carried, so a rotation can recompute the box from the outline rather
> than from the box.

### What `rotate` had to work from

One thing: the old box's eight corners, transformed. That is exact for a shape that fills its box
and loose for one that does not, and it is the fifth time this file has recorded a bound written
beside a field rather than measured from it (T40, T43, T44, T48, T49, T132).

Measured on the SDF backend:

| shape | reported | exact | over |
|---|---|---|---|
| octagonal prism, turned half a facet | 28.97 | 20.48 | 41% |
| hexagonal prism, turned half a facet | 25.98 × 25.00 | 17.32 × 20.00 | 50% |
| cylinder off its own axis, spun 30° | 16.39 | 12.00 | 37% |
| sheared cylinder, spun 45° | 31.11 | 26.14 | 19% |
| 2-D pentagon, turned off its step | 2.25 loose | — | — |
| 2-D five-pointed star, turned off its step | 4.50 loose | — | — |

The last two are from `tests/test_sdf_bounds_are_tight_2d.py`'s `CONSERVATIVE` table, whose stated
reason was that such a box *"cannot be tightened from the box alone"*. True, and the wrong thing to
reason from — **a constructor knows more than its box**.

### The device

`Hull`, and its 2-D twin `Hull2D`: a `(points, radius)` pair claiming the solid lies inside the
convex hull of *points* grown by a ball of *radius*. `rotate` transforms the points, boxes them,
and keeps whichever of that and the rotated corner box is tighter **on each axis** — both contain
the solid, so their intersection does.

Why the points are the right thing for a prism is one line of mathematics: **the maximum of a
linear function over a polygon is attained at a vertex.** So the outline's own points are the exact
extreme set in every direction, under any rotation, and whether the outline is convex or not — a
reflex vertex only ever loses the maximum. `polygon_prism` and `tapered_polygon_prism` claim them,
which covers `regular_prism` and so the truss plugs; `polygon2d` claims them, which covers
`regular_ngon2d`, `star2d`, `trapezoid2d` and `supershape2d`.

The radius is for the shapes with no finite extreme set. A circle **is** a point grown by a disc. A
uniformly rounded rectangle is exactly the inset rectangle grown by the rounding. A cylinder is its
axis segment grown by its widest radius — which over-reports the *height* by that radius and costs
nothing, because the corner box is still computed and wins on that axis.

### Two claims deliberately not made

* **A rectangle rounded by different radii per corner.** Insetting by the largest and growing by it
  again cuts inside a corner rounded by less, and a corner rounded by *nothing* is a vertex lying
  outside that region altogether. There is no single `(points, radius)` that bounds it tightly, so
  it falls back to the four plain corners — safe, and loose after a turn. It is the one entry left
  in `CONSERVATIVE`, at 1.30, and it is a case this task **added** by looking: its reason is a
  proof rather than an absence of one.
* **A flared prism rim.** A flare adds material outside the outline, so the outline no longer bounds
  the solid, and the ball is no use because the flare grows the walls and not the ends.

### The claim is the dangerous half

The asymmetry is the whole design. A claim that is too **generous** costs nothing: it never wins
the per-axis comparison. A claim that is too **small** wins, and `mn`/`mx` is the SDF mesher's
domain — so the solid is clipped, silently, in the shape rather than in a number.

So `tests/test_the_hull_claim_is_sound.py` measures the claim and not only its consequences:

* **The support function.** `conv(P) + ball(r)` contains a solid exactly when the solid reaches no
  further than the hull in every direction, so directions are sampled directly — 17 of them in 3-D
  over 12 constructors, 7 in 2-D over 9. The solid's own reach comes from a grid inside its box,
  which makes it a lower bound and the check necessary rather than sufficient.
* **The consequence, over eight turns each.** Build, turn, and look for field outside the box that
  turn reports. This one errs the safe way: it samples *outside* the box, so a miss between
  samples excuses nothing.
* **A staleness guard**, because a constructor quietly dropping its claim would make all of the
  above vacuous: every entry in `CLAIMANTS` must actually carry a hull.

Controls: a prism's hull shrunk by 20% must fail both the support check and the turn check, and the
honest one must pass the same probe — otherwise the planted failure is the probe and not the claim.
**The control's first version shrank by 10% and read exactly equal rather than failing**: at 21
samples the second-highest grid line on that prism's box sits at 0.9 of its half-width, so the
sampled solid and the shrunken claim landed on the same number to the digit. A control that
*just barely* fires is not evidence that a check works.

Run against `main`: **60 failures** — 16 in the two bounds files (the six new 3-D turn fixtures,
the two formerly-licensed cylinders, and eight 2-D cases) and 44 in the new file.

### What closed

| record | was | now |
|---|---|---|
| `test_sdf_bounds_are_tight.py::LOOSE_ON_PURPOSE` | 2 | **0** |
| `test_sdf_bounds_are_tight_2d.py::CONSERVATIVE` | 5 | **1** (a new case, with a proof) |
| `test_part_show.py::CONSERVATIVE_SDF_BOUNDS` | 2 | **0** |
| `TrussFoot` | csg 33.2 × 24.0 × 6.99, sdf 31.36 across | **both 33.2 × 24.0 × 6.99** |
| `TrussJoiner` | the same disagreement | **both 33.2 × 54.0 × 19.59** |

The two truss parts are held to 0.01 now rather than to the 0.5 the general parity test allows,
because a faceting tolerance would hide a 9mm disagreement — which is how this one survived.

`cyl` crossed the 50-line budget on the way, so its box arithmetic and its hull claim came out as
`_cyl_box` and `_cyl_hull` rather than the budget going up (PLAN S-2). The per-file count is back
to 7 and the total to 87.

### Still open on T14

*Superseded by T142, which closed seven of these eleven. Left here as written, because what it
says is the thing that turned out to be wrong.*

The 13 parts that need a **non-convex mesh** on the SDF backend — `BevelGear`, `Rail`,
`ThinningWall`, `WireBundle`, `Worm`, `WormGear`, both Manfrotto plates, and the four threaded
fasteners that build their thread as a VNF grid. That one is bounded by mathematics rather than
effort: an arbitrary non-convex mesh has no closed-form distance field, and answering it means a
different engine (a BVH over triangles), not a different formula.

Three things in that paragraph were not true. The count was 11 parts, not 13 (one of the
"Manfrotto plates" is an alias of the other, the double-count this very task had already found
once). "Non-convex mesh" described how each part *spelled* its geometry, not what its geometry is —
a worm is a twisted prism and a threaded rod is a helical sweep, both of which have exact fields.
And nothing needed a BVH: see T142.


## T137 — The second door nobody watched ✅

**§12.2 item 9, reopened and closed. A-6, B-5, PAR-3, E-6, PLAN B-P4.** Four shape classes answer
an attribute miss. Three answered it the same way. The fourth meshed.

```python
# pybosl2/sdf/shapes2d.py, SdfShape2D.__getattr__ -- the whole body
return getattr(self.extrude(0.01).mesh(), name)
```

Measured in the real PythonSCAD app, from inside `use_backend("sdf")`:

| asked | before | after |
|---|---|---|
| `circle2d(5).projection()` | `openscad.PyOpenSCAD` | refuses, naming `projection` |
| `circle2d(5).repair` | `builtin_function_or_method` | refuses, naming `repair` |
| `circle2d(5).render` | `builtin_function_or_method` | refuses, naming `render` |
| `circle2d(5).geometry` | `AttributeError: 'openscad.PyOpenSCAD' object has no attribute 'geometry'` | refuses, naming `geometry` |
| `copy.copy(circle2d(5))` | `RecursionError` | a copy |

`projection` is in `CSG_ONLY_FEATURES`. So the first line is PLAN B-P4's third case — *listed as
exclusive and works anyway, so the refusal never fires* — which is what SPEC §12.2 item 9 says
`projection` itself did until T4 and `fill` did until T34. It was still true of the 2-D class, of
`projection`, in the place the row had already been twice.

The `RecursionError` is the same guard, from the other end: `copy.copy` asks for `__copy__`, the
fallback extruded and meshed to answer, and the lookup re-entered. `SdfSolid.__getattr__` has
returned `AttributeError` for a leading underscore since T3, and `BaseShape.__getattr__` says in
a comment why it must — asking a frep handle for an unknown attribute *segfaults* PythonSCAD.

### Why nothing caught it

Five tests in the suite guard this fallback — the table at the end lists them. Two of them could
have caught *this*, and each held half the answer, both halves about a *list*.

* **`tests/test_backend_parity.py`** already walks both SDF classes: T34 extended it for exactly
  this reason, because `fill` is a 2-D operation and walking only the solid is how it stayed
  broken. But the walk skips a feature that is not statically declared, with the comment
  *"reached through `__getattr__`, which refuses for anything unlisted"* — true of `SdfSolid`,
  false of the class the walk had just been extended to. **An exemption carried across to a class
  that does not satisfy its justification is worth less than no exemption**, because it reads as
  checked. It probes through the fallback now, and records whether the answer came from a
  declaration or from there.
* **`tests/test_the_sdf_backend_does_not_hand_back_csg.py`** (T135) says in its own docstring that
  "`to_csg()` is the one declared door across the boundary". It is not. `mesh()` returns the
  `frep()` handle, which is a CSG solid in all but name, and that is the door the fallback used.
  The static half watches both now — five crossings were already honest and say so — and the
  dynamic half walks `SdfShape2D` as well, which is the T34 gap appearing a second time in a
  newer file.

### The fallback has a contract now, and it is the same for all four

`tests/test_an_attribute_miss_is_not_a_conversion.py` asks the four classes the same four
questions — a private name misses plainly, an unknown public name refuses or misses *naming
itself*, `getattr(shape, name, default)` reaches the default, `copy.copy` survives, and a feature
the other backend owns refuses however it is reached. The class list is derived from the source,
not maintained: a new `__getattr__` anywhere in `pybosl2` either joins the table or fails the
staleness test. That is the part worth keeping — the defect survived three tasks that circled it
because the class that had it was never on anybody's list.

The control is the real method with its real body put back by `monkeypatch`, not a stand-in.

### What it cost

**Nothing.** The whole suite passes with the fallback refusing every miss: 9099 passed, 46
skipped, 10 xfailed — identical to T136's figures, measured before a single new test was written.
In 9099 tests nothing had ever wanted the thin extrusion, which is the measurement and not a
footnote. With the new checks the suite stands at 9154. `docs/design/sdf-csg-compatibility.md` had already recorded
"the attribute fallback no longer meshes silently" under *Closed since this note was written*,
naming `SdfSolid`; the sentence was true of the thing it named and read as the whole fallback.

Run against `main`: **6 failures** across four files — the `RecursionError` twice (once as
`copy.copy`, once as the private-name probe), `projection` answering, the undeclared `mesh()`
crossing, the parity walk's `projection (reached through __getattr__)`, and the capability probe
raising `RuntimeError` with no mesher.

**The dynamic 2-D sweep is not among them, and that is worth saying.** Adding `SdfShape2D` to
T135's sweep closes a real gap — the T34 gap, in a newer file — but it could not have found *this*
defect: a fallback is not a method, so a walk over `vars(cls)` never reaches it, and `projection`
is not a member of either SDF class to be walked. What finds it is the static scan, once it
watches the second door, and the parity walk, once its exemption is checked rather than asserted.
A check added in the same change as a fix is not automatically the check that would have caught it.

### The worst form of it, and the fixture that was already there

`getattr(shape, "nope", default)` happened to work before the fix, because the mesh's own
`AttributeError` propagated and carried the name. On a machine with **no mesher** it did not: the
probe raised out of the `getattr` itself. That is the exact failure `tests/test_no_mesher.py` was
written for — *"nothing routine may depend on a mesher being available"* — and it has a
`no_mesher` fixture at the top that makes meshing fail the way a machine without libfive does.
Its probe asked the solid. One class over, with the fixture already in the file:

```
FAILED test_no_mesher.py::test_capability_probes_answer_on_the_2d_shape_too
  RuntimeError: no mesher on this machine (simulated: libfive is absent)
```

### Five guards

The fallback was not unguarded. It was guarded five times, and the guards had agreed among
themselves which class to look at:

| guard | asks |
|---|---|
| `test_backend_parity.py::test_every_csg_only_feature_refuses_on_the_sdf_shape` | both classes, skipping any name not declared |
| `test_backend_parity.py::test_a_private_name_is_answered_without_meshing` | the solid |
| `test_error_contract.py::test_hasattr_on_an_unknown_name_answers_rather_than_raising` | the solid |
| `test_no_mesher.py::test_capability_probes_answer_without_meshing` | the solid |
| `test_the_sdf_backend_does_not_hand_back_csg.py` (all of it) | the solid, through one of two doors |

The first one had already been taught to walk both and stepped over the name anyway. Three of the
others have a 2-D twin beside them now, and T135's scan walks both classes through both doors; the
fourth, in `test_error_contract.py`, says in its docstring which of the four classes it asks and
points at the general check rather than growing a twin. That general question — *do the four
fallbacks answer a miss the same way?* — has a file of its own, with the class list read out of
the source.

Also removed: the dunder guard in `SdfSolid.__getattr__`, which could not fire. The line above it
returns for every name starting with an underscore, which every dunder does.

### Found and not fixed

Handing a 2-D **SDF** shape to the **CSG** `hull()` fails with `TypeError: Error during parsing
hull. arguments must be solids or arrays.` from inside PythonSCAD — naming neither operand nor the
conversion that would resolve it (SPEC E-3). Measured identical before and after this change, so
it is pre-existing and not a consequence: `as_native_2d` already returned the SDF shape unchanged
on `main`, because the mesh's own `AttributeError` propagated and `getattr(obj, "geometry", None)`
swallowed it. `check_operand_backend` guards the operators and the coercion helpers do not consult
it. Recorded rather than chased, because it is a different requirement from the ones above.


## T138 — The other way to mix ✅

**SPEC C-1 / E-1 / E-3 / A-6 / PAR-1. Not a §12.2 item — a correction to an `enforced` claim.
29 of 38 measured cases reporting dishonestly → 0.**

Two of the 38 still build, and are meant to (`VNF.from_solid` either way); two refuse through the
operand form rather than by name, which satisfies E-3 and is noted under *Found and not fixed*.

T137's record ended with one line under *Found and not fixed*: handing a 2-D SDF shape to the CSG
`hull()` failed with `TypeError: Error during parsing hull. arguments must be solids or arrays`,
naming neither operand nor the conversion. That turned out to be one of **29**.

SPEC E-3 says *"cross-backend mixing names both operands and the conversion that resolves it"*, and
it was marked `enforced`. The test behind it, `tests/test_backend_crossbackend.py`, walks the three
boolean operators — and `check_operand_backend`, the guard it exercises, was called by exactly
those and `minkowski`. **An argument is the other way to mix, and nothing walked it.**

### What 38 cases measured, in the real app

Every operand built under an explicit backend *outside* the probed call, with libfive present:

| what happened | how many | example |
|---|---|---|
| raw `TypeError`/`AttributeError` | **16** | `Error during parsing hull. arguments must be solids or arrays`; `float() argument must be a string or a real number, not 'CsgSolid'`; `'openscad.PyOpenSCAD' object has no attribute '_sdf_fn'` |
| catchable, but named the wrong thing | **8** | `every argument must be a PyShape, got ['CsgSolid']` — an internal class; `bounds(): object has no native bounding box` — an inner call, three frames from `attach` |
| built a wrong answer in silence | **3** | `sdf.minkowski(csg)`, `sdf.minkowski_difference(csg)`, `sdf_2d.union([csg_2d])` |
| returned, then failed at **render** time | **2** | `position`, `edge_mask` → `TypeError: invalid argument left to operator` inside `_realize_node` |
| refused correctly | 7 | the three free-function booleans, `csg.minkowski`, `sdf.attach`, `masking.edge_mask`, `roof` |
| a legitimate crossing | 2 | `VNF.from_solid` either way — a VNF is neutral geometry and meshing a field is the sanctioned direction (B-5) |

None of the first 16 is a `Bosl2Error`, so the documented `except Bosl2Error` could not catch one
of them (SPEC E-6).

### The three that were worse than an error

**`SdfSolid.minkowski` reads only `other.bounds()`** — which a `CsgSolid` answers perfectly well.
So it dilated the field by the *foreign* solid's inscribed ball and returned an `SdfSolid` that
measured correctly and was wrong. `BaseShape.minkowski` calls `_check_operand`; this overrides it,
and **overriding a method quietly drops the guard inside it.**

**`SdfSolid.minkowski_difference` is the same method with the sign flipped**, reading
`diff.bounds()` and nothing else, so it eroded by the foreign solid's ball just as silently. Two
instances of one mistake, three methods apart, and the second was only found by asking whether the
first had a sibling — the sort of thing a table of measured cases finds and a list of suspects
does not.

**`SdfShape2D.union` is a `staticmethod`**, so there is no receiver to read a backend from. With
one element the pairwise fold has nothing to fold and returns its argument, so
`sdf_2d.union([csg_2d])` handed back **the CSG shape** — a result on a backend the receiver did not
own (SPEC A-6), from a call that raised nothing. The fix is not "take the first shape's backend":
the method lives on `SdfShape2D` and is typed `list[PyShape2D]`, so the backend is the class's own.

### The two that deferred the failure past the call

`position`/`align`/`attach` and `edge_mask` do not combine the child or cutter — they stash it in
`attachments` and let `realize()` do it later. So a foreign one was **accepted**, the call returned
a solid that answered `bounds()` correctly, and the error surfaced in `show()`:

```
File "pybosl2/_shape.py", line 597, in _realize_node
    final_geom = keep_geom - remove_geom
TypeError: invalid argument left to operator
```

A frame the caller never wrote, after the build had apparently succeeded. Measured by rendering:

| the same 20×20×10 box | triangles |
|---|---|
| alone | 12 |
| `edge_mask(mask=csg_cyl)` | 92 |
| `edge_mask(mask=sdf_cyl)` | **nothing exported at all** |

### The fix: the argument form of the guard

`require_same_backend(call, backend, *operands)` sits beside `check_operand_backend` in
`_backend.py` and differs from it in two ways that matter. It takes **the call's own name**, so the
refusal reads `hull(): cannot take a 'sdf'-backend shape here …` rather than naming an inner frame
(SPEC E-1). And it names **the conversion that exists in that direction**: SDF→CSG is an exact
mesh, CSG→SDF is lossy and deliberately absent (B-5), so pointing at a `to_sdf()` that raises would
be worse than saying to rebuild inside `use_backend("sdf")`. The test asserts `to_sdf` is *not* in
the message.

`CrossBackendError` keeps its original wording byte-for-byte when no call is given, because
`pybosl2/beziers.py`, `tests/test_neutral_geometry_is_not_gated.py` and `spec/spec.md.in` all quote
that sentence as history.

**The structural choke point is the native-passthrough door.** `BaseShape.__getattr__` hands
unknown-but-whitelisted names to the native handle, forwarding arguments untouched — so every
passthrough that takes a shape was a route out, not just the ones in the table. Checking there
covers the class rather than one name at a time, which is the same lesson T137 learned about the
attribute fallback: a door needs a contract, not a list of the people who have walked through it.

### A second defect, found by the control rather than the fix

The same-backend half of the ratchet — *does this call still build when both shapes share a
backend?* — failed on `csg-union-method`. On `main`, with no mixing involved:

```
a.union(b)           -> !! TypeError: Error during parsing union. arguments must be solids or arrays.
a.intersection(b)    -> !! TypeError: Error during parsing intersection. arguments must be solids or arrays.
a.difference(b)      -> !! TypeError: Error during parsing difference. arguments must be solids or arrays.
solid.union(a, b)    -> CsgSolid
a | b                -> CsgSolid
```

**All three of `CsgSolid.union`, `.intersection` and `.difference` never worked, with any
argument** — the three names `_NATIVE_PASSTHROUGH` carries for them. The passthrough wrapped the
result on the way out and never unwrapped the arguments on the way in, so the native layer got a
Python wrapper it does not know. `SdfSolid` has real `union`/`intersection`/`difference` methods,
so this was a parity gap too (SPEC PAR-1) — and no parity walk could see it: a walk over
`vars(cls)` cannot reach a name the class does not define, and a walk that calls the no-argument
form never passes one. Both halves are symmetric now, including the `union([a, b])` list form the
native layer documents and the SDF side already accepted.

The third one is worth noting on its own: I wrote the first version of this paragraph saying
*"union and intersection"*, because those are the two the table happened to exercise, and then
checked `difference` on `main` rather than leaving it inferred. It was broken too.

**This is the control earning its place.** The fix and the first half of the table would have
passed without it; the question "and does the honest case still work?" is what found a broken
method that had been broken the whole time.

### Why nothing caught any of it

| guard | why it was blind |
|---|---|
| `tests/test_backend_crossbackend.py` | walks `__or__`/`__and__`/`__sub__`. Its own docstring says "Boolean ops require operands to share a backend" — true, and the whole of what it checks |
| `check_operand_backend` | 19 call sites, and every one an operator: the six booleans on `BaseShape`, on `SdfSolid` and on `SdfShape2D`, plus `BaseShape.minkowski`. Nothing that takes a shape as an *argument* consulted it |
| `tests/test_backend_parity.py` | asks whether a feature *exists* on both backends, not whether it rejects a foreign argument |
| `tests/test_backend_matrix.py` | it *does* mix, in `test_a_csg_shape_built_inside_an_sdf_block_still_says_csg` — with `field - csg`, an operator, which is the half that already worked. It has a whole section for `hull()` per backend and never hands one backend's shape to the other's `hull` |
| `as_native_2d` / `_as_native_3d` | each ends by handing back whatever it was given, which is exactly the route in |
| `_as_shape_list` | it *did* reject a foreign shape — as "not a `PyShape`", which is a different complaint from the one the caller needs, and it listed operands that were fine |
| `pybosl2.solid`'s own docstrings | `union`/`difference`/`intersection` have said *"all must share a backend (SPEC C-1)"* since they were written, and `_require_operands` only rejected an empty list |

That last row is the one worth keeping: **a rule written in the docstring of the function it
governs still needs something to check it.**

### What the ratchet does

`tests/test_a_shape_argument_cannot_cross_backends.py`, 34 cases over 18 distinct calls on both
backends and both dimensions, each run **twice**:

* mixed → must raise `CrossBackendError`, with `exc.call` equal to the call the caller made, both
  backend names in the message, the right conversion for the direction, and no `to_sdf`;
* same-backend → **must still build**, on the backend it was given. A guard that refused
  everything would pass the first half and fail the second, and this is the half that found the
  `union` defect.

Plus four checks that keep the table from going stale:

* `test_the_probes_can_fail` neutralises the guard **everywhere** — `pybosl2._backend`'s own
  attribute and every module-level alias, found by reading the source rather than from a list. It
  then asserts the cases stop refusing. Four are recorded as `refused_before=True`: the three free-function
  booleans reach the backend implementation, which combines through an operator, and a
  multi-element `SdfShape2D.union` folds pairwise through `__or__`. For those, T138's contribution
  is the **name**, not the refusal, and the control asserts exactly that — they still refuse with
  the guard gone, and they refuse *without* naming the call.
* `test_every_guard_binding_is_patchable` asserts **no** module imports the guard inside a
  function, because one that does is invisible to a control that patches the module — the case it
  protects would pass by never having been disabled. I had written three of them that way in
  `shapes3d/base.py`, following the local-import style the file uses to break cycles, and that
  file already imports `pybosl2._backend` at the top: there was no cycle to break. Asserting the
  set is *empty* is worth more than listing the three as exceptions.
* `test_every_coercion_site_names_the_call_it_serves` scans the package: every call to a coercer
  must pass `call=`. A new coercion site cannot arrive unnamed.
* `test_neutral_geometry_is_not_a_cross_backend_mix` and `test_a_point_list_is_still_a_point_list`
  hold the other side, and both assert **bounds** rather than that a result came back — a hull
  that quietly dropped its point set would still return a shape, so the box has to reach the
  points to show they were used. `tests/test_assertion_quality.py` caught the first version of the
  second one asserting only `is not None` (PLAN X-8), which is the ratchet doing its job on this
  task's own test. The guard looks one level into a `list`/`tuple`, and `Path2D`/`Region` are
  both `list` subclasses — without the `geometry()` test it would walk a path's coordinates instead
  of recognising it. `SdfSolid.hull` takes point sets as well as shapes, and refusing a list would
  have been an easy way to make the mixed cases pass.

### The negative control

The whole file against a `git worktree` of `main`: **40 failures.**

| test | failures | why |
|---|---|---|
| `test_a_foreign_shape_is_refused_under_the_calls_own_name` | **34 of 34** | every case, the four that already refused included — on `main` those refuse through the operand form, so `exc.call` is `None` and the assertion that the refusal names the call fails |
| `test_the_same_call_builds_when_the_shapes_share_a_backend` | **3 of 34** | `union`, `intersection` and `difference` on `CsgSolid` — the three that never worked |
| `test_the_probes_can_fail` | 1 | there is no guard to neutralise |
| `test_every_guard_binding_is_patchable` | 1 | no module binds it |
| `test_every_coercion_site_names_the_call_it_serves` | 1 | no coercion site passes `call=` |

The 3 in the second row are the whole argument for running each case twice. They are *not*
cross-backend failures — they are the honest, same-backend call failing, and the mixed half of the
table says nothing about them.

### What it cost

Measured in the real app: **0 of 38 raw exceptions**, 36 refusing properly, 2 still building — the
two `VNF.from_solid` crossings, which are meant to. A geometry pass over 26 same-backend calls
across both backends builds 24, and both exceptions are accounted for: `SdfShape2D.hull`, which is
broken on `main` too (below), and one probe of mine that handed 3-D points to `Path2D`.

### My first probe measured nothing, in three cases

The "CSG" operands were built *inside* `with use_backend(be)`, so for the three `under sdf` cases
they came out **SDF** and the comparison was between two shapes on the same backend. One of them
reported `BUILT SdfSolid` and I nearly wrote it up as a silent cross-backend success. Every operand
is built under an explicit backend outside the probed call now, in the probe and in the test, and
`_shape()`'s docstring says why.

### Found and not fixed

**`SdfShape2D.hull` does not work at all in the real app**, for any operand: it extrudes each shape
to 0.01, hulls in 3-D, calls `to_csg()` and projects back, and the mesh comes back empty —
`Bosl2ValueError: hull(): a child shape meshed to nothing (empty geometry)`. Measured **identical
on `main` and on this branch**, so it is pre-existing and not a consequence; the cross-backend case
is refused before reaching it now. It is a geometry defect (a 0.01 slab against the default
meshing resolution), not an error-contract one, which is why it is recorded rather than chased
here.

**`csg.minkowski(sdf)` still refuses through the operand form**, so its message says "operands"
rather than naming `minkowski()`. That is `BaseShape.minkowski`'s existing `_check_operand` call
and it is correct and catchable; naming the call there is a message improvement with no defect
behind it.


## T139 — The 2-D hull that was never a hull ✅

**SPEC A-6 / A-2 / B-5 / E-1 / PAR-1. `SdfShape2D.hull` had never returned a hull.**

T138's record closed with `SdfShape2D.hull` failing in the real app for *any* operand, measured
identical on `main`, and filed as a geometry defect. It is one, and the thickness it blamed was
the least of three things wrong at once.

### What the chain actually did

```
extrude each operand to a 0.01mm slab   ->  hull the slabs in 3-D
  ->  mesh that                         ->  to_csg()
  ->  projection(cut=True)              ->  read .paths  ->  polygon2d(...)
```

| step | what is wrong |
|---|---|
| `extrude(0.01)` | measured at `res=10`: **0 vertices**. 0.1 gives 8, 0.5 gives 264, 1.0 gives 1072. The 3-D hull meshes each child for its support points, so it raised `hull(): a child shape meshed to nothing` — the symptom T138 saw |
| `extrude(h)` stands the slab on `z=0`; `projection(cut=True)` slices at `z=0` | the cut plane was the slab's own bottom face |
| `projection()` returns a `CsgShape2D` | which has **no `.paths`**. So `hasattr(shapes[0], "paths")` was always false, `pts` stayed empty, and the method fell out of its **third `return self`** |

That last row is the defect. Whatever the thickness, the success branch was unreachable, and
`a.hull(b)` handed back **`a`** with every other operand silently discarded — a call that cannot
do its job returning the receiver unchanged (SPEC A-6). Fixing the thickness alone would have
moved the failure from an exception to a silent wrong answer.

### The mock was more capable than the thing it stands in for

**This is why no test caught it, and it is the finding worth keeping.** Under
`tests/mock_libfive.py` a `CsgShape2D` *does* answer `.paths`, and a 0.01 slab *does* mesh. So
under the mock the old body ran to completion and returned a hull measuring **30.6 × 10.2** where
the answer is **30 × 10** — wrong, but wrong by 2%, and nothing asserted the number. In the real
app the same code returns the receiver.

A stand-in may be less capable than the real thing; a test then skips, and T135's lesson is to ask
why. A stand-in that is *more* capable is worse, because the test passes and says nothing. The
control in the new file therefore asserts the old body **does not give the right answer**, by
whichever symptom the environment produces, rather than pinning one of them.

### T135's own ratchet was accepting it

`CROSSES_AND_RETURNS` in `tests/test_the_sdf_backend_does_not_hand_back_csg.py` listed
`shapes2d.py::hull` with a reason: *"goes out through the 3-D hull's `projection` and comes back
as a `polygon2d` — an SDF shape. Lossy (B-5) and recorded as such in the method."* Every word of
that describes a code path that **had never run**. A justified exemption for dead code reads as
checked, which is the same shape of error as T137's parity exemption carried to a class that did
not satisfy it. The entry is deleted, which is the direction that list moves.

### The fix: the claim was already there

T136 added `Hull2D` for `bounds` — `(points, radius)`, claiming the shape lies inside the convex
hull of *points* grown by a ball of *radius*. **That is exactly what a hull needs.** So the hull is
arithmetic on the operands' own claims now: no meshing, no `to_csg()`, no projection, and it runs
on a machine with no libfive at all (SPEC A-2, PLAN T-6e) — where the old route could not have run
at all, for an operation that never needed a mesher.

Read each claim point as a disc of its claim's radius and it splits in two:

* **every radius equal** (including all-zero, i.e. all polygons) — `hull(P + ball(r))` *is*
  `hull(P) + ball(r)`, so `hull2d_discs` gives it **exactly**, with genuine arcs at the corners;
* **radii differ** — no single growth exists, and the exact hull of unequal discs is tangent lines
  joined by arcs of two radii. The support point along a direction is still exact and cheap: the
  disc maximising `<c, d> + r`, at `c + r*d`. The hull of those over `directions` directions is an
  inscribed polygon — which is what the CSG backend builds too, since it hulls a *faceted* circle.

### Measured against the other backend

Area, via the extruded volume, because a bounding box cannot see the shape inside it (T47):

| case | CSG | SDF | diff |
|---|---|---|---|
| two equal circles | 276.537 | 278.562 | +0.73% |
| two unequal circles | 210.547 | 213.862 | +1.57% |
| **two squares** | 252.000 | 252.000 | **0.00%** |
| circle and square | 192.420 | 193.365 | +0.49% |
| two evenly rounded rects | 156.314 | 160.474 | +2.66% |
| three equal circles | 393.447 | 397.246 | +0.97% |

Every SDF figure is **≥** its CSG counterpart, which is the correct direction: CSG hulls faceted
circles and roundings, inscribed, while the equal-radius path here keeps true arcs. The all-polygon
case has nothing to facet and agrees to **0.000**, which is what pins the construction rather than
its tolerance.

### Two corrections to my own work

**`res` is not a facet count.** The first mixed-radius version set the direction count from
`_frag_count(span, res)`, and `res` is a *meshing* resolution — `res=10` gave **twelve** directions
for a hull spanning 22 units, so the circle's exposed arc became a handful of chords and the area
came out **10.19% small** against CSG. It mirrors `SdfSolid.hull`'s own explicit `directions=64`
now, and a test pins that the parameter is live so a future default that is too low fails rather
than quietly shrinking geometry.

**Containment is not tightness.** `Hull2D`'s contract is that the claim *contains* the shape, which
is all `bounds` needs. A hull needs the *extreme set*. `_rect_hull` returns the **plain corners**
for a rectangle rounded by *unequal* radii — containing, not tight, and T136 recorded exactly why
(no finite point set is that shape's extreme set). Building a hull from it would have added
material at the corners rounded by less than the largest: a silent wrong answer, the thing being
fixed. The claim carries a `_hull_tight` flag now, `bounds` keeps the loose claim and the
tightening T136 added it for, and `hull` refuses on it.

### What it refuses, and why that is the honest answer

A libfive tree **cannot be evaluated at a point from Python** in the real app — `PyData` is not
callable, and only the numeric mock makes it so, which is why
`tests/test_sdf_bounds_are_tight_2d.py` can sample a field and no shipping code can. So a shape
with no usable claim cannot be asked for its own boundary points and there is genuinely nothing to
hull. Those refuse under `hull`, naming the `.to_csg()` route: a boolean, an `outline`, a *shrunk*
shape (a negative offset can pull the boundary inside the claim's own points), and the unevenly
rounded rectangle. Replacing a silent `return self` with a refusal that names the conversion is the
improvement for those cases.

**And the claim now reaches further than it did.** `mirror` is an isometry, so it carries the claim
exactly — reflect the points, keep the radius — and a *positive* `offset` adds exactly its own
amount to the radius, because `conv(P) + ball(r) + ball(a)` is `conv(P) + ball(r + a)`. Both were
reachable before and refused for no reason but that nothing propagated the claim.

### The control

`tests/test_the_2d_hull_is_a_hull.py`, 35 tests. The first asserts the thing the old code failed:
`a.hull(b) is not a`, and that the result reaches the far operand. Then cross-backend agreement
one-sided in the direction faceting explains; polygons exactly; `directions` shown to be doing
work by **area**, because the *box* is the wrong instrument — direction `k=0` is always `(1, 0)`,
so even eight directions include the four axes and capture a circle's extremes exactly, and both
boxes read −5. Convexity of the result, the degenerate collinear and coincident cases, and the
whole thing again under a `no_mesher` fixture.

### The negative control

The file against a `git worktree` of `main`: **30 of 35 fail.** The five that pass are each
explicable, which is what makes the other thirty mean something:

| passes on `main` | why |
|---|---|
| `test_no_operands_returns_self` | the one `return self` that was always right |
| `test_the_probes_can_fail` | it is a control: on `main` the "old" body *is* the current one, so restoring it changes nothing and the assertion that it gives the wrong answer still holds |
| `test_the_hull_is_convex` | the mock's route happened to yield a convex polygon |
| 2 of the 5 agreement cases | the mock's over-sized answer fell inside the one-sided tolerance |

### Found and not fixed

The exact hull of discs with **unequal** radii — tangent lines joined by arcs of two radii — is not
built; the mixed-radius path facets it at `directions` instead, which matches CSG and is bounded by
the direction spacing. Writing it exactly would make the mixed case as exact as the equal one.
Recorded rather than chased, because faceting a curve under a resolution argument is the library's
own model (SPEC R-1) and the equal-radius case — the common `hull(circle().translate(), ...)`
idiom — is already exact.


## T140 — The exact hull of unequal discs ✅

**SPEC R-1 / PAR-5. T139's one recorded approximation, closed. No facet count remains.**

T139 made `SdfShape2D.hull` return a hull and left one branch approximate, recorded under *Found
and not fixed*: when every operand grows by the same radius the hull is `conv(centres) + ball(r)`,
so offsetting the centres' polygon is exact — but with **unequal** radii no single offset exists,
and T139 sampled the support point over 64 directions instead. An inscribed polygon, bounded by
the direction spacing and matching what CSG builds, but not the shape.

### The mathematics, which is the whole of the fix

The signed distance to a convex set `K` is

```
f(x) = sup over unit d of ( <d, x> - h(d) ),      h = K's support function
```

and for a hull of discs `h(d) = max_i(<d, c_i> + r_i)`. Checked on one disc: `h(d) = <d,c> + r`,
so `sup_d (<d, x-c> - r) = |x-c| - r`, the disc's own field.

That supremum is attained at a **finite** set of directions: the outward normal of one of the
discs' common outer tangent segments, or the direction from a disc's centre to `x` when that
direction lies inside the arc that disc contributes. So the exact distance is a `max` over those
features — half-planes for the segments, `|x-c| - r` for each arc, gated to its own wedge.

`pybosl2.sdf.paths` grew `disc_hull_features`, `drop_contained_discs` and `disc_hull_sdf_xy` for
it. **There is no `directions` argument any more**, on either branch; it existed only because the
construction approximated, and T139's test that pinned it as live is replaced by one that pins
exactness.

### Two rules were wrong, and measuring is what said so

**The arc between two supporting lines belongs to the disc furthest along the first line's
direction** — walking counter-clockwise along a line means moving along `perp(n)`, and the
boundary leaves it at the far end. The rule it looks like it should be, *"the disc both lines
touch"*, is wrong: with two discs **both** lines touch **both** discs, so that rule hands the same
disc to both wedges and one disc contributes no arc at all. On a capsule the field then read
`|x - c| - r` for the wrong centre: **17mm** of error at `(25, 0)` on a 26-long capsule.

**A wedge wider than 180 degrees is a union of half-planes, not an intersection.** An intersection
of two half-planes cannot express a reflex wedge, and with two discs one of the two arcs always is
reflex — so an `and` silently dropped that term. All the remaining errors were *negative*, which
is what pointed at a missing feature rather than a wrong one. `n_first x n_second < 0` is exactly
the reflex case, decided once at construction time.

### Verified against something that shares no code

| instrument | what it says |
|---|---|
| support-function reference, 40000 directions | 8 configurations × 16 probes, inside and out: worst disagreement **7e-4**, and it *shrinks as the reference refines* (5.6e-3 at 5k directions, 8.5e-4 at 20k, 9.0e-5 at 200k, 1.3e-5 at 2M) — so the residual is the **reference's** discretisation and the implementation is exact |
| sign over a grid | 17×17 per configuration, every point on the correct side |
| **a hand derivation** | discs r=5 at the origin and r=3 at distance 20: `n_x = (r1−r2)/d = 0.1`, trapezoid between the tangent chords **157.6060**, segment of D1 (central angle `2π − 2·acos(n_x)`) **44.2616**, segment of D2 **12.3402** → **214.2077**, against **214.224** measured in the real app by extruded volume. 0.008% |
| the two branches against each other | `hull2d_discs` and `_hull_of_unequal_discs` on an equal-radius input agree to **1e-6** over a grid — two independent constructions, so it checks both |

**The 1/n scaling is the point.** A reference that agrees to a fixed tolerance leaves open which
side the error is on; one whose disagreement shrinks with its own refinement says the other side
has none.

And CSG reports **210.547** for that same hull — **1.7% low**, from hulling faceted circles. This
is a case where the SDF side is the accurate one and cross-backend agreement would have been the
wrong instrument to trust; the hand derivation is what settles it.

### A hull can be hulled

A hull's extreme set is **discs of differing radii**, which `Hull2D`'s single radius cannot
express. Left there, `a.hull(b).hull(c)` would have refused — and in T139 it worked for the mixed
case only because the faceted result was a `polygon2d` carrying its facet vertices as a claim.

So `PyShape2D` carries `_hull_discs` now: the extreme set as `(x, y, radius)` triples, preferred
by `hull` and derived from a tight `Hull2D` when absent. `bounds` does not read it — `_hull`
already answers that question, and the split keeps the two claims honest about what each is for.
`translate`, `rotate`, `scale`, `mirror` and a positive `offset` propagate it beside the
single-radius claim.

### The control

`tests/test_the_hull_of_unequal_discs_is_exact.py`, 23 tests. Both wrong rules are **restored one
at a time** inside `test_the_probes_can_fail`: the `and`-for-every-wedge version is required to
disagree with the reference by more than the tolerance, and the discarded arc rule is required to
pick fewer than two distinct discs on a two-disc input. A reference agreement proves little unless
getting it wrong disagrees.

The reference is vectorised over its direction set because the first version was a Python loop and
the grid sweep made 17 million iterations per case out of it — 23 tests in 14s now.

### The negative control

The new file cannot even *import* against `main` — `disc_hull_features` and friends are new — so a
whole-file run there proves only that. The behavioural question is whether T139's faceted hull
fails the exactness tolerance, and that is measured through the public API alone, with the same
reference, in a `git worktree`:

| case | `main` (faceted) | this branch (exact) |
|---|---|---|
| `circle(5).hull(circle(3)@20)` | 9.6e-3 | **5.8e-4** |
| `circle(5).hull(square(6)@[14,6])` | **4.03** | **3.3e-4** |

Both exceed the 5e-3 tolerance on `main` and sit under it here. The 4.03 is the sharper number: 64
support directions put the boundary within a few hundredths, but the *field* inside an inscribed
polygon is a long way from the field inside the true hull, and an SDF is used for more than its
zero set — `offset()` reads exactly those interior values.

A whole-file control is the habit; it was the wrong one here, because a test file that imports new
helpers cannot be run against a tree without them. What transfers is the *behaviour*, through the
public call.

### What moved

| case | CSG | T139 (faceted) | T140 (exact) |
|---|---|---|---|
| circle(5) + circle(3)@20 | 210.547 | 213.862 | **214.224** |
| circle(5) + square(6)@[14,6] | 192.420 | 193.365 | **193.625** |

Both moved **up**, which is the direction an inscribed approximation must move when it becomes
exact. The equal-radius cases are untouched, because that branch was already exact.


## T141 — The squircle that ran through its own centre ✅

**Requirement:** PLAN S-4a (units are implicit and fixed — and the degree/radian conversion is not
free), SPEC B2-1 (the same shapes BOSL2 builds), S-55 (export refuses to write nonsense),
PLAN E-P4 (never return a polygon of coincident points), SPEC DOC-3.

T134 fixed the watertightness *measurement* — a chamfered cone and a chamfered cylinder had been
published as not watertight because the renderer emits degenerate slivers and the count could not
survive one — and recorded what was left over: `shapes2d-squircle` still had **one real bad edge**
after the slivers were dropped, "recorded rather than chased". Chased now. It is not a mesh
artifact. It is the only visible symptom of a shape that was wrong.

### One edge, eight faces, at the centre of the squircle

The bad edge is the **vertical segment from (0,0,0) to (0,0,2)**, with **eight** incident faces
where a closed mesh allows two. Four side walls meeting on the extrusion axis means the 2-D path
visits the origin four times. It does:

```
 0   0.000000  -0.000000   r= 0.000000      <- should be (15, 0)
 1  14.932769  -4.773207   r=15.677088
 ...
 8  -0.000000  -0.000000   r= 0.000000      <- should be (0, -15)
```

Points 0, 8, 16 and 24 — exactly the four samples on the axes, where the squircle should touch its
bounding box — are all the origin. The published shape was a four-petalled pinwheel.

### BOSL2's expression cannot be ported literally

```openscad
s2a = abs(squareness*sin(2*angle));
s2a > 0 ? r*sqrt(2)/s2a*sqrt(1-sqrt(1-s2a*s2a)) : r
```

The guard is there because the quotient is undefined at `s2a = 0`, and in OpenSCAD it is reliable:
`sin()` takes **degrees** and returns *exactly* 0 at every multiple of 180, so on the axes the
guard fires and the quotient is never evaluated. `math.sin(math.radians(2 * angle))` is not zero
there — it is `-4.899e-16` at 360 degrees — so the guard misses, and the quotient is evaluated at
the one place its author knew it must not be:

| step | value |
|---|---|
| `s2a` | `4.698304021264313e-16` |
| `s2a*s2a` | `2.2074060676228413e-31` |
| `1 - s2a*s2a` | `1.0` — **exactly**, the term is below the ulp of 1 |
| `sqrt(1.0)` | `1.0` |
| `1 - 1.0` | `0.0` |
| `r*sqrt(2)/s2a * 0.0` | **0.0** |

Catastrophic cancellation, reached through a guard that in the source language is exact. Note
`angle=0` is fine — `math.sin(0.0)` *is* 0.0 — which is why `squareness=0` and every test written
at `angle=45` looked healthy.

### The fix is an identity, not a tolerance

`1 - sqrt(1-x²) == x²/(1 + sqrt(1-x²))`, so

    sqrt(2)/x · sqrt(1 - sqrt(1-x²))  ==  sqrt(2)/sqrt(1 + sqrt(1-x²))

The right-hand side has no subtraction of near-equal numbers, no division by `s2a`, and therefore
**no special case on the axes at all** — at `x=0` it is `r·√2/√2 = r`, at `x=1` it is `r√2`, the
corner of the square. The two are the same function to **1e-54** in 60-digit arithmetic, which the
test checks rather than asserts. Accuracy against a 50-digit reference:

| angle (deg) | literal port | shipped form |
|---|---|---|
| 1e-6 | 4.8e-3 | 2.2e-17 |
| 1e-4 | 5.0e-6 | 1.6e-17 |
| 0.01 | 3.8e-10 | 2.8e-17 |
| 45 | 8.0e-18 | 8.0e-18 |
| **90, 180, 270, 360** | **1.0** | **<1e-29** |

### What a third of a solid looks like

`squircle(30, squareness=0.6).linear_extrude(height=2)` — the part on the spec sheet — rendered in
the real app:

| | before | after |
|---|---|---|
| triangles | 124 | 124 |
| degenerate triangles | 12 | **0** |
| distinct edges | 165 | **186** |
| edges with the wrong face count | **1** (eight faces) | **0** |
| watertight | **False** | **True** |
| bounding box | 29.866 × 29.866 × 2 | **30 × 30 × 2** |
| volume | **1,128.72** | **1,701.51** |

**33.6% of the solid was missing.** The library's own path area × height is 1701.5075 and the app's
STL measures 1701.5075 — seven digits — so the two agree about the fixed shape as well.

Across the sweep, before the fix: four origin visits and three repeated points at **every**
squareness above 0 and **every** facet count, because `astep = 90/round(fn/4)` always divides 90,
so the axis angles are always sampled exactly. There was no resolution at which this was absent,
and that is now a probe (`test_the_axis_angles_are_always_sampled`) rather than a sentence.

### `export()` was refusing the shape

The sharpest statement of the cost. On `main`:

```
>>> s2.squircle(30, squareness=0.6).linear_extrude(height=2).export("out.stl")
Bosl2ValueError: export(): the mesh is not watertight -- 24 edge(s) are not shared by exactly
two faces, starting at (5, 6). Pass check=False to write it anyway ...
```

SPEC S-55's validation was working correctly, so a caller could not write a squircle to a file at
all. The message names the mesh, because that is all `export()` is given — nothing pointed back at
the squircle.

**24 here against the 1 in the table above is T134's distinction, not a contradiction.**
`VNF.is_watertight()` reads face *indices*, so it measures the mesh this library built: 112 faces,
24 bad edges. `stl_metrics` re-identifies vertices by position in what the renderer tessellated
that mesh into: 124 triangles, 12 of them degenerate slivers, and after dropping those, one bad
edge carrying eight faces. Two meshes, one shape, and both said open — unlike `pco1810_neck`,
where the index-based check said closed and only the position-based one disagreed.

### Why every test passed

Five tests covered the squircle. Each one was blind for a reason worth writing down.

| test | why it passed |
|---|---|
| `test_squircle_circle_at_zero_squareness` | `squareness=0` makes `s2a` a product **with** zero, so it is exactly 0 and the guard fires correctly. The only value tested was the only safe one. |
| `test_squircle_radius_fg_circle` | `squareness=0` again, and `angle=45`. |
| `test_squircle_square_at_high_squareness` | `abs_tol=0.2` on the bounding box at `squareness=0.99`, where the error is **0.0044** — a tolerance 45× the defect, at the squareness where the defect is smallest. |
| `test_squircle_builds_solid` | bounds within 0.2 at `squareness=0.7`. |
| `test_squircle_extruded` (STL) | `m.volume > 0`, size within 0.5 — and **no `assert m.watertight`**, which its neighbour `test_keyhole_extruded` has. |

**Nothing measured the area.** A bounding box cannot see a hole in the middle: the samples either
side of each axis still reach 14.93 of 15, so the box reads 29.87 and a wedge is quietly gone from
each of the four quadrants. All five are tightened here — the two bounding-box tolerances to 1e-6
and 1e-9, the STL test to a watertight assertion plus an exact volume — and the new file measures
the area at every squareness and facet count.

The spec page's own columns were no better. **124 triangles** was correct, since the facet count
does not change; the bounding-box column rounds to integers, so 29.866 printed as `30`; the volume
was wrong by a third with nothing on the page to compare it against. Of four measured metrics,
one said anything, and it had been saying it since the formula landed in `d020265b`
(2026-07-21, the first commit of the port) — four months (SPEC DOC-3).

### The defect class, scanned for

The first scan I wrote found **zero** hits — and zero against `main` as well, which is how I knew
it was broken rather than reassuring: it looked for a comparison against 0 whose left side
contained a trig call, and the guard compares `s2a`, a plain name. A scan that cannot see the thing
it was written to find is worse than no scan.

Rewritten to follow the assignment, the rule is: **a local assigned from `sin`/`cos`/`tan` that is
both compared against zero and used as a divisor in the same function.** That conjunction is what
makes the defect quiet. A division by a near-zero sine on its own is loud — it returns 1e16, or
raises — so it is a different class; the **89** of those in the package are left alone. A *guard*
around such a division is a port of `x > 0 ? f(x) : limit`, written because the author knew `f` is
undefined at zero.

Against the commit before this one the rule finds **exactly one**:

```
pybosl2/shapes2d/curves.py:432 squircle_radius_fg(): `s2a` is both guarded against zero
                               and divided by
```

and **zero** after. So the squircle was the only literal port of that pattern in the package. The
rule is a ratchet now, with its own control (`test_the_ratchet_can_fail`) feeding it both spellings
as source text.

### Found and not fixed

**`squareness=1` is a square to 1e-8, not exactly.** `_linearize_squareness(1.0)` is
`0.9999999999999998`, half an ulp below 1, and no spelling of that formula is exact there — `x/d/d`
in place of `x/(d*d)` gains one ulp and still misses, because `d*d` with `d` the float nearest
`sqrt(2)` is `2.0000000000000004`. The amplification is the parametrisation's: with
`eps = 1 - s2a` the radius is `r√2/√(1 + √(2·eps))`, so the corner falls short by `√(2·eps)/2` —
a half-ulp input error comes out as **1.05e-8**, or 3e-7 mm on a 30mm squircle. That is a property
of the Fong-Garcia parametrisation at its square endpoint and bounds what any implementation of it
can promise, so it is **measured** (`test_the_corner_is_as_exact_as_the_parametrisation_allows`,
which predicts the shortfall from `eps` to within 5%) rather than hidden inside a loose tolerance.

### The control

| | here | against `main` |
|---|---|---|
| `tests/test_the_squircle_reaches_its_own_extremes.py` | **643 passed** | **510 failed, 121 passed** |

The 121 that pass on `main` are interpretable one by one, which is the point of running it: every
`squareness=0.0` case, every `angle=0.0` case, the two controls (which *describe* the broken
behaviour, so they must pass there), the exact-arithmetic identity, the corner-sensitivity probe —
and `test_the_path_fills_its_nominal_size[*-1.0]`, because at full squareness the bounding box
read exactly 30 even with the centre visits. That last one is the fingerprint of why a
bounding-box test missed this for years.

## T142 — T14's last parts, and five reasons that were not true ✅

**Requirement:** SPEC S-46a (parts honour the active backend), PAR-1 (one source, either backend),
PAR-5 (the two backends agree about the same solid), B-9 (a tessellation option crosses; a geometry
option refuses by name), A-1 (the layer model), SPEC E-5.

T14 is the campaign's one remaining conformance item and it closed down to **four parts**. Eleven
refused on the SDF backend; seven of those refusals were wrong about *why*, and not one of the
seven needed a new engine to close. **47 of the 51 parts build on either backend now**, from 40.

That is five tasks running in which a stated reason in `spec/spec.md.in` has not survived being
checked — T50, T52/T53, T56, T58, and now this one — so the pattern is the finding. A gap recorded
as mathematics is worth re-measuring before it is believed.

### The two sweeps were one implementation too many

`WireBundle`'s refusal read *"a swept tube that follows bends is a non-convex mesh with no
distance-field form"*. The second clause was plainly false — `pybosl2.sdf.shapes3d.path_sweep`
builds exactly that shape as a field — so T100 tried dispatching to it, found the two sweeps were
different functions, and reverted with centres:

| route, offset | façade (mesh) centre | `sdf.path_sweep` centre |
|---|---|---|
| straight, offset 0 | `[10, 0, 0]` | `[10, 0, 0]` |
| straight, offset 3 | `[10, 0, +3]` | `[10, -3, 0]` |
| bent, offset 0 | `[10.32, 9.68, 0]` | `[14.6, 5.4, 0]` |

T119 then re-measured it on the field rather than on box centres: on a straight route the
difference was *exactly* a −90° turn about X (0.0000 at all 48 vertices), and on a bent route no
turn about X came within 13.92. The conclusion drawn was that the bend "needs more than a frame".

**It needed one less implementation.** Both sweeps run Wang's double-reflection algorithm, so the
algorithm was never the difference. The backend walked the path *itself*, and so differed in four
places at once:

| | façade (`skin._path_sweep`) | backend (`_rmf_frames`) |
|---|---|---|
| end tangents | `path_tangents(uniform=true)` — a one-sided **quadratic**, which on a cornered path leans the start tangent backwards: `[0.9487, -0.3162, 0]` for a path that sets off along +x | a one-sided **linear**: `[1, 0, 0]` |
| seed normal | `BACK` above 1/√2 of vertical, else `UP` | `[1,0,0]` above 0.9, else `[0,0,1]` |
| closing twist | `twistfix` distributed by arc length | none |
| in-plane axes | `u` → binormal, `v` → normal | `u` → normal, `v` → binormal |

The last of those is a **reflection**, not a roll. That is why a single rotation could never have
reconciled the bend, and why the bend looked like a second problem rather than the same one.

So `swept_profile` takes the **stations** — one 4×4 matrix per cross-section — and `path_sweep` asks
`Sweepable.path_sweep_transforms` for them. There is one frame implementation in the library now,
`_rmf_frames` is gone, and the agreement is structural: every vertex of the meshed sweep *is* a
point of a cross-section the field places, so the field reads 0.0 there by construction.

| | before | after |
|---|---|---|
| straight route, offset profile | 4.2063 outside | **0.0000** |
| bent route, offset profile | 4.2063 outside | **0.0000** |
| vertical, helical routes | not measured | **0.0000** |
| asymmetric L on all four routes | not measured | **0.0000** |

**Why nothing noticed is the kept lesson.** Every case in `tests/test_backend_sdf_sweep.py` sweeps
along a path parallel to **Z**, and there the two frames are *both* the identity — the façade picks
`BACK` as its seed normal above 1/√2 of vertical and the backend picks `[1,0,0]` above 0.9, and the
two choices happen to agree for a vertical tangent. So the backend's sweep could be probed correctly
in its own frame while building a differently-rolled solid from the same arguments as the façade.
Run the new comparisons against the previous commit and the two `vertical` rows are the **only**
geometry comparisons that pass.

`WireBundle` builds on either backend. Measured at its own mesh's vertices on the full part — 13
wires, four corners, rounded — the worst escape is **0.000000**. Its `_build` also ended with
`Bosl2Solid(bundle.shape, size=None)`, a hand re-wrap that reaches `.shape`: an SDF solid has no
native handle, so the part was CSG-only by its last line as well as by its sweep.

**Three of `path_sweep`'s arguments do not cross and each refuses by name**: `scale=` (a scaled
station is not a rigid motion, so the field cannot read the profile back out of it), `caps=NONE` (an
uncapped sweep is an open surface and a field describes only solids) and a decorative `caps=`.
`style=` *does* cross — it chooses how a grid cell is split into triangles, which B-9 carves out.

### The thread grid's "geometry change" was one turn

`Nut`, `Screw`, `ThreadedNut` and `ThreadedRod` refused with *"converting it is a geometry change,
not a dispatch one"*. T120 had measured the change honestly and read it too cautiously: the worst
departure was 0.5833 on an M20×2.5 and every departing vertex sat within a fifth of a millimetre of
a cut end plane, which was recorded as an end treatment left to port.

It is **one extra turn at each end** — which `_thread_grid` has always swept (`len1 = -length/2 -
pitch`, `turns1 = floor(len1/pitch) - 1`) and the reconstruction did not. Sweeping only
`length / pitch` turns leaves the last quarter-pitch unthreaded at each end, because the helix then
starts and stops *inside* the rod where a rod cut flush shows a partial thread.

| extra turns each end | M20×2.5 L30 | M16×2 L24 | M10×1.5 L18 | M10×1.5 L19.5 | M10×1.5 L22.5 |
|---|---|---|---|---|---|
| 0 | 0.5833 | 0.4615 | 0.3750 | 0.3750 | 0.3750 |
| **1** | **0.0000** | **0.0000** | **0.0000** | **0.0000** | **0.0000** |

The second detail is the **phase**, and it is the trap T120 warned about. A coil's crests sit at
every `bottom + k·lead`; the grid's sit at every multiple of the pitch from z=0. A *centred* coil of
height `length + 2·lead` puts `bottom` at `−(length/2 + lead)`, so the two agree only when
`length / (2·pitch)` is a whole number and are **half a turn apart** when it is not — over half the
rod's vertices wrong, and nothing a bounding box would show. `_rod_field` cannot be out of phase:
it sweeps the coil up from z=0 and drops it by a whole number of leads.

Multi-start threads needed the lead rather than the pitch (`lead = starts · pitch`) plus the
`starts` rotated copies the grid also unions. Measured over **nineteen** configurations — five
rods across trapezoidal, ISO and buttress profiles, plus 2 and 3 starts and a left-hand thread;
whole and fractional turn counts throughout — seventeen read exactly **0.0000** at every grid
vertex, and the other two are the trim-plane slivers recorded below.

The grid stays the CSG route: it is the BOSL2 port, and a coaxial union of a helix with a core is
what Manifold does badly. `_rod_field` is the SDF route, and PAR-5 holds because they are the same
solid rather than two approximations of a thread.

### `linear_extrude(twist=)` has a field, and T14 said it could not

`Worm`'s refusal read *"sweeps its helical thread as a VNF, and a non-convex mesh has no
distance-field form"*. A worm is a stack of **one fixed cross-section**, each copy turned a little
further and raised — the stations are `zrot(i·astep) @ up(i·zstep)` of one outline. That is a
twisted prism, and T14 had recorded the twisted prism as settled:

> a *helical* gear still refuses, on `linear_extrude(twist=)`, which a constant-cross-section
> prism genuinely cannot express

The sentence is true about `polygon_prism` and irrelevant to the field. **The cross-section does not
have to be constant for the field to be exact.** A twisted prism contains `(x, y, z)` exactly when
the outline contains the point turned *back* by the twist accumulated at that height, so

```
u, v = x·cos t + y·sin t,  y·cos t − x·sin t      t = −radians(twist) · (z − bottom) / height
```

read through the outline's own 2-D field *is* the solid — no slicing, no approximation, and dearer
than the untwisted prism by one sine and one cosine. Two other functions in the module already read
a station the same way (`spiral_sweep` recovers its station from `atan2`, `tapered_polygon_prism`
from `z`), so "recover the station, undo its transform" was the established device and a twist is
its easiest case.

| | outside | wrong sign |
|---|---|---|
| square, ±90°, 120°, 360°, 900° | **0.0000** | 1.4641–1.6569 |
| ten-point star (concave), 180°, centred | **0.0000** | 1.0148 |
| 20×2 blade, 90° | **0.0000** | — |

`slices=` crossed with it, under B-9: it is how finely the *mesh* steps a twist, which is exactly
the `convexity` mistake T14 found on this same constructor — a plain spur gear kept off the backend
over a rendering flag. `scale=` keeps its refusal, because it can taper the two axes differently and
that is not a uniform scale.

**The box is the swept outline, not the circumcircle's disc.** A 20×2 blade's circumradius is 10.05,
so the disc claims 20.10 × 20.10 at every angle while a 30° turn of it reaches 20.19 × 11.82. The
sampling is capped at one revolution, because a worm turns 917° and the first 360 of them have
already closed the circle — 3,669 angles down to 1,441. The first spelling of that test used a
*quarter* turn, where the two answers agree because the blade's own tip has by then swept through
90°: the cheap answer looks right until a small twist is measured.

Turning the *solid* rather than the outline cost 5.6mm of box. `Worm` needs its bottom face
pre-turned by half a sweep, and `worm.rotate(-180·revs)` recomputes the box from the box's own
corners — 45.59 across a worm 40.00 wide, the case T136 fixed for rotated non-box shapes generally.
Turning the outline instead is exact: 40.17 against CSG's 40.00, which is the documented domain
slack.

### `ManfrottoRC2Plate` was held by its last three lines

Its refusal named `linear_sweep()`. The profile sweep *is* a plain extrusion — `linear_sweep` and
`linear_extrude` of the same outline measure identically (bounds `[0,0,0]`–`[10,6,5]`, volume 180.0
both ways) — and `linear_extrude` has dispatched since T14's `walls` finding. What actually held the
part was `_finish3`: CSG-only anchoring machinery that unwraps to a native handle. `reorient(bbox=)`
is the same three moves in the same order on the shared contract.

Converting it surfaced `notch.scale([1, -1, 1])` — a reflection written as a negative scale, which
the field backend refuses outright ("factors must be positive"). That is the same defect T14 fixed
in `HerringboneGear`, recurring in a second module; `mirror([0, 1, 0])` is what it meant.

The plate agrees exactly on both backends at every anchor, orient and chamfer setting, and reads
**0.000000** outside on the field at its own mesh's vertices.

### The app render, and the one thing that did move

| | before | after |
|---|---|---|
| vertex set (3 dp) | 58 points | **identical** |
| volume | 19,569.453 | **19,569.453** |
| total surface area | 5,679.701 | **5,679.701** |
| triangles | 112 | 112 |
| watertight | True | True |
| triangles re-cut | — | 7, all on x = −18.54 and y = 26.25 |
| zero-area triangles | 0 | **2** |

The golden is a hash, so a re-cut face fails it; the measurements are what say the shape is the
same. The two zero-area triangles are new and are pinned rather than left to be found: both lie on
x = −18.54 with all three vertices at z = 3.25 — a collinear chain along that face's boundary edge,
which the end notches split at y = ±13 — so Manifold is fanning a straight line. Inert for volume,
area and watertightness alike, and `export()` accepts the mesh.

### What is left, and why it is a different kind of gap

Four parts refuse, and the reason is now stated as a property of the **loft** rather than of the
mesh. A field reads a loft pointwise, which needs two things: recovering which station a point
belongs to, and undoing that station's transform. The library does exactly that three times —

| loft | station from | transform undone |
|---|---|---|
| twisted prism | `z` | a rotation (T142) |
| helical sweep | `atan2` | a rotation and a radius (T14) |
| tapered prism | `z` | a uniform scale (T14) |

— and the four that remain have neither half:

| part | faces | why |
|---|---|---|
| `BevelGear` | 3,440 | sections **scaled** as well as turned, down a cone: a point does not say which station it came from |
| `WormGear` | 11,016 | sections scaled, turned about X and moved, around a throat arc |
| `Rail` | 52 | a hand-written triangle list; its two end profiles differ by no similarity — one vertex moves 0.40mm in x where another moves 1.00mm in z |
| `ThinningWall` | 44 | a hand-written triangle list: a tapered web between two rims, given vertex by vertex |

Closing those needs a convex decomposition of a 3-D mesh, or a lofted prism whose cross-section is
interpolated per point from tree-valued vertices. A new primitive either way, not a route — which is
the distinction `ROUTE_ONLY_PARTS` existed to keep, and that list is now empty and deleted rather
than kept at zero. `test_a_loft_a_field_can_read_still_builds` keeps the reason honest by requiring
the three readable lofts to still build, because otherwise it is a sentence with nothing behind it.

### Found and not fixed

* **Two zero-area triangles in the plate's render**, measured and pinned above. They are Manifold's
  fan of a collinear boundary chain, not geometry, and removing them would mean telling the
  renderer how to triangulate a face.
* **`twisted_polygon_prism` makes no `Hull` claim.** The honest claim is every outline point
  rotated to its own station's angle at that station's height, which for a worm is 1,441 × 90
  points — too many for `_hull_box` to walk. So a rotated twisted prism reports the conservative
  corner box, as `Worm` would have if it turned the solid instead of the outline. Over-reporting,
  which is the safe direction (T136).
* **One buttress rod reads 0.0020 and another 0.0038 outside**, on two vertices each, and both sit
  *on the trim plane* to the digit. An intersection creates vertices that lie on neither surface it
  cut, and an exact field reads one of those a sliver out — `field_probe`'s T122 case. Held to a
  bound **and** a location, so it cannot grow into a disagreement about the thread.
* **Four spec-sheet parts have cached metrics that no longer match a fresh render**, and this task
  found it by accident rather than by looking. `docs/_specgen.py` overwrites its STL and metrics
  cache only when triangle count or volume drifts more than **5%**, so a smaller drift reports
  `unchanged` and keeps the old numbers. Running it with `--force` after a change that touches none
  of these four:

  | part | cached | fresh render |
  |---|---|---|
  | `shapes3d-cone` | 2,902.4 mm³, bbox 20×20×20 | **2,853.7 mm³, bbox 19×19×20** |
  | `gears-bevel` | 3,400 tris | 3,440 tris |
  | `gears-herringbone` | 8,700 tris, 71,880.4 mm³ | 8,680 tris, 71,882.4 mm³ |
  | `gears-helical` | 47,901.7 mm³ | 47,903.4 mm³ |

  The cone is the one that matters: a published bounding box of 20 for a solid the renderer now
  measures at 19 is the DOC-3 failure T141 recorded for the squircle, in a different shape and
  under the drift threshold instead of behind a rounding. It is **not** fixed here — I do not know
  which side is right without finding out whether the code or the renderer moved, and republishing
  four unrelated shapes' measurements with no code change behind them would be worse than leaving
  the discrepancy recorded. Only the three `tripod_mounts-rc2-*` STLs are updated, because those
  are the shapes this task re-triangulated. `--force` also rewrites the bytes of **17 further STLs
  whose metrics are identical**, so the renderer's triangle *order* is not stable run to run, which
  is why a forced regeneration cannot be used as a staleness check on its own.

  *Closed by [T143](#t143--the-bounding-box-nothing-was-checking-), which answered the question
  this entry could not: the **code** moved, in T130, and three of the four are the same solids
  tessellated differently. The triangle order is not the only thing the renderer does not
  reproduce — the triangle **count** moves too, on two of the 93.*

### The controls

| | asserts | and would fail if |
|---|---|---|
| `test_a_reflected_frame_is_caught` | the swept-profile comparison sees a u/v swap | the profile were symmetric about its diagonal — the first spelling was a 4×4 L, which **is** its own swap and read 0.0000 |
| `test_the_twist_turns_the_way_openscad_turns_it` | the opposite sign reads 1.0+ outside | the sign were unobservable, which a bounding box and a volume both are |
| `test_the_comparison_is_sensitive_to_half_a_turn` | a half-turn phase error is visible | the probe could not see a thread rotated half a turn |
| `test_the_end_turns_are_what_closed_the_gap` | the under-swept coil still departs by 0.5833, within 0.25 of an end | the end turns bought nothing |
| `test_a_loft_a_field_can_read_still_builds` | helix, twisted prism and tapered prism all build | the stated reason for the remaining four lost its counter-examples |

---

## T143 — The bounding box nothing was checking ✅

**Requirement:** SPEC DOC-3 (the catalogue reports measured metrics), SPEC B2-1 (a claim nothing
measures is a wish).

T142 found, by accident rather than by looking, that four spec-sheet parts had cached metrics that
no longer matched a fresh render, and recorded the cone as the one that mattered: a published
bounding box of **20 for a solid the renderer measures at 19**. It did not fix it, because which
side was right depended on whether the code or the renderer had moved, and republishing four
shapes' measurements with no change behind them would have been worse than leaving the discrepancy
written down. Both questions are answered now, and the answer to the first one is in the library.

### Three of the four were never a discrepancy

Re-rendering all 93 variants against their own cache:

| part | cached | fresh | what moved |
|---|---|---|---|
| `shapes3d-cone` | 2,902.4 mm³, 20×20×20 | **2,853.7 mm³, 19×19×20** | the solid |
| `gears-bevel` | 3,400 tris | 3,440 tris | volume identical to 7 digits, box to the micron |
| `gears-herringbone` | 8,700 tris, 71,880.4 mm³ | 8,680 tris, 71,882.4 mm³ | 2 mm³ in 71,880 |
| `gears-helical` | 47,901.7 mm³ | 47,903.4 mm³ | 1.7 mm³ in 47,902 |

The three gears are the **same solids tessellated differently** — their bounding boxes agree to
seven digits and their volumes to five — which is the stronger form of T142's observation that a
forced regeneration rewrites the bytes of 17 STLs whose metrics are identical. The triangle *count*
is not reproducible either, and republishing it would bake in another sample with no better claim
to being the number. They are left as they are, deliberately, and this is the record of why.

### The cone: the code moved, and it moved for a reason

`cyl` is one profile revolved into an n-gon prism, which means the volume and the bounding box of
the *mesh* have a closed form in the profile and the facet count — both of which this library
computes, with no renderer involved:

```
sides = 30                                   frag_count(10) under the ambient fa=12, fs=2
profile = (0,-10) (9,-10) (9.669650,-9.056142) (3.330350,9.056142) (2,10) (0,10)
reference  vol = 2853.6683   size = 19.339299 × 19.233356 × 20.0
rendered   vol = 2853.6683   size = 19.339298 × 19.233356 × 20.0
published  vol = 2902.4472   size = 20.0      × 19.890438 × 20.0
```

Four decimals of volume and five of every axis. **The renderer did not move.** T130 put a tapered
rim's chamfer where BOSL2 writes it — the cut runs from the corner *along the cone wall*, not up
the vertical line through the nominal radius — and the cone is exactly one unit along its own wall
from where it was: `(10, -10) + 1 × (-7, 20)/√449 = (9.669650, -9.056142)`, to the digit.

The control is better than the agreement. Revolving the **superseded** profile —
`(10,-9)` where the current one has `(9.669650,-9.056142)` — reproduces **2,902.4 mm³ and
20 × 19.890438 × 20 exactly**, so the published numbers were the pre-T130 cone and nothing else.
And it says why the box read 20: under the old rule the chamfer reached the nominal radius, so the
widest ring of a *treated* rim sat exactly where an untreated one would. **The published bounding
box was right only because of the defect** — which is the same property T132 found on the fillet
side, where `max(radius1, radius2)` had been "tight by construction" for the same reason.

### What let it through

`docs/_specgen.py` re-renders every variant and then decides whether to republish. The rule was
*"more than 5%, of the triangle count or the volume"*. Two of the four published columns were not
in it at all, and the two that were shared a threshold forty times looser than either needs. The
cone's volume moved **1.679%**; its box moved a millimetre on two axes and was not consulted.

Measured over all 93 variants, re-rendering against the committed cache moves:

| column | variants that move | worst | now gated at |
|---|---|---|---|
| `tris` | 2 | 1.18% (`gears-bevel`) | 5%, unchanged |
| `vol` | 6 | 0.123% (`screw_drive-phillips`) | 0.5%, **and** the printed value must change |
| `bbox` | **0** | — | exactly |
| `wt` | **0** | — | exactly |

So the two columns that were missing are the two that cost nothing to add, and the box is the one
that catches the cone. Volume keeps a relative tolerance because the renderer genuinely moves it on
boolean-heavy solids, and gains a second condition — `f"{v:,.1f}"` must differ — because the cache
stores one decimal, so on the catalogue's smallest solid (29.3 mm³) the rounding of its own cached
value is worth 0.12% on its own. Running the generator with the new gate republished **exactly one
variant**, the cone, flagged `(vol, bbox)`; the other 92 were left untouched, so tightening three
columns costs no churn.

### The metric now has a reference value

DOC-3's note says it: *a measured metric nobody has a reference value for is a number on a page*.
The catalogue's four columns were a cache of themselves, and the render tests that would have
checked them skip in CI, where there is no CAD binary. The closed form above needs no binary, so
`tests/test_the_spec_sheet_metrics_have_a_reference.py` holds all three cylinder-family rows —
`shapes3d-cylinder`, `shapes3d-cone` and `shapes3d-chamfered-cylinder` — against the library, in
CI, on both the cached numbers **and** the committed STL's bytes.

Against `origin/main` it fails on **2 of 8** and both are the cone; the plain cylinder, the
chamfered cylinder and the two controls pass. That is the shape of a check that found a defect
rather than one that rejects everything.

### The controls

| | asserts | and would fail if |
|---|---|---|
| `test_the_superseded_cone_numbers_were_the_pre_t130_chamfer` | the old profile reproduces 2,902.4 and 20×19.890438×20 | the renderer had moved rather than the code |
| `test_the_reference_would_see_a_rim_that_moved` | a rim 1% in fails both columns | the closed form were insensitive to the thing T130 changed |
| `test_the_old_gate_is_what_let_the_cone_through` | triangles and volume at 5% report nothing on this cone | the change to the gate were not the change that matters |
| `test_the_gate_does_not_republish_on_the_noise_it_was_measured_against` | the two re-tessellated gears and the worst volume noise all stay put | the tightened gate churned on the renderer's own repeatability |
| `test_the_gate_sees_each_column_on_its_own` | each of the four columns is enough by itself | `bbox` or `wt` were still unconsulted |

### Found and not fixed

* **`gears-bevel` publishes 3,400 triangles and renders 3,440**, and `gears-herringbone` 8,700
  against 8,680. The solids are identical — volume to seven digits, box to the micron — so the
  triangle column is a sample of a measurement the renderer does not reproduce. The gate tolerates
  it on purpose; there is no number to correct it to.
* **The closed form covers the cylinder family only.** It is exact because a `cyl` is one profile
  revolved, and the other 90 variants are booleans, lofts and hand-written meshes with no such
  form. A reference for those needs the library's own `VNF`, measured the way `stl_metrics`
  measures an STL — which is a bigger piece of work than this and worth doing deliberately, not as
  a footnote to a bounding box.
  *Closed by [T144](#t144--the-reference-for-the-other-ninety-and-where-a-letter-comes-from-),
  which did exactly that for all 93 rows and found it cost 7 seconds of test time: the `pythonscad`
  wheel is in CI even though the app is not, so the solids build in-process and mesh through
  `Solid.vnf()`. It also found that this task's own `bbox` gate could not compare its own column —
  7 axes in the catalogue sit exactly on a .5 rounding boundary.*
  **So DOC-3 stays `reviewed`, not `enforced`:** three rows of 93 is
  part of a rule and not the rule, and nothing in CI can check the half DOC-3 actually states —
  that the catalogue was rendered through the real binary. The registry's statuses are binary, so
  the test is named in DOC-3's note rather than in its `enforced_by`.

## T144 — The reference for the other ninety, and where a letter comes from ✅

**Requirement:** SPEC DOC-3 (the catalogue reports *measured* metrics), SPEC C-8 (anything that
can produce a mesh can produce a `VNF`, measurable with no CAD runtime), SPEC S-51 (builders
delegate), SPEC B-10 (**new** — fonts come from the host, on both backends), SPEC E-2/E-4 (the
message is the fix).

T143 held three catalogue rows against the library with a closed form, and recorded why it could
not reach the rest: *"the other 90 variants are booleans, lofts and hand-written meshes with no
such form; a reference for those means measuring the library's own `VNF` the way `stl_metrics`
measures an STL, which is deliberate work rather than a footnote."* This is that work. It took
7 seconds of test time, and finding that out first is most of what it cost.

### The reference: 93 rows, no CAD app

The `pythonscad` **wheel** is a test dependency and is installed in CI (`pip install -e '.[test]'`);
the **app** is not. So every catalogue expression can be built in this process and meshed through
`Solid.vnf()`, and measured with the same four rules `tests/render_stl.py::stl_metrics` applies to
an STL. `tests/test_the_catalogue_is_the_mesh_the_library_builds.py` does that for all 93, taking
the variant table from `docs/_specgen.py` itself so the reference cannot quietly stop covering a
row somebody adds.

It is a second mesh of the same solid by a different route — built from **today's** library rather
than from bytes committed months ago, with no STL export, no float32 round trip and no
`--backend Manifold`, measured by pybosl2's own `VNF` methods rather than by the harness's STL
reader. What it is **not** is independent of the CSG kernel: most of these solids are booleans and
the same kernel evaluates them either way. It answers the question the catalogue actually got
wrong, which is whether the published numbers are still this library's.

| column | variants that agree | worst disagreement | how it is compared |
|---|---|---|---|
| `bbox` | **93 / 93**, every axis | **3e-6 mm** — the STL's float32 quantum | each axis against the cache's *unrounded* extents, at a relative 1e-6 |
| `vol` | 93 / 93 | 0.0035% (`gears-helical`) | the looser of 0.05 mm³ and 0.1% |
| `wt` | 90 / 93 | the three wire bundles | exactly, with the three declared and their reason re-measured |
| `tris` | 89 / 93 | 5.4% (`walls-thinning-triangle`, 74 against 78) | 10%, as a sanity bound and not as a reference |

**The box is much the strongest of the four, and that is the fix below paying for itself.** Once
the cache carries the unrounded extents there is no reason to compare the three printed integers,
and the question becomes *is this the same box* rather than *does it round the same way*: the
library's mesh and the committed STL agree on **every axis of every variant to 3e-6 mm**, which is
not a coincidence but the limit of the file — an STL stores each coordinate as a float32, whose
24-bit mantissa quantises 96 mm at about 1e-5. The cone's defect was 0.66 mm, four orders of
magnitude outside it. An entry written before this task has no extents and falls back to the
printed integers at half a millimetre, which has its own test and is visibly the weaker of the
two: it would pass a solid built 0.4 mm narrower than the one published.

The volume allowance is the looser of the two on purpose: the column is published to one decimal,
which on the catalogue's smallest solid (`screw_drive-phillips`, 29.3 mm³) is worth 0.12% all by
itself, so a pure relative tolerance would be measuring the rounding. 0.1% leaves a factor of 28
over the worst real disagreement and sits a factor of 17 inside the cone's 1.679%.

`tris` is not treated as a reference and is not one. The app re-triangulates what it is handed, so
the two routes genuinely count different triangles for one solid: `walls-thinning-triangle` 74
against 78, `walls-sparse-cuboid` 346 against 338, `walls-sparse` 564 against 568,
`gears-herringbone` 8,700 against 8,680, and the other 89 identical. T143 measured the same
irreproducibility between two *app* renders.

**The control is the pre-T143 tree.** The same file, run against `5aaab9e8`, fails on
`shapes3d-cone` and on nothing else:

```
shapes3d-cone (cone(height=20, radius1=10, radius2=3, chamfer=1)) no longer matches its published row:
  vol: published 2,902.4, library builds 2,853.6683 (1.6790% out)
  bbox: published 20×20×20, library builds 19×19×20 ([19.3393, 19.2334, 20.0])
```

So the reference would have caught, on the first CI run after T130, the discrepancy that sat in
the catalogue for four days and was found by accident. It also fails there on `screw_drive-hex`,
for the second finding below.

### The three disagreements are a weld, not a defect

A `WireBundle` is hex-packed: its wires are separate closed tubes that *touch*.
`VNF.is_watertight()` reads face indices, so it sees several closed shells and says closed; the
app's boolean union welds them, and a weld along a tangency leaves edges incident to **four**
faces, which `stl_metrics` correctly reports as open. This is the half of T134's disagreement that
was never a bug — two meshes, not two rules.

The exception is pinned by the distinction rather than by the variant names, because T134's fixed
bug looked identical from here: a *degenerate* triangle also turns a closed edge into a four-face
one, and a plain `cone()` had 120 of them. The committed STLs are re-measured and carry **no**
degenerate triangle and 441, 196 and 196 four-valent edges respectively. `wiring-1` is the
control: one wire has nothing to touch, and it is published watertight.

### Found and fixed on the way: the gate could not compare its own column

T143 made `bbox` an exact string comparison on the strength of *"no variant in the catalogue moves
it between runs"*, which was true of two app renders and is not a safe rule. The column rounds each
extent to a whole millimetre, and **7 axes across 4 variants sit exactly on a .5 boundary**:

| variant | axes on the boundary |
|---|---|
| `tripod_mounts-rc2-all` / `-bot` / `-none` | y = 52.5, z = 10.5 |
| `linear_bearings-housing` | z = 24.5 |

`round()` breaks that tie to even on the *exact* float, so the committed STL's 10.5 prints **10**
while the same plate meshed in-process measures 10.500000000000004 and prints **11** — a move of
4e-15 mm changing the published figure by a millimetre, and three STLs republished for nothing the
next time the kernel reassociates an addition. `metrics.json` carries the unrounded extents now,
beside the string they are rounded from; `metrics_moved` compares the numbers with a 1e-4 mm floor
and keeps the printed value as the second condition, which is the pairing the volume column
already had for the same reason. `format_bbox` is the one place that knows the format. An entry
written before T144 has no `size` and falls back to the string, which has its own test.

### Found and fixed on the way: the one call a part would not delegate

Of the catalogue's 93 expressions exactly one does not end in `.shape` — `hex_mask(size=3, l=10)`,
where `hex_mask` is an alias for the `HexDriveMask` **class** — and it was the only row the
reference could not measure at all: `AttributeError: 'HexDriveMask' object has no attribute 'vnf'`.

`Buildable` delegates `show`, `export` and `bounds` to a part's shape and did not delegate `vnf`,
so `part.vnf()` raised on all 48 parts that mix it in while `part.shape.vnf()` worked. That is
precisely the reach inside that S-51 exists to remove, on the one call that *measures* rather than
displays, in a mixin whose `export` was already meshing internally to validate what it writes. One
method on the mixin fixes it for all 48; the test compares `part.vnf()` to `part.shape.vnf()` so
the delegation cannot be satisfied by a method that returns something else, which is the C-14a
failure in a different costume.

### Fonts: where a letter comes from (SPEC B-10, new)

2-D `text()` builds on the SDF backend as of PR #361, by reading PythonSCAD's glyph contours and
assembling them into a field. That makes `text()` the one façade shape whose geometry pybosl2 does
not define, and three consequences were specified nowhere.

* **It is the only SDF *constructor* that needs the CSG runtime.** The backend's other two reaches
  into `pythonscad` are the mesh door (`frep`) and the render-time bake (`polyhedron`), both on the
  way *out*. `tests/test_fonts_come_from_the_host.py` scans `pybosl2/sdf/` for `native(...)` and
  holds the list to those three with a reason each, the way T135's ratchet holds `to_csg()`.
* **The two backends agree on text exactly**, not up to tessellation: `text("AB", size=10)` is
  19.7222 × 10.7639 on both, because the second reads the first's outlines. Asserted to the digit,
  which is stronger than PAR-5 asks for — a glyph has no tessellation to differ in, so an inexact
  agreement here would mean one of the two had started drawing its own letters. The control is that
  the SDF side really is a field (`SdfShape2D`, not the native shape the outlines arrived in).
* **An unknown font name does not raise.** The engine substitutes, silently:
  `font="Totally Not A Font 12345"` comes back 18.29 × 10.099 against Liberation Sans's
  19.7222 × 10.7639, 7.3% narrower, with nothing in the result to say so. So `font=` is the one
  argument in the library where the same call builds different geometry on two machines. There is
  no portable way to enumerate a host's installed fonts, so §9's error contract cannot reach it:
  documented (B2-4) in all four `font:` docstrings, and pinned here so it cannot change by
  accident.

**What was actually wrong was the message.** `native()` raises `BackendRuntimeMissingError` on
behalf of the backend it belongs to, so a caller inside `use_backend("sdf")` with no `pythonscad`
installed was told:

```
the 'csg' backend needs 'pythonscad', which is not installed. Install it with the PythonSCAD app,
or `pip install pythonscad`, or build on the other backend with `use_backend(...)`.
```

Naming a backend they had not selected, and offering as the remedy the one thing they had just
left — which reads the same font engine anyway. It now says:

```
the 'sdf' backend needs 'pythonscad' for the glyph outlines text() is built from, which is not
installed. Install it with the PythonSCAD app, or `pip install pythonscad`. Switching backends
will not help: 'pythonscad' is what supplies this on both.
```

The exception takes `needed_for=` and `shared=`; the CSG message is byte-identical to before and a
test holds it that way, because for every shape that is *not* text the other backend genuinely is
a way forward.

### Found and not fixed

* **`tris` has no reference and this task does not give it one.** The app re-triangulates, so the
  published count and the library's face count are different quantities for four variants. The
  10% bound says "the same mesh to the same order" and nothing more.
* **Three of the 51 discovered parts are not `Buildable` at all.** `SpurGear2d`, `Rack2d` and
  `TorxMask2d` declare `shape` and a `show` of their own and have no `export`, `bounds` or `vnf`.
  `vnf` is right to be absent on a 2-D profile; `bounds` and `export` are an S-51 gap on the 2-D
  side, and closing it means deciding what a 2-D part's `export` writes, which is a decision and
  not a delegation.

  *Closed by [T147](#t147--the-way-out-for-something-flat-), and the sentence above was the whole
  obstacle: the decision could not be made while SPEC S-54 listed SVG as "a CAD kernel's own
  format", because the only export the spec then allowed a flat part was a refusal. A flat part
  writes a drawing. `vnf` stayed absent, for the reason given here.*
* **DOC-3 still stays `reviewed`, for a narrower reason than before.** The measured-metrics half is
  now checked for all 93 rows in CI. What no test in CI can check is the clause about the
  *binary* — nothing asserts that the committed STLs came from the real app — and a test covering
  part of a rule is not the rule.
* **The reference shares the CSG kernel with the renderer.** It is a different process, a different
  mesh path and a different measurer, and it tracks the library where the cache does not; it is not
  an independent derivation of 53 parts' geometry, and nothing short of one would be.
* **`text3d`'s reason for being CSG-only went stale when 2-D text landed, and the reason is all
  that was corrected.** Four places said `text3d` is CSG-only because *"it renders a font, which
  the SDF backend has no equivalent for"* — `pybosl2/regions.py`, `pybosl2/path2d.py`,
  `tests/test_neutral_geometry_is_not_gated.py` and `spec/layers.toml`'s `regions -> shapes3d`
  capability edge. PR #361 made that false: the SDF backend builds 2-D `text()` from the same
  glyph outlines, and `text("AB").linear_extrude(3)` is already an `SdfSolid` of
  19.7222 × 10.7639 × 3.0, measured. So `text3d` on the field is **unwritten work, not an
  impossibility**, which is PAR-3's "an entry that becomes implementable MUST be removed from the
  list" arriving on an entry that is not in the list. The four reasons now say what is true. The
  refusal itself stands, and deliberately: putting `text3d` on the façade is a decision about what
  `pybosl2.solid` means — T53 recorded that `pybosl2.solid` is *by design* only what both backends
  expose, with 22 CSG-only names exported outside it — and that is the user's call, not a port.
  The capability edge stays architecture on the strength of its façade clause, which is untouched.

  *Closed by [T145](#t145--where-a-letter-comes-from-on-the-other-backend-), which took that
  decision the other way: `text3d` is a façade constructor built by both backends, the four
  corrected reasons are three sentences gone and one rewritten, and the capability edge went with
  them.*

## T146 — The letters follow the path, on the other backend ✅

**Requirement:** SPEC PAR-1 (anything expressible as a field is available on the SDF backend, with
the same name and the same meaning), PAR-4 (one rule, not two spellings of it), B-10 (fonts come
from the host, on both backends), A-10 (a geometry type reaches *down* to the façade).

**The estimate was the thing to check first.** T145 closed `text3d` and left `path_text` with a
note: *"now the same kind of unwritten, with a route that exists and real work on top of it — cut
points along the path, a frame per glyph, `top=`/`normal=` broadcasting."* All three are real.
None of them is a backend's work. Where a letter goes is a question about a **path** — cut it at
each glyph's running centre, read the tangent and the normal there, project the tangent off the
up-direction so a climbing path still carries upright letters, complete a frame from the two axes
— and a path is backend-neutral. Only two steps belong to a backend: turn a character into a 2-D
shape, and extrude it.

So the shape of the work was not "port seventy lines again" but "find out how little of the
existing port is CSG's". The answer, measured by writing it:

| Piece | Where it went | Size |
|---|---|---|
| validation, in BOSL2's order | `_helpers._refuse_bad_path_text` | 1 function, shared |
| widths, kerning, running centres | `_helpers._letter_run` | 1 function, shared |
| the per-glyph frame | `_helpers._glyph_frame` + `_helpers.frame_map` | 2 functions, shared |
| cut points, broadcasting, the plan | `_helpers.plan_path_text` | 1 function, shared |
| make a glyph, extrude it, place it | each backend's `path_text` | **13 lines each** |
| the door | `pybosl2.solid.path_text`, two `@overload`s | 1 façade entry |

`pybosl2/shapes3d/extrusions.py` went from 1 over-long function to **0** as a side effect: its
`path_text` was the long one, and the layout left it by being needed twice rather than by being
split to fit.

**The route was the same decision T145 made, for the same reason.** A façade constructor with a
backend constructor behind each side, not a branch inside `pybosl2.shapes3d` — a function in a CSG
module returning an `SdfSolid` is the A-6 defect this campaign keeps removing. The CSG constructor
keeps its `@backend_only("csg")` guard and still refuses when reached directly under
`use_backend("sdf")`.

### What the two backends agree on

Fourteen argument combinations, each exercising one option, built through the façade on both:

| Measure | Result |
|---|---|
| both box corners, rows with axis-aligned frames (10 of 14) | **equal to 9 decimal places** |
| every CSG mesh vertex against the SDF field, all 14 rows | worst **2.0e-15**, 11 rows ≤ 1.2e-16 |
| the three rows with no matrix product to round | **5.6e-17** |
| 2-D path, flat letters, both backends | equal to 7 decimal places |
| `center=True` lead-in on an 80mm path with 24mm of text | **28.0mm** on both, exactly |

The pointwise figure is the one that covers everything, because **a turned glyph's `bounds()`
cannot be compared across backends**: an SDF shape's box is the domain the field is meshed over,
and `multmatrix` recomputes it as the transform of the *old box*, so for a glyph on a diagonal it
is the rotated construction domain — wider than the solid, and conservative rather than wrong
(PAR-5). `text3d(spin=30)` showed the same thing in T145; the difference here is that a frame per
glyph means most rows have one.

The residue above zero is rounding in a 4×4 product, not a surface difference, and the split
across the rows says so: the rows whose frames are axis-aligned read 1.1e-16 and the bent ones
read 2.0e-15. `text3d` reads 5.6e-17 plain and 3.6e-15 spun, which is the same split.

### An advance width is not an ink width

T145 recorded that the per-glyph advance widths were *"available from each glyph's own `text2d`
box"*. They are not, and the gap is not rounding:

| glyph at size 8 | advance | ink width |
|---|---|---|
| `a` | 6.5778 | 5.2778 |
| `I` | **2.9000** | **1.2333** |
| `W` | 11.3445 | 11.0555 |
| space | **3.7000** | **0.0000** |

An advance width is how far the pen moves and includes the side bearings. A space has an advance
and no ink whatsoever, so a layout computed from the outlines already in hand would stack every
space onto its neighbours. `path_text(textmetrics=True)` therefore needs the font engine a second
time, for a **measurement** rather than for geometry.

**That forced a decision on B-10 rather than a satisfaction of it.** T145 had written the clause
*"a text constructor added to that backend MUST reach the font engine through this one rather than
adding a second reach of its own"*, and `letter_advances` cannot. Two answers were available:
refuse `textmetrics=True` on the SDF backend and record an option gap (`OPTION_GAPS` has been
empty since T63 and a row needs a spec item), or widen the door. Widening it is right, and the
honest form of the widening is that the door was never really a *function*: what matters is that
the SDF backend's dependency on `pythonscad` stays in one place with one error shape, and that
only one of the reaches returns geometry. So B-10 now says **every reach into the font engine
lives in `pybosl2/sdf/shapes2d.py`**, declared with its reason, with exactly one constructor among
them — `letter_advances` sits beside `text2d`, re-raising the same `shared=True`
`BackendRuntimeMissingError` that names the backend the caller selected rather than the one they
left (E-2, E-4). The ratchet caught the undeclared reach on the first run, which is what it is for.

### Three checks that were wrong before this task touched them

* **PLAN T-6d's carve-out had never been implemented, and the first thing to use it was
  refused.** The statement reads *"The only unions a public return may carry are ones the caller's
  own input selects — a façade returning `Flat` or `Solid` by dimension — and even those need
  `@overload` so the checker can narrow"*. `pybosl2.solid.path_text` is exactly that: 2-D geometry
  for a 2-D path, a solid for a 3-D one, as BOSL2 does it. The guard saw a union return plus three
  `bool` parameters (`reverse`, `center`, `textmetrics`) and called it a flag. The fix is the
  second half of that sentence, not an allowlist: the guard reads the `@overload` stubs and exempts
  a union whose arms are each an overload's declared return. **Negative control:** deleting the two
  stubs brings the refusal straight back.
* **T-6d's statement named the wrong file.** It pointed at `tests/test_exports.py`, where the guard
  was planned, rather than `tests/test_code_hygiene.py`, where it was written. Nothing could see
  it — `tests/test_requirements.py` checks that `enforced_by` paths exist, and a test named in
  prose is not an `enforced_by` entry.
* **`tests/test_the_backends_build_the_same_solid.py` claimed more than it measured.** Its 1e-6
  budget carried the comment *"every shape above measures exactly 0.0 against it"*. 20 of 23 rows
  do; the rest read `onion` 3.2e-9, `pie_slice` 2.6e-9, `torus` 3.3e-10, the plain cylinders and
  `teardrop` 8.9e-16. Four orders of headroom either way, so the budget is unchanged — what
  changed is that the comment no longer claims something sharper than the suite.

### One rule was already written twice

BOSL2's `frame_map()` — the axis completion every glyph is turned by — existed as a public
`pybosl2.skin.frame_map` **and** as a private copy in `pybosl2/shapes3d/extrusions.py`, identical
down to the completion order, and placing glyphs on a second backend would have made three. One
spelling now, `pybosl2._helpers.frame_map`, with `skin.frame_map` as the public name for it. The
nine `assert`s the `skin` copy narrowed its own locals with went with the move: completing the
third axis from the two that are present needs no narrowing, and PLAN E-P2 keeps `assert` to
internal invariants. Fewer than two axes now raises `Bosl2ValueError` naming the fix, where the
old code would have raised `AssertionError`.

### A message that sent the caller to a parameter that refuses them

`path_text` with neither `lettersize=` nor `textmetrics=True` used to raise *"this build has no
textmetrics, so the letter widths cannot be measured — pass size= as a list of per-character
widths"*. Both halves wrong: the build has textmetrics and the caller had not asked for it, and
`size=` refuses a list under its own name two checks earlier — so following the advice produced a
second error. It now names both ways out, and `tests/test_validation_messages.py` pins the new
wording with a comment saying what it replaced.

### Checks added

`tests/test_the_letters_follow_the_path.py` (65 tests), plus three rows in
`tests/test_the_backends_build_the_same_solid.py`, one in `tests/test_backend_matrix.py`, the
`@overload` exemption in `tests/test_code_hygiene.py`, the module claim in
`tests/test_fonts_come_from_the_host.py`, and the citation map there widened from six constructors
to nine — `path_text` takes `font=` on both backends and on the façade, and all three of those
files already held a `text3d`, so a map of one name per file had room for only one of each pair.

### A threshold that was a statement about a machine's fonts

The compose test's "did this measure anything" guard asserted that more than 20 grid points landed
inside a glyph. It read 15 in CI, where the installed fonts are not the ones here — so the guard
was a claim about which font the host substituted, dressed up as one about geometry, in the file
whose own first test is that the letter widths come from the host (B-10). The two claims that
matter had passed on all three Python versions; only the guard failed.

Corrected in two ways rather than by moving the number. The sample is denser and better placed —
capitals, with the path set at the bottom of the sampled band, so there are no descenders to miss
and the cap height is much the same whatever is substituted (3,297 points, 102 inside letters and
2,458 in plain plate, against 1,027 and 15 before). And the guard no longer counts: it asserts
both sets are non-empty and that the plain-plate set is the larger, which holds for any font,
because three glyphs cannot hollow out an 80×24 plate. `tests/test_a_letter_builds_on_the_field.py`
had settled on `any()` for the same test in T145; the count was this task's own addition.

### Found and not fixed

* **Two more spellings of `frame_map` remain, and they are not the same rule.**
  `_helpers.frame_map4_yz` re-orthogonalizes (`unit(cross(...))` twice) rather than taking a plain
  cross product, and `Turtle3D._frame_map` is a two-axis form with its own pre-rotation. Merging
  either would move geometry, so they are recorded rather than collapsed.
* **`path_text` has two required arguments**, against SPEC §3's "at most one". Unchanged by this
  task — BOSL2's signature is `path_text(path, text, ...)` and neither can be derived from the
  other — but it is the same shape of departure `path_sweep` has and it is not written down
  anywhere as a decision.
* **The façade's `size=` refusal is less specific than the backend's.** Reached through
  `pybosl2.solid.path_text`, a `size=[5]` or `size=[5, 5, 5]` is caught by
  `refuse_bad_dimensions`'s generic message before the constructor's own *"size= is one number for
  the whole string; per-character widths go in lettersize="* can fire. `size=[5, 5]` still gets the
  specific one, because a 2-component size is legitimate elsewhere. A general problem with
  `refuse_bad_dimensions` running ahead of a constructor's own checks, not a `path_text` one.
* **An unknown font still substitutes silently** (B-10), now in nine places rather than six.
* **`path_text` on the SDF backend has no `res=` on the façade path for the 2-D case**, in the
  sense that a flat result's sampling resolution is the one its glyphs were built at; nothing
  measures whether that is the right default for a 2-D shape that will be extruded later. The same
  is true of `flat.text` and was not introduced here.

## T145 — Where a letter comes from, on the other backend ✅

**Requirement:** SPEC PAR-1 (anything expressible as a field is available on the SDF backend, with
the same name, the same argument names and the same meaning), SPEC B-10 (fonts come from the host,
on both backends), SPEC A-10 (a geometry object reaches geometry through the façade), SPEC PAR-4
(equivalent options, not just equivalent shapes), SPEC G-1 (a façade constructor taking a family
accepts its group).

T144 closed with this, under "found and not fixed":

> `text3d` on the SDF backend is now **unwritten work rather than an impossibility**, and putting
> it on the façade is a decision about what `pybosl2.solid` means (T53), not a port.

This is that decision, taken the other way, and the writing it turned out to need.

### The part that was a decision

T53 recorded the rule that kept `text3d` out of the façade: **`pybosl2.solid` is by design "the
primitives *both* backends expose"**, with 22 CSG-only names exported top-level outside it. While
only one backend could build a letter, adding `text3d` would have made the façade mean something
else — so the rule is why the refusal was right for three tasks, and the same rule is why `text3d`
belongs there now. Nothing about it needed changing; it needed applying to a fact that had moved.

The symmetry settles where: 2-D `text()` took exactly this route when PR #361 gave the field
glyph outlines — `pybosl2.flat.text` is a façade constructor that dispatches, not a CSG one with a
guard. 3-D text is the same shape extruded.

### The part that was writing

| piece | what it is |
|---|---|
| `pybosl2/sdf/shapes3d.py::text3d` | `text2d(...)` extruded to *height* and placed by `_place` — 13 lines of body |
| `pybosl2/_helpers.py::text_placement` | the anchor→`halign`/`valign` rule, shared by both constructors instead of derived twice |
| `pybosl2/solid.py::text3d` | the façade entry, with `placement=` (G-1), listed in `_SHARED_3D` |
| `pybosl2/__init__.py` | `text3d` resolves to `pybosl2.solid` rather than `pybosl2.shapes3d` |

The CSG constructor keeps its `@backend_only("csg")` guard and its loose BOSL2 spelling: it is the
backend's door, reached through `construct("text3d")` like every other shared shape, and reaching
it directly from inside `use_backend("sdf")` still hands back something that cannot combine with
its surroundings and still says so (B-4). The signatures are identical parameter for parameter, so
`tests/test_option_parity.py` reads zero in **both** directions with no entry added to either list.

**`text_placement` is the piece worth naming.** The anchor's X and Y components choose the
typographic alignment — T39 moved that out of an `anchor: str = "baseline[-1,0,-1]"` default and
into the anchor language — and it is not geometry either backend derives. Two constructors
deriving it separately is two spellings of one convention, which is the shape of defect PAR-4
calls a missing *translation*: the parity figure reads zero while the two drift. One function,
called by both, with the legacy string form still read in the one place that has to.

### The measurement

| what | figure |
|---|---|
| box corners, CSG against SDF | **identical to the digit**, both corners, over 14 argument combinations |
| `text3d("AB", size=10, height=3)` | `(0.1806, -0.0278, 0.0)` to `(19.9028, 10.7361, 3.0)` on both |
| CSG mesh vertices against the SDF field | **238 of 238 at 0.00000000**, plain, spun 30°, oriented onto +X |
| the engraved plate | 2,997 grid points, material gone inside every glyph and kept outside |

**The pointwise figure is sharper here than for any other shape in the library, and the reason is
worth keeping.** `tests/test_the_backends_build_the_same_solid.py` asks whether any vertex of the
CSG mesh escapes the SDF field, and reads *zero outside, something negative inside* for all 23
solids it covers — the inside figure being faceting, since a tessellation of a curved surface
inscribes it (a rounded cylinder measures 0.2087 in at the default `fn`, then 0.0990, 0.0255 as
`fn` doubles). Text reads **zero on both sides**: the font engine tessellated the outline before
either backend saw it, so there is no curve left for a facet to cut the corner off. Three rows,
because `text3d` places by a *nominal* `[size, size, height]` box rather than by the glyphs' own
extent and each backend applies offset-then-spin-then-orient in its own idiom (PAR-5) — and `"Ag"`
rather than `"AB"`, so a row that confused the baseline with the bottom of the box could not read
zero.

**Options are checked by what they do, not by what they declare.** A parameter-list comparison
proves both constructors *accept* `spacing=`; it would pass just as happily if one accepted it and
dropped it, and no box or tolerance would show that, since the plain form is identical. So every
option gets a value that moves the geometry and the move has to happen on both backends —
fourteen rows, one per option, a row that cannot move it on this host's font engine skipping
rather than passing quietly.

### Three recorded limits that were one gap

Each had been written down as a thing in its own right. All three closed by writing the
constructor, and none needed a line of its own.

* **The vertex labels.** `Region.debug_region(vertices=True)` and `Path2D.debug_polygon(vertices=True)`
  draw their outline through the façade and numbered it with `text3d`, so they refused the labels
  on one backend (`_helpers.refuse_text_labels`, T53's per-option refusal). Both take `text3d`
  from the façade now, the refusal and its helper are **deleted**, and the result stays on the
  active backend — asserted on `.backend`, not on "is not None", because a helper handing back a
  `CsgSolid` from inside `use_backend("sdf")` is the A-6 defect the refusal was protecting against
  and is worse than refusing.
* **The capability edge.** `regions -> shapes3d` sat in `spec/layers.toml`'s `capability_edges` —
  upward imports that buy something — on the strength of the façade clause alone (T144 had already
  removed the font clause). What it bought no longer needs buying: the row is gone, `regions -> solid`
  and `path2d -> solid` are `facade_bridges`, and **`path2d -> shapes3d` left `allowed_deferred`**
  as well, `text3d` having been the only runtime reason either module reached a shape package.
  Four capability edges to three.
* **The group partition.** `tests/test_group_coverage.py` recorded "19 of 19 façade solid
  constructors accept `placement=`, and none of the nine `@backend_only("csg")` constructors that
  take the same three do", naming `text3d` among the nine. It reads **20-to-0 and eight** now, and
  the partition did not bend to accommodate it: a façade constructor taking `anchor`/`spin`/`orient`
  accepts the group, so gaining a façade entry means gaining `placement=`.

### Found on the way: a citation nothing could check

PR #365 added SPEC B-11 (the SDF backend's tree and bounds optimisation) and renumbered **three of
`text2d`'s `SPEC B-10` citations onto it** — including the sentence *"this is the one SDF
constructor that needs the CSG runtime"*, which is B-10's central claim and says nothing about
expression trees. Both ids exist, so `tests/test_requirements.py` (every registry id reaches the
prose) and `docs/_reqgen.py --check` (the documents regenerate) both pass. I found it by reading
the file I was working in, which is not a method.

What makes it checkable without comparing prose to prose is that B-10's **subject is narrow enough
to name**: `font=` is the one argument in this library whose value cannot be validated, so every
constructor that takes it is a constructor B-10 is about. There are six — text exists once per
backend plus once on each façade — and each is now required to cite it
(`test_every_text_constructor_cites_the_requirement_that_governs_its_font_argument`). Run against
the three renumbered citations: it fails on `pybosl2/sdf/shapes2d.py`. The comment form of the
same slip is not reachable from a docstring scan and was corrected by hand; the test says so.

**This is the generalisation worth taking from it:** a requirement that governs a *parameter* can
require its citation, where one that governs a shape cannot.

### Found and not fixed

* **`path_text` is still CSG-only**, and it is now the same kind of unwritten as `text3d` was. It
  needs per-glyph advance widths, which it takes from `native("textmetrics")` — and an SDF route
  cannot: B-10 now says a text constructor on that backend reaches the font engine *through*
  `text2d`, so the widths would come from each glyph's own `text2d` box. That is available; what
  makes this a different job is the rest of it — cut points along the path, a frame per glyph, and
  `top=`/`normal=` broadcasting. Not a footnote, and not this task.

  *Closed by [T146](#t146--the-letters-follow-the-path-on-the-other-backend-), and the estimate
  above was wrong twice. The three things it called "the rest of it" are arithmetic about a path,
  which is backend-neutral, so they became one shared helper rather than a second port. And the
  widths are **not** available from each glyph's `text2d` box: an advance width includes the side
  bearings, so a space advances 3.700 and inks nothing. That sentence is why B-10's one-reach
  clause is now a claim about a module rather than about a function.*
* **The nominal box is `[size, size, height]` on both backends**, which is not the glyphs' extent:
  `text3d("AB", size=10)` measures 19.72 across and anchors as though it were 10. Both backends
  inherit it from the CSG constructor, so they agree exactly — the figures above would not change
  if it were wrong, and they do not say it is right. BOSL2 anchors text the same way; correcting it
  would be a behaviour change for every existing call and belongs in its own task if anywhere.

  *Wrong twice over, corrected in [T152](#t152--the-text-centres-where-it-says-). It does not
  "anchor as though it were 10": the box's X and Y are never applied —
  `_anchor_offset_box3(..., [0, 0, av[2]])` zeroes them — and neither backend attaches a nominal
  size at all, so `bounds()` has always reported the real ink, 19.722 × 10.764 × 3.0 on both. And
  "BOSL2 anchors text the same way" was a guess: `text.scad` translates the anchor into the font
  engine's `halign`/`valign`, which is what this port already did. What was actually missing is
  BOSL2's `atype=`/`center=`, without which text could not be centred vertically at all.*
* **An unknown font still substitutes silently** (B-10), now in six places rather than five.
* **The three 2-D parts** `SpurGear2d`, `Rack2d` and `TorxMask2d` still do not mix in `Buildable`
  (T144's leftover): no `export`, `bounds` or `vnf`. *Closed by
  [T147](#t147--the-way-out-for-something-flat-): they mix in `Buildable2D`, which is that surface
  minus `vnf` over a 2-D drawing writer.*
* **SPEC §12.2's layering row had already gone stale** in a way this task had to correct to touch
  it: its last cell listed the remaining capability edges as `path2d`/`path3d -> miscellaneous` and
  `regions -> shapes3d`, having never been updated when T133 added `skin -> sdf`. It names all
  three minus the one that closed here.

## T147 — The way out for something flat ✅

**Requirement:** SPEC S-51 (builders delegate — `show`, `export`, `bounds`, `vnf` from one mixin,
not per class), S-53 (there is a way out of the library), S-54 (export is pure where it can be),
S-2b (one box type, one meaning), PLAN O-1c (a mixin is inherited or it is deleted).

**The gap was two tasks old and it was never a delegation problem.** T144 found that three of the
51 parts — `SpurGear2d`, `Rack2d`, `TorxMask2d` — mix in nothing: each spells out its own `show`
and has no `export` or `bounds`. It recorded the reason it was leaving them: *"closing it means
deciding what a 2-D part's `export` writes, which is a decision and not a delegation."* T146
carried the same bullet forward unchanged.

The decision is that a flat part writes a **drawing**, and the reason it had stalled is that the
spec forbade the only sensible answer. S-54 listed `SVG out` as "a CAD kernel's own format" beside
3MF and AMF, so the only export a flat part could have had was a refusal — while
`pybosl2/svg.py` had been *reading* SVG into real outlines since T15, on a hard dependency. An
SVG of closed rings is text. It is no more a kernel's format than the ASCII STL this library
already writes, and a misclassification in the spec had become a missing feature in the library.

| Piece | Where it went | Size |
|---|---|---|
| the ring writer, and what a drawable outline is | `export._write_svg`, `export._check_rings` | 2 functions |
| suffix → 2-D writer, and both cross-dimension refusals | `export.format_for_2d`, `export.format_for` | 1 new, 1 amended |
| the public entry point | `export.write_outlines` | 1 function |
| an outline is a way out | `Path2D.export`, `Region.export` | 3 lines each |
| the flat delegating surface | `parts._buildable.Buildable2D` | `show`, `export`, `bounds` |
| the three parts | `SpurGear2d`, `Rack2d`, `TorxMask2d` | 3 hand-written `show`s deleted |

`vnf` is still absent, and that is the answer rather than the omission: an outline has no mesh
until a caller gives it a height, so a `vnf()` here would have to invent a thickness. The
friendly form of that answer is the refusal — `part.export("gear.stl")` names `linear_extrude` —
and the mirror of it is a solid asked for a drawing, which names `projection()` rather than
picking a view direction. Neither half guesses; that is S-9's shape of answer applied to a
dimension mismatch.

**`SpurGear2d` keeps one override and it is the hook, not a copy.** Its bore is a second ring, and
a gear cut without its bore is the wrong part, so the mixin delegates all three calls to
`region()` — which `SpurGear2d` already had. The hole is therefore in `show`, in `export` and in
`bounds`, or in none of them, and the file carries both rings in **one** `<path>` element with
`fill-rule="evenodd"`, because nesting means "hole" only *within* an element. Two black rings as
two elements are a solid disc in any renderer.

### What the drawing says, measured

Every file the suite writes is read back through `pybosl2.svg` — a separate implementation of a
separate format, on the `svgelements` dependency — and compared against the outline that was
modelled:

| Measure | Result |
|---|---|
| points back, all three parts | **the same count, the same order, the same winding** |
| worst deviation, point for point, after undoing the reader's px scaling | **5e-9 mm** |
| what that residual is | the writer's `%.10g` coordinates, nothing else |
| the declared size against the part's own box | equal to 1e-6 mm (`width="72.94887535mm"`) |
| the reader's scale | **3.7795296 px/mm**, which is 96/25.4 to svgelements' digits |
| a bore, round-tripped | one polygon, **one interior** |
| the same part exported inside `use_backend("sdf")` | **byte-identical** to the csg file |

That last row is what makes this a pure-data writer in S-54's sense: ring points are data, so
nothing about writing them involves a backend or a runtime.

### The reader could not read what the writer wrote

The first drawing exported came back as an **empty region** from this library's own reader, and
the bug behind it is older and wider than the exporter. `_viewbox_geometry` built the clip
rectangle from the `viewBox` attribute's numbers, read out of the file text — while the rings
arrive from `svgelements` in **viewport** coordinates, the viewBox→viewport transform already
applied. Those are the same numbers only when the box starts at the origin *and* the root declares
no physical size, which is how this repository's one SVG fixture happens to be written.

| File | Area kept, before | After |
|---|---|---|
| `viewBox="0 0 20 10"`, no unit | 200 of 200 | unchanged |
| `viewBox="5 -12 20 10"`, no unit | **0 of 200** | 200 |
| `width="20mm"`, `viewBox="0 0 20 10"` | **200 of 2857 px², 7%** | 2857 |
| `width="20mm"`, box away from the origin | **0** | 2857 |
| a size and no `viewBox` | 200, unclipped | unchanged, deliberately |

Rows two and three are not corner cases: row three is every file Inkscape, Illustrator and
OpenSCAD write, and row two is any drawing whose box is not at the origin — which is every drawing
this exporter writes, because a part is centred on the origin. What clips is the **viewport**,
whatever the viewBox maps into it, so that is what the function returns now: `(0, 0, width,
height)` in resolved px, Y-flipped to match the rings. The three existing unit tests for the
function pass unchanged, including both degenerate-viewBox rows — `svgelements` resolves
`viewBox="0 0 0 100"` to a width of 0.0 and `"0 0 100 -1"` to a height of -1.0, so the
"not positive" guard still answers them.

### The controls

Four, each run and each firing:

| Control | What failed |
|---|---|
| clip to the raw viewBox numbers again | 3 of the 5 reader rows, plus the write-then-read test |
| one `<path>` per ring instead of one element | the even-odd structure test |
| `%.6g` coordinates instead of `%.10g` | all three pointwise rows, and the millimetre test |
| take `Buildable2D` off one part | 4 tests, including that part's whole surface |

### Found on the way: a part-discovery walk held together by a name

`tests/part_fixtures.py` excluded the mixin from its inventory by the literal name `"Buildable"`,
so `Buildable2D` was collected **as a part** the moment it existed, and three tests tried to build
its abstract `shape`. The rule the name was standing in for is the module: a part is never in a
private module. The walk skips `_`-prefixed modules now, which is one condition instead of a list
that would need a line per mixin.

### Found and not fixed

* **2-D *geometry* still has no `export`**, and S-53's "on any shape" is not true of a `Flat`.
  This is a wall rather than an omission, which is why the note went in the spec: a drawing is
  written from ring points, and a 2-D shape is the one form that cannot produce any — on the CSG
  side its rings are inside the native handle, and on the SDF side it is a field with no rings at
  all, the same wall `projection` meets (B-5). What is missing is a way back out of geometry, not
  a writer.
* **The reader returns px where it promises user units**, for any file that declares a physical
  size: an Inkscape drawing of a 210mm page comes back 794 units wide, 3.7795× too large, and the
  docstring's "the SVG's own USER UNITS" was true only for a unitless file. Corrected to say what
  is true, with the factor measured, and *not* fixed: undoing the root transform touches every
  ring producer in the module, and the stroke widths and `fs` sampling live in the transformed
  space too, so moving the coordinates without moving those would trade one inconsistency for
  another. It wants its own task, and a real Inkscape file as a fixture.

  *Closed by [T148](#t148--the-drawing-comes-back-in-millimetres-), which moved all three together
  for exactly the reason given here. The estimate held: the coordinates, the stroke widths and the
  `fs` threshold are one change, and the transform had to be taken from the parsed root rather than
  re-derived, because `preserveAspectRatio="none"` is genuinely non-uniform.*
* **Clipping still does not apply to a file with a size and no `viewBox`**, though a renderer's
  viewport clips there too (`overflow: hidden`). Kept, because `clip_to_viewbox` promises exactly
  what it is named and widening it would change what existing drawings import.
* **DXF is refused, and closing it is a dependency decision.** The writer is easy; the reason not
  to write one is that nothing in the dependency set can read it back, so the suite could not
  check it the way it checks every SVG. `ezdxf` as a test-only dependency would close that, and
  that is a call about dependencies rather than about geometry.
* **Three example artifacts are tracked in the repository by accident.** `bar.stl`,
  `bracket.stl` and `m6x20.stl` sit in the root, committed at some point by whoever ran the
  `export()` docstring examples — an example that exports leaves a file in the working directory,
  and nothing ignored them. T147's two (`gear.svg`, `plate.svg`) are in `.gitignore` now, with the
  three above named there as the reason. Untracking the existing three is a change to what the
  repository contains and belongs to whoever wants it gone.
* **`SpurGear2d.region()`'s docstring says a region "is CSG-only, as every region is"**, which is
  about using one as *geometry*; the object is backend-neutral data, and T147 just gave it a
  backend-free way out to a file. Left alone rather than reworded in a gear's docstring, but the
  sentence is now narrower than it reads.

## T148 — The drawing comes back in millimetres ✅

**Requirement:** SPEC S-41 (SVG import produces ordinary geometry, in the document's own units),
S-53 (there is a way out of the library — and back in).

**T147 recorded this one and gave the reason for leaving it**, which was that it could not be done
in halves: *"undoing the root transform touches every ring producer in the module, and the stroke
widths and `fs` sampling live in the transformed space too, so moving the coordinates without
moving those would trade one inconsistency for another."* That is still true. All three moved.

`svgelements` resolves the viewBox → viewport transform before it hands back any point, so
everything `pybosl2.svg` returned was in viewport px while its docstring had promised "the SVG's
own USER UNITS" since T15 — true only of a file that declares no physical size.

| What a caller got, for a file declaring millimetres | Before | After |
|---|---|---|
| an Inkscape A4 page, 190 × 277 of drawing | 718 × 1047 | **190 × 277** |
| a 2-unit stroke, 16 long | 7.56 wide, 60.47 long | **2 × 16** |
| a circle at `fs=2` | 97 points | **29**, as in the identical unitless file |
| the same drawing's area, 200 units² | 2857 px² | **200** |

The last row is the figure T147's own test table carried, as `200 * 3.7795296²`. It reads 200 now,
in all five of its rows, and the helper that undid the convention point by point is gone with it:
the exporter's round trip is **the identity**, 5e-9 mm of `%.10g` formatting and nothing else.

### Why the transform is taken and not derived

The obvious implementation — read the `viewBox` attribute, scale by viewport ÷ viewBox — is wrong
for one real case, and `preserveAspectRatio="none"` is it: a 40 × 10 mm viewport over a 20 × 10
viewBox scales X twice as hard as Y, and svgelements applies exactly that. The root's `Viewbox`
object carries the attribute, so `viewbox.transform(Viewbox("0 0 w h"))` is the transform that was
*actually applied*, non-uniform scale and letterbox translation included. Its inverse recovers a
file's own path coordinates **to the digit** — 1.0, 19.0, -11.0, not 0.9999 — in all nine root
spellings the table tests.

One consequence is better than it sounds: a stroke buffered in viewport space is a circle swept
along the path, and mapping that back through a non-uniform inverse gives an **ellipse** — which
is what non-uniform scaling really does make of a round pen. The naive "scale the width" approach
could not express it.

### What stays where it was

Clipping, clip paths and stroke buffering all work in the arriving space, because that is where
the mask, the widths and the lengths agree with each other. Each ring is mapped once, on its way
out, after the clip. So T147's `_viewbox_geometry` — the viewport rectangle in px — is correct
unchanged, and the two fixes compose rather than arguing.

`fs` is the third thing, and it moves the other way: it is a length in user units compared against
px lengths, so the *threshold* is scaled into the arriving space rather than the lengths out of it.
The scale used is the geometric mean of the transform's two axes — which is what svgelements itself
scales a stroke width by, measured (√2 × 3.7795 for the stretched case, exactly `sqrt(|det|)`).

### The controls

Three, each firing on a different set:

| Control | What failed |
|---|---|
| no inverse mapping at all | **11 of 15** |
| re-derive the transform without `preserveAspectRatio` | **2** — both stretched rows, and nothing else |
| compare lengths against an unscaled `fs` | **1** — the fragment count |

### Found and not fixed

* **Nothing in the repository was reading a transformed SVG**, so nothing broke — but that is also
  why this went unnoticed for 133 tasks. The one committed fixture declares `width="600"` with no
  viewBox, and every inline document in `tests/test_svg.py` puts its viewBox at the origin with no
  unit. A fixture written the way a real drawing program writes one would have caught both this
  and T147's clip bug; the nine-row root table is the closest thing to it, and a real Inkscape
  file would still be worth having.
* **`fa` is still accepted and unused** (`_ = fa`), which is older than this task and unrelated to
  units: the curve sampler counts fragments by length, so a minimum *angle* has nothing to act on
  for a cubic. It is documented as "accepted for API parity".
* **A `%`-sized root resolves against svgelements' default viewport**, which happens to equal the
  viewBox, so `width="100%"` reads as user units by coincidence rather than by rule. It is in the
  table so the coincidence is at least measured.

## T149 — The resolution has to carry the shape ✅

**Requirement:** SPEC E-8 (new — a wrong answer we can see coming is an error), R-8 (new — `res`
is a length in disguise), E-4 (argument validation names the parameter), E-5 (a call that cannot
mean what it says fails loudly).

**From a user report:** *"make sure we have alerts if the sdf resolution would be too low and
would miss parts of the output … we should be erroring when we can find errors rather than leaving
the user to wonder what went wrong."*

**The first thing to establish was what the number means**, because the two plausible readings
differ by a factor of `res²` and nothing in this repository settled it. Traced two layers down:
PythonSCAD's `FrepNode.cc` calls `libfive_tree_render_mesh_st(tree, region, res)`, and libfive's
C API does exactly one thing with it — `settings.min_feature = 1/res` — after which its octree
stops subdividing once every side of a cell is below `min_feature`. So **`res` is samples per
millimetre and `1/res` is a length**: the finest feature that survives. The library's docstrings
("higher = finer") were right.

*libfive's own header comment for that function says `res` "should be approximately half the
model's smallest feature size", which describes `min_feature`, not `res` — stale against the
implementation three lines below it. Following the comment would have inverted the rule, which is
why the implementation is what got read.*

### Nothing checked any of it

| Call | Before | Now |
|---|---|---|
| `cuboid([20,20,20], res=0)` | builds; libfive gets `min_feature = 1/0` | refused, naming `res` |
| `res=-4`, `res=nan`, `res="10"` | all build | refused, naming `res` |
| a 0.05mm cube at `res=10` | meshes to nothing; empty STL | refused, naming **`res=40`** |
| `res=0.05` on a 20mm box | builds a 20mm *cell* | refused: `1/0.05 = 20mm`, use `res=1` |
| `plate - plate` | exports an empty file | refused at the readback |
| a 50mm plate minus a 0.04mm cutter | a plate with no hole, measuring exactly right | refused, naming the cutter |

### Four guards, at the four moments something is knowable

* **Where `res` is accepted** (`SdfSolid.__init__`, `PyShape2D.__init__`): positive, finite,
  numeric. `res=0` deserves its own sentence because `fn=0` *is* meaningful in this library
  (R-5: "ignore the ambient `fn`"), so a caller could reasonably expect `res=0` to mean something.
* **Before sampling** (`mesh()`, ahead of `frep`): the shape's own extent against the cell size,
  refused with the `res` that would carry it. **At mesh time rather than at construction**, on
  purpose: a shape built small and scaled up is legitimate, and the domain is only final when it
  is about to be sampled.
* **Before sampling, again** — the *parts* the shape was composed from, which is what the
  request was actually about. A 0.04mm cutter taken out of a 50mm plate leaves a 50mm result: every
  other guard passes, the hole is simply not in the mesh, and **measuring what came back cannot
  reveal it**, because the plate is exactly the plate that was asked for. So the booleans record
  the smallest operand they were handed (`_finest_part`, as `(extent, description)`) and meshing
  refuses on it, naming the cutter or the union term and the `res` that would carry it.
* **At the readback** (`_baked()`): a mesh that came back with nothing in it names `res` and the
  other likely cause, an empty field.

The recorded figure is checked at meshing rather than refused on the spot, and the reason is a
false positive worth avoiding: `res` is fixed at construction (R-6), so **building below the grid
and scaling up is legal** -- `(plate - tiny).scale(100)` is a 4mm hole and meshes. `scale()`
multiplies the figure, a transform that cannot resize a feature carries it unchanged, and the
record composes through nested booleans, so a part three levels down still reaches the mesh.

The floor is **two cells**, which is a statement about the mesher rather than a taste: one cell
holds one surface crossing per edge, so a shape narrower than two has no room for an inside
between its two surfaces. The message says a feature wants several cells to *look* right.

### What it cannot see, recorded rather than implied

* **A wall left by a difference**, which was designed and then rejected. The arithmetic is
  tempting -- `cutter.mn[i] - base.mn[i]` is the wall on that side, and a wall under two cells is
  lost -- but it rests on bounding boxes, and **an AABB is conservative for a rotated cutter**: a
  diagonal rod through a plate has a box that nearly fills it, so the check would report a 0.05mm
  wall where the real wall is 5mm. A false refusal is worse than a missed alert, and the hulls
  that would make it sound are not carried by every shape. Not shipped, and this is the reason.

* **A thin feature inside a large solid** — a 0.05mm wall in a 50mm box — is below the grid while
  the solid's extent is not. Finding it means sampling the field numerically, and that is a
  test-only capability here: under real libfive `_sdf_fn(x, y, z)` returns an expression tree, not
  a float (only `tests/mock_libfive.py` evaluates), so production code cannot probe its own field.

  *The second sentence is wrong and [T151](#t151--the-field-can-say-which-failure-it-is-) corrected
  it. A libfive `Shape` is callable at a point -- `Shape.__call__` dispatches to
  `libfive_tree_eval_f` -- which is the route `tests/field_probe.py` had been using all along, in
  production as much as under the mock. What actually blocks the guard is what a probe can prove,
  and that argument is now in `pybosl2/sdf/_resolution.py` with the arithmetic.*
* **A mesh smaller than its analytic box is not evidence of loss.** A conservative box is legal on
  this backend — `pie_slice` keeps the full disc's bounds by design (PAR-5,
  `BOUNDS_NOT_YET_EXACT`) — so "shorter than its box" cannot mean "geometry went missing", and the
  bounds comparison that looked like the obvious third guard was dropped for that reason.
* **The empty-mesh guard cannot name its cause.** An empty field and an unresolvable one both
  arrive as nothing, so the message names both and says a finer `res` tells them apart.

### Found on the way: the new guard makes an old defect unreachable

`tests/test_an_attribute_miss_is_not_a_conversion.py::test_the_probes_can_fail` is T137's control:
it restores the pre-T137 `SdfShape2D.__getattr__` -- `return getattr(self.extrude(0.01).mesh(),
name)` -- and asserts that every probe above it fires. With T149 in place **the restored defect
cannot do anything at all**: 0.01mm is below two cells of the default grid, so the thin extrusion
it meshes is refused outright and none of the three symptoms can be reached through it. That is two
independent guards against the same defect, which is worth having -- but it leaves the control
unable to measure the probes. It restores the *pattern* at a thickness the grid can carry
(`extrude(1.0)`) and records why, because what the probes were written to catch is answering a
miss by meshing an extrusion, not the number 0.01.

### What E-8 adds that E-5 did not

E-5 already covered a call that cannot *mean* what it says. This is a call that cannot *deliver*
it, which is the asymmetry worth writing down: a caller looking at an empty viewport cannot tell
it from a mistake of their own, and the library usually can. The rule's second half is the one
that keeps it honest — where no check is possible, the limit is recorded, because "it did not
complain" is how a silent failure gets read as a pass.

## T150 — The number says which way round it goes ✅

**Requirement:** SPEC R-8 (`res` is a length in disguise — including its documentation clause),
G-4 (a facet parameter says where its default comes from).

**A requirement whose subject is documentation obliges the documentation.** T149 wrote R-8's
third clause — *"Documentation of `res` MUST say which way round it is, because the engine's own
`frep(..., res=0.1)` example reads like a pitch"* — and nothing checked it. Measured:

| `res:` entries in `pybosl2/` | |
|---|---|
| saying which way round the number goes | **1** |
| saying only what the parameter is for | **96** |

"Sampling resolution for the SDF backend." "libfive meshing resolution passed to frep()." Both
true, and neither tells a reader that the number is a density whose reciprocal is a length — which
is the one thing they need to move it in the right direction. The sweep appends one sentence:

```
res: ... Omitted, the ambient ``use_defaults(res=...)`` value applies.
     Higher is finer -- ``1/res`` mm is the finest feature that survives meshing (SPEC R-8).
```

96 entries across 8 files, and the shape of the job is not new: T35 put G-4's ambient clause on
these same entries the same way. A scanner holds it
(`test_ambient_docs.py::test_every_res_parameter_says_which_way_round_it_goes`), with the control
beside it — removing the sentence from one entry fails exactly that entry's row (`solid.py-cube`,
run).

**Three entries are exempt and named in the test**, not in a comment: `resolve_res`, `_merge` and
`Facets.resolved`, the resolvers whose subject *is* the resolution, where "higher is finer" is not
what the entry is for. `sdf/_resolution.py` is already exempt from this file's other rule for the
same reason, which is where the list came from.

**What the check accepts is any statement of the direction**, not a recited sentence: `finer`,
`1/res` or `samples per` in the entry satisfies it. A rule that demanded the exact wording would
be a rule about a string, and the next person to improve a docstring would have to fight it.

## T151 — The field can say which failure it is ✅

**Requirement:** SPEC E-8 (a wrong answer we can see coming is an error — and where a check is not
possible, the limit is recorded), R-8 (`res` is a length in disguise).

**A recorded limit whose reason was never checked.** T149 wrote that a thin feature inside a large
solid cannot be detected because *"production code cannot probe its own field"* — real libfive
returns expression trees, not floats. That is false, and one file in this repository had already
been relying on the opposite: `tests/field_probe.py` builds `shape._sdf_fn(lv.x(), lv.y(),
lv.z())` and then **calls the tree at a point**, which under real libfive reaches
`Shape.__call__` and `libfive_tree_eval_f`. The same four lines work in production.

So the limit was re-derived from what a probe can actually establish:

| | |
|---|---|
| what sampling proves | **presence** — a negative sample is material, no caveat |
| what a refusal needs | **absence** — that *nothing* in the solid is two cells thick |
| cost of proving absence | a probe at the mesh grid's own pitch: **1.25e8** evaluations for a 50mm solid at `res=10` |
| what a coarse probe can say | nothing a refusal may rest on, and E-8 forbids guessing |

**The asymmetry has exactly one use, and it is on a path that has already failed.** The empty-mesh
guard used to name both causes and ask the caller to re-mesh to tell them apart:

> *"Either the field is empty — an intersection or difference that removed everything — or its
> features are below that size; pass a finer res= to tell the two apart."*

Finding material settles it, because presence is what a probe proves. The message now says which:

| Field | Message |
|---|---|
| material found | *"the field is not empty — there is material at (0, 0, 0.909). So the resolution is the problem: it resolves no feature finer than 0.2mm, and nothing in this solid is that thick."* |
| nothing found | *"a probe of its own field found no material in its bounds, so the field is empty or very nearly so"* — hedged exactly where the evidence stops |

The cost is paid only after a failure, so the probe is a modest 12³ = 1,728 evaluations.

### The test that keeps the asymmetry honest

`test_the_probe_proves_presence_and_says_nothing_else` asserts both halves: the point it returns
evaluates negative, **and** a 0.02mm slab in a 20mm box comes back None — the probe genuinely
cannot see it. That second assertion is what stops the next reader building a refusal on a None.

The case the sharpened message is for is testable because the mock's sampler is coarser than the
probe: a 2.4mm slab in a 20mm box at `res=5` is straddled by the sampler's 4mm cells and found by
the probe's 1.8mm ones. It passes every earlier guard — its box is 20mm across and nothing was
composed from a smaller part — and still meshes to nothing, which is exactly the shape of failure
this is for.

### Found and not fixed

* **The thin-feature guard is still not written**, and now for a measured reason rather than a
  wrong one: a sound refusal costs more than the mesh it protects. An *opt-in* report — an explicit
  call returning the thinnest part a probe found — would be sound as information rather than as a
  refusal. It is not written because nothing has asked for it, and E-8's clause about recording the
  limit is what stands in for it.

## T152 — The text centres where it says ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), B2-2 (enums replace magic strings),
PAR-4 (one rule, not two spellings of it), E-4 (argument validation names the parameter).

**Reported as "the text is not centered correctly", and it was** — `text3d("AB", size=10,
anchor=CENTER)` leaves the letters **5.354mm above the origin** on 10mm text, and no argument
would move them. Two findings, in the order they came:

### What was actually missing

Reading `text.scad` rather than reasoning about it:

```scad
    atype = default(atype, center?"ycenter":"baseline");
    anchor = default(anchor, center?CENTER:LEFT);
    va = anchor.y<0? "bottom" : anchor.y>0? "top" : atype=="baseline"? "baseline" : "center";
```

So the 5.354mm is BOSL2's behaviour: with `atype="baseline"` a zero Y anchor means *sit on the
baseline*. BOSL2 then gives two ways to ask for the other thing — `atype="ycenter"` and
`center=true` — and **this port had neither**, so centred text was unaskable. The fix is the
option, not a change of default:

| Call | ink centre |
|---|---|
| `text3d("AB", size=10, height=3)` | [10.042, 5.354, 1.5] *(unchanged)* |
| `anchor=CENTER` | [-0.285, 5.354, 0.0] *(unchanged — BOSL2's answer)* |
| **`center=True`** | **[-0.285, 0.001, 0.0]** |
| `atype=YCENTER` alone | y centred, x still at the origin — the useful half for a line of text |

The 0.285mm in x is not an error: `halign="center"` centres the **advance** box, which is what
OpenSCAD and BOSL2 both mean by centred, and the ink of "AB" is not symmetric within its advances.
Centring the ink instead would make a line of text shift when its letters changed.

*Every figure in that table is **this machine's font**. CI resolves the same name to a different
font and inks "AB" at 17.768 x 9.555 rather than 19.722 x 10.764, so the first draft of the tests
failed on three literals — in a file whose own subject is a measurement, and after T146 had
recorded exactly this trap. The tests assert relationships now: baseline text sits entirely above
the origin (its centre is half its own ink height, in all five fonts measured), centred text has
its ink centred, and the x residual is bounded as a fraction of the ink width (1.0% to 1.9% across
four fonts) rather than in millimetres. One parametrized test builds the same claims through a
deliberately substituted font, so the method is guarded and not just the behaviour.*

*Two claims in T146's record were wrong, and both are corrected where they were written. The
nominal `[size, size, height]` box does not "anchor as though it were 10" — its X and Y are
zeroed before use, and neither backend attaches a nominal size, so `bounds()` has always been the
real ink. And "BOSL2 anchors text the same way" was never checked; it does not.*

### And the alignment is an enum now

`halign`/`valign` were `str | None` in **seven** public signatures with their accepted spellings
written out in prose, so `halign="centre"` aligned left in silence. Four enums, all `StrEnum`, so
every existing string call keeps working:

| Enum | Values | Was |
|---|---|---|
| `HAlign` | left, center, right | `str | None` ×7 |
| `VAlign` | top, center, baseline, bottom | `str | None` ×7 |
| `TextAnchorType` | baseline, ycenter | *(new)* |
| `RectAnchorType` | box, perim | `rect(atype: str = "box")` |

B2-2's "enums replace magic strings" had an **empty `enforced_by`** — a reviewer rule with no
check — and now has its first checkable clause: a scan refusing a closed-set option annotated as a
bare string, with its control (one annotation reverted to `str | None` fails it). It is listed as a
*candidate* rather than an `enforced_by`, because this registry reads naming a test as claiming the
whole requirement is enforced, and one clause of six is not that.

### Found on the way: a figure quoted without its condition

`square.py` explained `rect(atype=)` with *"a rounded 20x10 rect anchored LEFT centres at y=0 under
box and y=2 under perim"*. Measured, the perim centre is **`5 - rounding`** — 4.0, 3.0 and 2.0 for
roundings of 1, 2 and 3 — so the sentence was true only for the rounding of 3 it never named. Both
the comment and the new enum's docstring carry the rule now.

### Found and not fixed

* **`em=` is still missing** (BOSL2: `size = first_defined([size, u_mul(em,0.72), 10])`, with
  "Cannot give both size and em"). Same parity gap as `atype` was, and a separate one: it is about
  what a size *means*, not where the text sits.
* **The façade's `rect` does not take `atype` at all**, so the box/perim choice is reachable only
  on `pybosl2.shapes2d.rect`. The enum is in place for whenever that door opens.
* **Ink-exact centring is not offered.** Centring is typographic — by advance — which is BOSL2's
  behaviour and almost always what a caller wants. Shifting by the measured ink box instead would
  need `textmetrics` and would make a line of text move when its letters changed.
## T153 — The wall thins on the field ✅

**Requirement:** SPEC S-46a (a part that refuses a backend names a reason the spec accepts),
PAR-1 (anything expressible as a field is available on the SDF backend), B2-1 (feature compatible
with BOSL2 — and a claim nothing measures is a wish).

**Asked to do Rail and ThinningWall, two of T14's last four. One of them did not need the
primitive its refusal named.** `ThinningWall` was 24 hand-written vertices and 44 faces, recorded
as needing *"a convex decomposition of a 3-D mesh, or a lofted prism whose cross-section is
interpolated per point from tree-valued vertices — a new primitive either way, not a route."*

That described the implementation. The shape is a **trapezoidal prism with a pocket in each
face**: a pocket is the region bounded by the four shoulder planes and the middle plane, a plane
cut is `half_of`, and both backends cut a plane exactly. So the part is `prismoid`, five `half_of`
cuts per side, and a difference — **no new primitive**, and the sixth task running in which a
refusal's stated reason has not survived being checked.

| Measure | Result |
|---|---|
| volume against the 44-face polyhedron, 5 argument sets | **1.00000000** (worst 1.00000002) |
| the old mesh's 24 vertices, read by the new field | worst escape **0.0**, worst inside 4e-14 |
| what the part reports as its bounds | unchanged, including `with_nominal_size` |
| what came out of the module with it | `VNF`, `csg_part` and two helper imports, now unused |

### Two errors the volume caught, and one it could not

* **Insetting each length by `d` instead of each edge by `d` perpendicular.** On a trapezoidal
  wall that is a ratio of 0.997 rather than 1.000: a slanted edge moves `d/cos θ` horizontally
  *and* its corner slides along by the slope. The polyhedron's own corner at −36.3406 for a 3mm
  inset is `-40 + 3/cos θ + 0.2·3` exactly, which is how the formula was confirmed rather than
  guessed.
* **Reading `prismoid` as centred when it anchors at the bottom.** Every shoulder plane was half a
  wall out, and the pocket came out at *exactly half* its volume. This is the one that matters as
  a lesson: I derived the planes twice, by hand and by fitting three points, and the two agreed —
  because both were right. The error was in the frame they were expressed in, which no amount of
  re-deriving the planes could surface. The measurement that found it was dumping the built
  pocket's own sections and seeing `z` start at 0.000 instead of −21.268.
* **What neither caught**: the first construction used `hull(face plate, middle plate)` and was
  *exact on CSG* — ratio 1.00000000 on all five cases. It cannot be used, for two reasons found
  only by running it on the field: `SdfSolid.hull` is a 64-direction support approximation, and it
  meshes its operands, so the 0.01mm middle plate is refused by T149's resolution guard. **Without
  that guard the hull would have silently hulled an empty mesh** — E-8 catching a defect in my own
  construction is the best evidence it was worth writing.

### Rail is a different kind of gap, and now the reason says why

`Rail` stays CSG-only, with a sharper reason than "a hand-written triangle list". Its 52-face
polyhedron is four rings along the length — 6, 8, 8, 6 points — whose end rings are the body
profile **inset**, which is exactly what eroding a field by a distance does. The obstacle is that
the profile has a **reflex** vertex, the V-groove's waist: eroding rounds a reflex corner where
the loft mitres it. So the taper cannot be had from the profile's own field, and the interpolated-
section loft really is the primitive it needs. That is a statement about the profile, which is
checkable, rather than about triangle lists, which is not.

### Found and not fixed

* **`Rail` is not done**, and this task deliberately did not start the primitive: the measurement
  above is what it would be built against, and it is a larger piece of work than the two parts
  together were assumed to be.
* **`prismoid` anchoring at the bottom** cost an hour here. It is BOSL2's behaviour and the
  docstring says so; what it does not say is that the *centre* is what every plane-cutting caller
  wants, which is a documentation gap rather than a defect.

## T173 — The mask that could not end ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), C-21 (one quantity, every conventional
spelling), B-3 (a declared option that quietly does something else), E-4 (bad input raises, naming
the fix).

**Why:** `masks.scad:rounding_edge_mask` was the largest row left in the file once T172 emptied
`mask2d_*` — six arguments — and `shapes3d.scad:fillet` held the same six names, because `fillet`
is `rounding_edge_mask` forwarded. The scan's own note had already said the two rows were one gap.
What the row amounts to is that the cutter could round an edge and taper the rounding along it,
and it could not **stop**: its cut ran at full depth into whatever face the edge terminated at.

### Twelve gaps, two rows, one feature

| upstream | what it says |
|---|---|
| `rounding` | round the corner where the rounded face meets **both** of the cutter's own ends |
| `rounding1` / `rounding2` | the same at the bottom / top end only, overriding `rounding` there |
| `chamfer` | cut that corner off flat instead, at both ends |
| `chamfer1` / `chamfer2` | the same at one end only |

### What an end treatment actually does

It bends the rounded face **towards the cutter's own axis** over the last `rounding` of the
cutter's length. The cut therefore runs *out* as it reaches the terminating face rather than
stopping dead against it, and the rounding of the vertical edge blends into a rounding of the end
face's own edge — which is what lets a masked edge meet a `cuboid(rounding=)` or a
`mask2d_roundover` applied with `edge_profile`, the case BOSL2's own last example is about.

Measured end to end, through a real boolean rather than on the cutter: round a 90° edge of a cube
with radius `r` and the nearest remaining material to that edge sits `r/sin(45) − r` away at every
height, the top face included. With an end treatment of `size` the clearance at the top face is
`r/sin(45) − r + size` — the cut has run out by exactly the treatment and by nothing else.

**That relation has a ceiling.** The treatment pulls the face in towards the axis while the
section still closes from the face's end back to the skirt; once `radius/sin(a/2) − radius + size`
passes `radius/tan(a/2)`, it is that closing run and not the arc that stands nearest the edge, the
clearance sticks at `radius`, and a larger treatment blends nothing — it cuts a flat. For a radius
of 8 on a right angle the turn is at 4.686.

### Around the arc, the bend is a quarter torus

Written as distance from the cutter's axis against height, the whole of a rounded end is one
curve: every point sits exactly `rounding` from `(radius − rounding, length/2 − rounding)`, to
1e-09, at every angle tried and for every rounding tried. A chamfered end is the straight line
between the same two endpoints — so the pair agree about where the treatment starts on the face
and where it ends on the end plane, and differ only in the path between. Halfway up, the arc
stands `radius − size + size·√3/2` from the axis and the flat cut `radius − size/2`: 4.7321
against 4.0000 for a treatment of 2 on a radius of 5, which is what distinguishes one from the
other after the endpoints have been checked.

### Which is why the treated cutter is a mesh and the untreated one is not

A surface of revolution about the cutter's axis is not the extrusion of any cross-section. With
square ends the cutter is still one cross-section swept along its axis — a tapered extrusion,
which builds on either backend — and asking for an end treatment switches to building it from its
rulings, exactly as upstream builds it.

The branch is what keeps every shipped cutter identical: all eight captured from the pre-T173
tree, including the acute and obtuse angles of T166, both taper directions, a deep excess and a
taper to a point, come back with the same volume to twelve decimals. And the two constructions
agree where they overlap — with no end treatment the mesh reproduces the extrusion's own volume to
4e-07, the mesher's noise on a solid that size, at 45°, 60°, 90°, 110° and 140°.

### The shear, which only a tapered cutter can show

The treatment is a plain 2-D fillet between the face and the end plane, built in the **vertical**
plane through the ruling and the axis. On a cutter of one radius that is the plane the ruling
already lies in, so a construction that stopped there would pass every test above. A tapered
cutter's face is sloped, so the arc has to be sheared onto the plane through *both* ruling points
and the axis, and the effect is plain in the numbers: the middle ruling of a cutter tapering 3 to 8
over a length of 20 has its treatment spanning **2.206** in height for a rounding of 2, where a
vertical construction spans exactly 2. Three rulings of that cutter are pinned point for point
against real BOSL2, and the span itself is asserted on the port's own numbers beside them.

### Two holes in upstream's own guard

Upstream asserts `rounding` against `chamfer`, `rounding1` against `chamfer1` and `rounding2`
against `chamfer2`. Two of the four ways to ask for both get past all three:

| call | upstream | here |
|---|---|---|
| `rounding=2, chamfer=1` | refused | refused |
| `rounding1=2, chamfer1=1` | refused | refused |
| `rounding=2, chamfer1=1` | **accepted; the bottom is chamfered and the rounding is dropped** | refused |
| `rounding=2, chamfer2=1` | **accepted; the top is chamfered and the rounding is dropped** | refused |
| `rounding1=0, chamfer1=2` | **refused** | accepted — zero rounding is no rounding |

The silent drop was confirmed against real BOSL2 rather than read off the source: the bottom ruling
of `rounding_edge_mask(l=20, r=5, rounding=2, chamfer1=1)` comes back with the two points of a
chamfer of 1 while the top has the five of a rounding of 2. This port checks the two numbers an end
actually ends up with, which catches all four pairs under one message naming the two spellings the
caller wrote (SPEC B-3, E-2). The last row goes the other way: upstream's guard counts arguments
that are *defined* rather than ones that ask for anything, so an explicit zero beside a real
chamfer is refused, where zero is how this port's masks spell "none" everywhere else.

Upstream's non-negative assert is also one message naming all four arguments whichever one was
wrong; here it names the one that was (SPEC E-4).

### The mesh needed welding, and the volume could not tell

Every ruling but the first and the last runs out to the **same** corner point, so that point
arrives once per ruling. `VNF.vertex_array` welds twins only *within* a row — that is the loft
idiom T154 gave it, and welding across rows would break it, since a loft's two sections may
legitimately pass through one point. The faces meeting at the end planes therefore each held their
own copy: the surface closed geometrically and not topologically, **26 unpaired directed edges on a
cutter whose volume was already right to twelve decimals**. Upstream leaves this merge to
OpenSCAD's own mesh conversion. `_weld_coincident` does it here, and the defect has a test of its
own precisely because measuring volume would never have found it.

### Against real BOSL2, and one render per refusal

The module's own `pathlist` was echoed from the pinned v2.0.791 tree (`8158a70535ac`) with the
final `vnf_vertex_array`/`attachable` block replaced by `echo`, so the comparison is ruling for
ruling and point for point rather than mesh against mesh. Sixteen parameter sets: **13 agree to
3.3e-06 relative**, which is the six significant digits an `echo` carries. The other three differ
by exactly one ruling and nothing else — the floor-versus-ceiling fragment count T171 recorded,
now visible in a fourth profile. The end treatments' own point counts match upstream exactly,
because they are new and have no shipped output to keep, so they use upstream's
`ceil(segs(r)/4) + 1` rather than the floor the cross-section keeps.

Refusals were probed one render at a time against the real module — an OpenSCAD assertion aborts
the whole file, and `--export-format=echo` does not evaluate the geometry at all, so the first
probe reported every call accepted until it was switched to a real STL export.

### Nine negative controls, and the ninth was T172's blind spot again

| control | failures |
|---|---|
| no weld across rows | 25 |
| floor the end-arc count, as the cross-section does | **20 — was 0** |
| no shear: leave the arc in the vertical plane | 2 |
| no excess point at a treated end | 3 |
| the chamfer's legs swapped | 29 |
| both ends resolved from the bottom's arguments | 94 |
| the treatment applied to the wrong end | 83 |
| the mesh built even when no end is treated | 14 |
| the treatment pulled back by half what was asked | 38 |

The second control failed nothing on the first pass. The test named for the fragment count passed
its own worked-out count into the ruling builder, so the one thing it was named for — which
rounding rule the end arcs follow — was the one thing it could not see. That is exactly the shape
of the blind spot T172 found in its own resolution test, in the same place, one task later. It now
counts the distinct heights in the treated band of a cutter built through the public function, at
fragment counts that are **not** multiples of four, where the two rules give different answers.

### What the scan says

`masks.scad:rounding_edge_mask` 6 → **0** and `shapes3d.scad:fillet` 6 → **0**; `masks.scad`
14 → **8**, triaged gaps 102 → **90**, reachable 1591 → **1603** of 2527. The largest row left in
the file is `edge_profile_asym` at 4.

The two project-wide figures moved here as well, and T171's and T172's own scan tests each
asserted them beside their rows — so T172 broke T171's test and this task would have broken both.
Both now assert only the row that belongs to them, and every file-wide and project-wide figure is
asserted in `test_the_callables_the_scan_cannot_see.py`, which already carried their running
history. That was the "found and not fixed" note T172 ended on; it is fixed.

### Found and not fixed

* **The tapered extrusion scales the excess skirt along with the rounding.** A cutter tapering 8
  to 3 clears its own faces by `0.1 × 3/8 = 0.0375` at the narrow end instead of the 0.1 it was
  given — and clearing the face is the only thing the excess is for, so the narrow end is the end
  most likely to leave a film on the cut. Upstream holds the excess constant, and the mesh here
  follows upstream, which is why the two constructions differ on a taper and not at all on a cutter
  of one radius: 1.9% at 45°, 2.6% at 70°, 3.7% at a right angle, 7.3% at 120°, 13.9% at 140°, the
  gap growing with the angle because an obtuse cutter has less section for the skirt to be a share
  of. Pinned in both directions and in the stated direction, but not fixed: fixing it changes
  shipped output for every tapered cutter, which is a task of its own.
* **An end treatment is CSG-only.** An SDF polyhedron is the intersection of its faces'
  half-spaces, so it can only be convex, and this cutter is not. The refusal comes back under its
  own name with the reason, and the plain cutter still builds on either backend — so what a field
  backend loses is the treatment, not the function (SPEC B-4, B-9).
* **The floor-versus-ceiling fragment count**, T171's, now measured across a fourth profile and
  still the only residual difference against upstream.
* **`masks.scad` still has fourteen unported mask constructors** (T169, row 34), which is a
  different kind of gap from an argument row.

## T172 — The cove that could not keep its height ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), C-21 (one quantity, every conventional
spelling), B-3 (a declared option that quietly does something else), E-4 (bad input raises, naming
the fix).

**Why:** T171's successor list named this as the last `mask2d_*` row with a gap and guessed that
`height` and `quarter_round` would "transfer from here". They did, in shape. What the list did not
know is that the argument which completes the set — `flat_top`, built here back in T167 — did the
opposite of its job on an obtuse edge.

### Four gaps, three features, one problem

| upstream | what it says |
|---|---|
| `h` / `height` | the mask's height, excluding inset and excess — one feature, two spellings |
| `bulge` | draw the scoop through a point that far off its own chord, not on the circle |
| `quarter_round` | a quarter circle of the given radius, whatever the edge angle |

Coves cut along the edges of one face only mate if they are all the same height, and a plain
scoop's height is `radius · sin(mask_angle)`. On a prismoid's top, where every edge meets at its
own angle, one radius therefore gives a different height on every edge — and that is what these
arguments are about. `height` says what the height is and lets the radius follow; `flat_top`,
`quarter_round` and `bulge` are three answers to what is left over, which is that a vertex-centred
arc on an obtuse edge crests in the *middle* of the scoop rather than at the end.

### The relation upstream writes as four branches

```
radius = height                      no bulge, and (quarter_round or mask_angle > 90)
radius = height / sin(mask_angle)    otherwise
```

Which branch applies is which point of the profile is highest. A vertex-centred arc meets the
second face at the point `radius` out along it, whose height is `radius · sin(a)` — but past 90°
the arc sweeps *through* the vertical, so it crests at `radius` somewhere in the middle, and the
flat-topped and quarter-round forms put that crest at the corner. Both branches come out the same
way round, and that is the testable claim:

> **The finished mask's highest point is `inset.y + height`** — every angle, every form.

Which is the guarantee T171 established for the roundover, reached through a different
construction. The acute correction is the roundover's too — `−inset.x·cos(a)` when **not**
`flat_top` *and* `a < 90`, the same sign and the same condition, and the opposite of the
teardrop's `+inset.x·cos(a)` when `flat_top`. All three are measured against each other in one
test, as equalities rather than as differences.

`bulge` is the exception, and the docstring says so: it moves the arc off the circle `height` was
solved on, so `height` becomes where the scoop *meets the second face* and the arc may crest a
little above it — 10.0366 for a mask 10 tall with `bulge=3` on a 135° edge, 0.37% over.

### `flat_top` was declared, and on an obtuse edge it did the opposite of its job

This is the finding. The cove took `flat_top` from T167, and it turned the skirt horizontal and
left the scoop alone — so the "flat top" ran at `radius · sin(a)` while the profile's own arc
crested at `radius`:

| edge | "flat top" at | crest at | short by | area built | upstream's area |
|---|---|---|---|---|---|
| 100° | 4.924 | 5 | 1.5% | 21.82 | 21.84 |
| 120° | 4.330 | 5 | 13.4% | 26.18 | 26.85 |
| 135° | 3.536 | 5 | 29.3% | 29.45 | 32.14 |
| 150° | 2.500 | 5 | 50.0% | 32.72 | 41.29 |
| 170° | 0.868 | 5 | 82.6% | 37.09 | 90.53 |

A mask whose highest point is in the middle of its arc is **exactly** what `flat_top` exists to
fix, and it is what the port's `flat_top` left behind. The option was not a no-op, which is what
made it hard to see: it changed the profile, and its own documentation ("a no-op at
`mask_angle=90`") was true, so a test that compared flat against plain at an obtuse angle found a
difference and stopped there.

Upstream's construction keeps the vertex as the arc's centre and the radius it was given but
starts the arc at the **top** of that circle, so it sweeps exactly 90° whatever the edge, and runs
a straight segment from the second face to meet it. Both halves are measured: every point one
radius from the vertex, the sweep exactly 90.000000000°, the start exactly above the vertex, and
the area the closed form `π r²/4 + r²·|cot a|/2`.

### `bulge`'s zero is the sagitta

`bulge` pushes the middle of the chord between the scoop's two ends away from the corner by that
much and draws the arc through the three points. Push by exactly the arc's own sagitta —

```
bulge = radius · (1 − cos(mask_angle / 2))
```

— and the three points are back on the vertex-centred circle, so **the scoop is the circular cove
to the last digit** (worst deviation 8.9e-16 over 27 angle × radius pairs). That is also the only
bulge that meets both faces **squarely**: a circle centred on the vertex crosses each face along
one of its own radii. Upstream's one-line warning, "the arc will not meet the sides at a 90 deg
angle", is that fact; fitting the circle through the returned points gives 90.000000000° at the
sagitta, 74.0° at 0.7× and 72.1° at 1.4× on a 120° edge.

So the argument has a known zero. Below the sagitta the scoop flattens towards the straight
chamfer between the same two contacts (a bulge of a thousandth of it stands 0.004 off the chord);
above it, deepens. Both directions are swept and both are monotone.

### `quarter_round` freezes past 135°

The quarter circle's upper end sits `radius / sin(a)` along the second face and its lower end
`radius + radius / tan(a)` along the first. That second term reaches **zero at exactly 135°**, and
past it the arc would land behind the corner, outside the material. Upstream slides the whole arc
along the first face by the overshoot — which moves both ends equally, so:

> **For every angle past 135° the arc is in the same place**: from `(−radius, radius)` to the
> corner itself. Only the flat top lengthens, to reach a second face that leans further away.

Measured at 135.1°, 140°, 150°, 165° and 179°, and the two sides of the hinge agree to 1e-6 across
it. `flat_top` defaults to `quarter_round`, as upstream, and `flat_top=False` still means something
with it, so the default is a default rather than a pretence.

### Against real BOSL2, and one render per refusal

37 parameter sets through OpenSCAD with the pinned tree (v2.0.791, `8158a70535ac`), covering every
combination of the four arguments with `inset`, `excess`, `flat_top` and resolution:

* every case whose vertex count matches agrees to **5.9e-05**, the floor of what `echo` prints;
* every mismatch is exactly one vertex — T171's floor-versus-ceiling finding, now across a fifth
  profile — and five of those taken to `$fn=2048` converge to **1e-05**;
* all **16 refusals and 4 acceptances** were probed one render at a time, because an OpenSCAD
  assertion aborts the whole file and a batch only ever reports its first.

Two of upstream's messages are worth recording. `r=0` is rejected as "Must define exactly one of"
— its `one_defined` reads a zero as nothing given — and the acute height correction is reported
against "y inset" when the term it subtracts is the **x** one. Both are replaced with messages that
name the argument the caller wrote and what to do (SPEC E-4).

### Seven negative controls, and the seventh needed a test written for it

| control | failures |
|---|---|
| the acute height correction dropped | 14 |
| `height` read as the radius in every branch | 47 |
| the flat top's arc left where the sector's was | 39 |
| the quarter round's slide past 135° dropped | 24 |
| the second contact left at `radius` for the flat-topped forms | 72 |
| the bulge pushed toward the corner instead of away | 47 |
| **the flat-topped forms given the sector's own sweep** | **1 → 9** |

The last is T171's blind spot again, in a different profile: a quarter circle is a quarter circle
however many fragments it has, so giving it the wrong sweep leaves the right shape at the wrong
resolution and no geometry measurement can see it. One incidental test caught it (the continuity
check across the 135° hinge, which notices the point count changing). The fragment count is now
pinned per form — 17 arc points at `fn=64` for every flat-topped form on every edge, against
`int(64·a/360)+1` for the plain sector.

### What the scan says

| | before | after |
|---|---|---|
| `masks.scad:mask2d_cove` | 4 | **0** |
| `masks.scad:mask2d_*` | 4 | **0** |
| `masks.scad` | 18 | **14** |
| triaged gaps | 106 | **102** |
| reachable | 1587 of 2527 | **1591 of 2527** |

### Found and not fixed

* **A plain cove on a 175° edge with an inset folds its excess skirt over itself.** 2 of the 90
  combinations swept, both without `flat_top`, and neither about the scoop: at 175° the skirt
  leaves the far corner *perpendicular to the second face*, which by then points nearly straight
  down, so it dips below the first face and crosses the skirt running under it. **Upstream folds on
  exactly the same cases**, checked under OpenSCAD, and a flat top at the same angle and inset is
  simple — which is what identifies the cause. Replicated and pinned in both directions, as in
  T170 and T171.
* **The floor-versus-ceiling fragment count** (T171) is still the only residual difference against
  upstream, and now measured across `cove` as well. Unchanged in scope: it spans `roundover`,
  `cove`, `chamfer` and `tear` and would move pinned vertices in five test files.
* **`mask2d_*` is now empty of gaps**, so the largest row left in `masks.scad` is
  `rounding_edge_mask` at 6 — the `rounding`/`chamfer` family that treats the two *ends* of a 3-D
  cutter so a mask can be blended into the face it stops at. That is a construction change rather
  than a resolution one: upstream builds that cutter as a swept vertex array where this port
  extrudes a 2-D profile. Sized M/L.
  **Closed by [T173](#t173--the-mask-that-could-not-end-)**, where the construction change was
  exactly as described and the branch on it is what kept every shipped cutter identical. What the
  note did not know is that `shapes3d.scad:fillet` declares the same six, so one row of six closed
  two — and that two of the four ways to ask for both a rounding and a chamfer get past upstream's
  guard and drop the rounding without a word.
* **`edge_profile_asym` is next by size** at 4 (`flip`, `corner_type`, `size`, `excess`) and is the
  first of the *appliers* rather than the profiles — what to build where two asymmetric profiles
  meet at a corner. Sized M.
* **The fourteen unported `masks.scad` constructors** from T169 (row 34) are still untouched.
* **A file-wide figure pinned in one task's test file breaks the next task's build.** The full
  suite failed once here, in `test_the_roundovers_row_closed_in_the_argument_scan`: T171 asserted
  `masks.scad == 18` and `triaged == 106` alongside its own `mask2d_roundover == 0`, and closing
  the cove's four moved both totals. Updated with the history in the docstring, which is how
  `test_the_callables_the_scan_cannot_see` has always carried its number. The row that belongs to
  a task is its own callable's; the file and project totals belong to whichever task last moved
  them, and writing them into a task-named file means every later task edits it. Worth doing
  deliberately rather than by accident next time.
* **Negative `excess` is accepted here and refused on the roundover.** T171 added that check to
  `mask2d_roundover`; upstream asserts only that `excess` is finite, on both. Left alone rather
  than widened, because it is a behaviour change on a shipped argument and belongs with whichever
  task settles the family's story on it.

## T171 — The roundover you can clip ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), C-21 (one quantity, every conventional
spelling), D-5 (a dimension with two conventional spellings accepts both), E-4 (bad input raises,
naming the fix), B-9 (a declared option that quietly does something else).

**Why:** T170's successor list sized this one and warned about it: *"Read upstream's resolution
before assuming this is a transfer of `_teardrop_dimensions`."* It was right that it is not a
transfer, and reading upstream turned up something better than a warning.

### Six gaps, four features

| upstream | what it says |
|---|---|
| `h` / `height` | the mask's reach above the face it cuts — one feature, two spellings |
| `cut` | the depth into the corner along the bisector |
| `joint` | the distance along each face to where the arc meets it |
| `quarter_round` | a quarter circle of the given radius, whatever the edge angle |
| `clip_angle` | cut the shallow bottom off at a given lean from vertical |

### The whole resolution is one relation

Upstream writes it as four branches of a `let`, and nothing in the source or the docs says they
are the same equation:

```
height = radius * (cos(mask_angle) + sin(clip_angle))
```

An unclipped rounding has `clip_angle = 90`, so its height is `radius * (1 + cos(mask_angle))` —
which is where the whole mask family's `radius / tan(mask_angle / 2)` joint distance comes from.
Clipping the bottom slides the arc down the second face, and the height falls by exactly what was
clipped.

So **any two of radius, height and clip angle fix the third**, and that is the API:

| given | derived |
|---|---|
| radius (or `cut`, or `joint`) | `clip_angle = 90` |
| `height` | `clip_angle = 90`, radius from the relation |
| radius **and** `height` | **`clip_angle`** |
| `clip_angle` and either one | the other |
| all three | refused — over-determined |

That last-but-one row is why this is the one mask in the library where two spellings of the size
may be given at once. `radius`, `cut` and `joint` remain three measures of one circle and still
conflict (SPEC C-21); `height` is the exception because `clip_angle` is the third side.

Writing the relation down also settles two of upstream's asserts without reading them. Upstream
requires `h / rcalc + a <= 1` where `a = 1 - sin(a)/tan(a/2)`; since `sin(a)/tan(a/2) = 1 + cos(a)`
exactly, that is `height <= radius * (1 + cos(mask_angle))` — the height of the whole arc. And the
lower bound comes out as `height > 0`, which is why a derived `clip_angle` never needs checking
against the bound a given one does.

### `height` measures to the top of the mask, and which point that is moves

The correction T170 flagged as "the opposite sign and the opposite condition":

| | upstream's correction |
|---|---|
| teardrop | `+inset.x·cos(a)` when `flat_top` |
| roundover | `−inset.x·cos(a)` when **not** `flat_top` *and* `a < 90` |

Both are right, and the reason is that the top of the mask is a different point in different
cases. `flat_top` carries the far side back horizontally, and an obtuse edge throws the
perpendicular offset downwards; in both of those the arc's own top is the highest point. On an
acute edge without `flat_top` the offset goes **up**, by `inset.x·cos(mask_angle)`, so the offset
corner is the top and the arc has to start that much lower.

The result is a clean claim, measured at every angle and both values of `flat_top`:

```
the top of the mask is at inset.y + height
```

The teardrop's top, from the same arguments, is `inset.x·cos(mask_angle)` **higher** — it lifts
its squared-off arc to match its angled one, where the roundover lowers its angled arc to match
the squared-off one. One helper could not do both. Pinned as equalities rather than as
differences, which is T170's lesson about tests that assert something changed.

### `quarter_round` is a different arc, not a different measure

Always a quarter circle of the given radius, tangent to the first face and to a *vertical* line,
so the mask stands **one radius tall on every edge** with no height calculation — exactly, to
1e-9, across 30° to 150°. The arc therefore fills a right-angled corner of its own while the
skirt still follows the real edge, which is why `_roundover_corner` returns two corners.

On an obtuse edge the quarter circle placed from the vertex lands exactly **on** the second face,
touching it from the inside and leaving the mask a neck of zero width. `radius / sin(mask_angle) −
radius` is the push that puts the circle where the face is tangent to it from *outside* — derived
by solving `(shift + radius)·sin(a) = radius` for the centre's distance to the face — and upstream
adds `radius / 20` more so even that is not exact. The face then clears the circle by
`radius / 20 · sin(mask_angle)`, which is what the test measures. An acute edge needs none of it,
because there the face cuts straight through the circle: the centre sits `radius · sin(a)` away.

**Upstream refuses `cut` and `joint` here and allows `height`**, resolving it through the *tangent*
arc's relation. Measured under OpenSCAD against the pinned tree:

| call | upstream |
|---|---|
| `mask2d_roundover(r=10, h=2, mask_angle=135, quarter_round=true)` | a mask **9.07** tall |
| `mask2d_roundover(r=10, h=5, mask_angle=50, quarter_round=true)` | fails inside `line_intersection` |
| `mask2d_roundover(r=10, h=5, mask_angle=135, quarter_round=true)` | refused, though 5 is under the quarter round's own height of 10 |

Three different wrong answers from one combination, and none of them worth replicating, so this
port refuses it and names the option to drop (SPEC B-9, E-4). `clip_angle` **is** meaningful on a
quarter round and works on it.

### `clip_angle`, and the one deliberate deviation

The arc gets shallower as it runs down to the face, so the overhang a printer sees under a bottom
rounding is worst at the very end. `clip_angle` cuts the arc where its own tangent leans that far
from vertical and slides what is left down the second face, so the cut edge lands *on* the face
and the profile closes vertically from there. Nothing shallower than `clip_angle` is left.

Its bound is the teardrop's — `mask_angle − 90 < clip_angle <= 90` — closed at the top because 90
is the whole arc, where a teardrop has to cut somewhere. `quarter_round` has its own floor of **0**
instead, because the arc it cuts always starts vertical however the faces meet; upstream's
`(quarter_round ? 90 : mask_angle) - 90` says exactly that.

**Upstream cuts at the chord, not the circle.** A chord of this arc runs outside the circle, so
its crossing of the cut height sits further from the centre than the circle's own point and the
last segment leaves steeper than was asked for. Both rules computed on the same unclipped arc:

| asked | edge | `$fn` | upstream's chord | this port |
|---|---|---|---|---|
| 30° | 90° | 64 | **30.94°** | 29.06° |
| 30° | 90° | 256 | **30.23°** | 29.77° |
| 45° | 120° | 32 | **48.00°** | 43.50° |
| 10° | 60° | 32 | **12.00°** | 8.00° |

It is second order in the fragment count where T170's was first order, but `clip_angle` is a
limit, and a limit the default resolution exceeds is not one. The cut point here is solved in
closed form — `radius · cos(clip_angle)` back from the centre at the cut height — and because
every chord between two kept vertices leans less than the tangent at the lower of them, the whole
profile is then inside the limit. Swept over **294** combinations of edge angle, clip angle and
resolution (including `fn=8`, where the arc is two or three segments): zero segments over the
limit, worst margin 0.000000.

### Validated against real BOSL2, not against a reading of it

27 parameter sets through `mask2d_roundover` under OpenSCAD with the pinned v2.0.791 tree, compared
by Hausdorff distance and area because the two differ in arc *sampling* (below). Every case whose
vertex count matches agrees to ~5e-5, which is the floor of the six significant figures `echo`
prints. Five cases taken to `$fn=1024`:

| case | `$fn=64` | `$fn=256` | `$fn=1024` |
|---|---|---|---|
| `clip_angle=45`, 120° | 1.17e-02 | 7.81e-04 | 4.93e-05 |
| `clip_angle=0`, 60° | 1.13e-02 | 7.45e-04 | 4.46e-05 |
| `cut=10`, 75° | 2.01e-02 | 1.20e-03 | 1.02e-04 |
| `quarter_round`, 50°, inset 2 | 4.27e-05 | 4.85e-05 | 4.84e-05 |
| `radius` + `height`, 66° | 1.67e-02 | 1.05e-03 | 7.33e-05 |

The refusals were probed one call at a time as well, since an OpenSCAD assert aborts the render:
every one of upstream's eight asserts has a counterpart here, and the two places upstream fails
without a usable message — no size at all, which fails inside `arc()` with *"Must specify r= or d=
when corner= is given"*, and `quarter_round` with a `height` — name the fix instead.

### Nothing that already worked moved

Six shipped profiles pinned against their pre-T171 output — the right-angled default, an acute
edge, an obtuse edge with an asymmetric inset, a squared-off top, and two radii — all **identical
to twelve decimal places**. At a right angle the joint distance equals the radius and
`clip_angle = 90` is the whole arc, so the generalised resolution reproduces the arc the old code
drew by hand.

`flat_top` grew a third state. Upstream's default is "true if `quarter_round` is set, false
otherwise", so the port's `None` means *not said*; `False` still beats `quarter_round`, which is
the case a caller reaching for one and not the other hits.

### The tests

| Test | What it pins |
|---|---|
| `test_the_shipped_profiles_are_unchanged_to_the_last_digit` | six profiles, twelve decimal places |
| `test_the_parameter_that_was_a_bool_still_is_but_now_has_a_default` | `flat_top`'s third state, both ways |
| `test_the_four_spellings_are_four_measures_of_one_arc` | 28 angle × radius pairs, four spellings each |
| `test_radius_and_joint_coincide_only_at_a_right_angle` | the vacuity check: at 90° three of them agree |
| `test_two_spellings_of_the_circle_are_refused_naming_the_conflict` | the conflict, by name |
| `test_no_size_at_all_says_which_words_to_use` | the message upstream does not have |
| `test_the_whole_resolution_is_one_relation` | the relation, from either pair |
| `test_the_third_side_of_the_relation_is_derived_not_demanded` | and that all three is refused |
| `test_a_height_taller_than_the_whole_arc_is_refused_with_the_number` | `radius · (1 + cos)` |
| `test_asking_for_exactly_the_full_height_gives_exactly_the_unclipped_profile` | the `asin` boundary |
| `test_height_is_one_height_on_every_edge` | 30° to 170°, and that the radius is not fixed |
| `test_the_top_of_the_mask_is_where_height_says_whatever_flat_top_does` | the correction, as an equality |
| `test_the_height_correction_is_not_the_teardrops` | and that one helper could not do both |
| `test_clip_angle_is_the_circles_own_lean_from_vertical` | fitted from the kept arc, 60 cases |
| `test_the_limit_holds_at_every_resolution_and_on_every_edge` | 294 combinations, zero over |
| `test_upstreams_chord_overshoots_the_limit_it_was_given` | both rules, computed |
| `test_the_clipped_profile_closes_vertically_onto_the_face` | the vertical close |
| `test_the_cut_slides_the_whole_rounding_down_the_second_face` | the slide, in both axes |
| `test_clip_angle_is_bounded_by_the_edge_it_cuts` | the bound, seven cases |
| `test_an_acute_edge_takes_a_zero_or_even_negative_clip_angle` | the other half of it |
| `test_a_clip_angle_of_ninety_is_the_unclipped_arc` | the documented default is a no-op |
| `test_quarter_round_is_one_radius_tall_whatever_the_edge` | 15 cases, exact |
| `test_quarter_rounds_arc_really_is_a_quarter_circle` | the sweep, not just the height |
| `test_quarter_rounds_resolution_follows_its_own_sweep` | the fragment count — the control's find |
| `test_the_obtuse_quarter_round_clears_the_face_it_would_otherwise_touch` | `radius / 20 · sin(a)` |
| `test_an_acute_quarter_round_is_not_shifted_because_it_does_not_need_to_be` | the condition |
| `test_quarter_round_turns_flat_top_on_by_itself` | the paired default |
| `test_quarter_round_refuses_the_spellings_that_do_not_measure_it` | with upstream's measurements |
| `test_quarter_rounds_clip_angle_is_measured_off_its_own_arc` | floor 0 against floor `a − 90` |
| `test_the_inset_cannot_push_the_mask_behind_the_corner` | upstream's own assert |
| `test_excess_must_be_non_negative` | E-4 |
| `test_the_profile_is_a_simple_polygon_wherever_upstreams_is` | 324 combinations, 4 folds, named |
| `test_the_roundovers_row_closed_in_the_argument_scan` | 6 → 0, 24 → 18, 112 → 106 |

### One of six negative controls passed, and that was the finding

| control | failures |
|---|---|
| the `flat_top` height correction dropped | 4 |
| the cut taken on the chord, as upstream does | 2 |
| `joint` read as the radius | 25 |
| `sin(mask_angle)` where the relation means `cos` | 64 |
| the obtuse quarter round left tangent to the face | 21 |
| **`quarter_round` given the tangent arc's sweep** | **0** |

The last one passed everything. Giving the quarter round `180 − mask_angle` fragments still draws
a quarter circle — the corner it fills is right-angled either way — so only the point *count*
moves: a twelfth of a circle's worth on a 150° edge, five twelfths on a 30° one. No geometry
measurement can see that, and the test for it had to be written separately. It fails 4 now.

### What the scan says

| | before | after |
|---|---|---|
| `masks.scad:mask2d_roundover` | 6 | **0** |
| `masks.scad` | 24 | **18** |
| triaged gaps | 112 | **106** |
| reachable | 1581 of 2527 | **1587 of 2527** |

### Found and not fixed

* **This port takes the *floor* of an arc's fragment share where upstream takes the ceiling.**
  `segs(r, angle)` in BOSL2 is `ceil(segs(r) · |angle| / 360)`; the masks here compute
  `int(full · sweep / 360)`. At a right angle the share is exact and the two agree, which is why
  nothing noticed — the whole point of the `quantup(..., 4)` base was to keep the 90° profile
  identical. Away from 90 **every** mask in the family has one vertex fewer than BOSL2's, and it
  is the *only* residual difference in all 27 parity cases: the nine with mismatched counts sit at
  ~1e-2 Hausdorff and the eighteen that match sit at ~5e-5, the echo's print floor. Fixing it
  spans `roundover`, `cove`, `chamfer` and `tear` and would move pinned vertices in four test
  files, so it is its own task, not a line in this one.
* **A large asymmetric `inset` on a 150° edge without `flat_top` folds the outline over itself.**
  Four of the 324 combinations swept — all one case, where the far corner dips below the face it
  is meant to meet. **Upstream folds on exactly the same case and no others**, checked under
  OpenSCAD, and is simple again with `flat_top`, so it is replicated and pinned either way rather
  than guarded. The same finding as T170's, in the second profile.
* **`mask2d_cove` is next and is now the only `mask2d_*` row left**, at 4: `bulge`, `quarter_round`
  and the `h`/`height` spelling. `quarter_round` and `height` should transfer from here — the cove's
  arc is centred on the vertex rather than tangent to the faces, so its joint distance is the
  radius itself, but the height relation and the quarter-round construction are the same shapes.
  `bulge` is the new one: it lifts the scoop off the circular arc onto one through a point that far
  off the chord, which is a different curve rather than a different measure. Sized S/M.
  **Closed by [T172](#t172--the-cove-that-could-not-keep-its-height-)**, which found that the
  fourth thing the row implied — `flat_top`, already built — did the opposite of its job on an
  obtuse edge.
* **`rounding_edge_mask` is the largest row left in the file** at 6 — the `rounding`/`chamfer`
  family that treats the two *ends* of a 3-D cutter so a mask can be blended into the face it
  stops at. Not a 2-D profile question at all.
* **The twelve unported `masks.scad` constructors** from T169 (row 34) are still untouched.

## T170 — The teardrop nothing had measured ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), C-21 (one quantity, every conventional
spelling), D-2 (at most one required argument).

**Why:** T169's first found-and-not-fixed. The scan matches upstream names against the port's, so
`mask2d_teardrop` — spelled `mask2d_tear` here — had never been compared with anything, and ten of
its arguments were invisible rather than merely missing.

### What it was, and what BOSL2 states

| | before | upstream |
|---|---|---|
| dimension | `r` only | `r`/`d`, `h`/`height`, `cut`, `joint` |
| overhang | hardcoded 45° | `angle`, default 45 |
| edge angle | 90° only | `mask_angle`, default 90 |
| family arguments | none | `inset`, `flat_top`, `excess` |
| `maxgap` | declared, discarded | **does not exist** |

### The construction

A teardrop is `Mask2D.roundover` with its shallow end cut off: the arc is kept while it leans less
than `angle` from vertical, and from there a straight run at exactly that lean carries it to the
face. That is what makes the edge printable — nothing on the cut ever leans further from vertical
than `angle`.

The five dimensions are five measures of **one arc**, related by the roundover's own tangent
relation `radius = joint · tan(mask_angle/2)`:

| spelling | joint distance | arc radius |
|---|---|---|
| `radius`/`diameter` | `radius / tan(a/2)` | `radius` |
| `joint` | `joint` | `joint · tan(a/2)` |
| `height` | `height / sin(a)` | `dist · tan(a/2)` |
| `cut` | `circle / tan(a/2)` | `cut / (1/sin(a/2) − 1)` |

### The right-angled default did not move

Vertex for vertex. At 90° the joint distance equals the radius, so the arc now derived from
`mask_angle` is the arc the old code drew by hand — and the step count was chosen to match
(`quantup(…, 8)` over a sweep of `angle − mask_angle + 90`, which is `full // 8` at the default).
Pinned, because generalising a mask is only free if what it already built stays put.

### `angle` is from vertical, and the default hides it

**45 from vertical is also 45 from horizontal.** This is T168's trap in a second profile: a default
sitting exactly where two readings of an argument coincide. Upstream's synopsis settles it —
*"specified max angle from vertical"* — and `angle=20` means a run 20° off vertical, 70° off
horizontal.

It is not a cosmetic distinction. On an **acute** edge the bound `mask_angle − 90 < angle < 90`
opens below zero, so BOSL2 documents `mask_angle=44, angle=0` and the same with a *negative* angle
as worked examples. A from-horizontal reading forbids both.

### Validated against real BOSL2, not a reconstruction

OpenSCAD with the pinned v2.0.791 tree, `mask2d_teardrop` echoed as a path:

| case | upstream pts | ours | rel. area diff |
|---|---|---|---|
| `mask_angle=90, angle=45` | 13 | 13 | 4.2e-07 |
| `mask_angle=90, angle=45, inset=(2,1)` | 13 | 13 | 3.6e-07 |
| `mask_angle=75, angle=45` | 16 | 15 | 2.6e-04 |
| `mask_angle=44, angle=−30` | 11 | 10 | 1.6e-04 |
| `mask_angle=115, angle=45` | 12 | 12 | 1.2e-03 |

The right-angled cases agree to 4e-7, which is the floor of the six figures `echo` prints. The rest
differ by one vertex, for the reason below, and converge: the 115/45 case falls 4.4e-02 → 1.1e-03 →
4.98e-04 → 8.83e-05 → **2.63e-06** as `$fn` goes 32 → 1024.

### One deliberate deviation, in the stricter direction

Upstream truncates the arc by **dropping sampled points** whose chord has already gone shallower
than the limit. A chord is the tangent at the *middle* of its step, so the vertex it keeps can be
one whose own tangent is already past the limit. Measured on real BOSL2, fitting the circle through
its last three arc points:

| asked for | `$fn=32` | `$fn=64` | `$fn=256` | `$fn=1024` |
|---|---|---|---|---|
| 30° on a right angle | **33.75** | 28.12 | 29.53 | 29.88 |
| 45° on a 115° edge | **46.67** | **46.67** | 44.36 | 45.03 |
| 70° on a 120° edge | 70.00 | 68.18 | 70.47 | 70.00 |

It straddles the limit as the sampling falls. This port solves for the tangent point —
`angle − 180` round the arc's centre — so the bound is exact at every resolution, `fn=8` included.
Overshooting is the direction that matters: the limit is a printability constraint, and a coarse
mask is exactly when one is being relied on.

That the bound and the arc are the same condition is a useful check on the derivation: the
truncation point lies on the arc iff `mask_angle − 90 < angle < 90`, which is upstream's assert
verbatim, arrived at independently.

### The tests

19 functions, 82 passed / 3 skipped.

| Test | What it pins |
|---|---|
| `test_the_right_angled_default_is_unchanged` | six vertices, exactly |
| `test_the_five_dimensions_are_five_measures_of_one_arc` | all five agree to 1e-9, at five edge angles |
| `test_the_angle_is_measured_from_vertical_and_the_default_hides_it` | both readings, and which is right |
| `test_the_straight_run_is_at_the_limit_at_every_resolution` | down to `fn=8` |
| `test_the_limit_holds_on_the_arc_itself_and_not_only_on_the_run` | the deviation above, by circle fit |
| `test_an_acute_edge_takes_a_zero_or_even_negative_angle` | upstream's two documented examples |
| `test_flat_top_is_the_one_place_the_height_spelling_changes` | `height + inset.x·cos(a)`, as a closed form |
| `test_height_is_the_reach_above_the_face_it_cuts` | "consistent height, whatever the mask angle" |
| `test_radius_and_joint_coincide_only_at_a_right_angle` | the tangent relation |
| `test_the_profile_is_a_simple_polygon_wherever_upstreams_is` | 648 combinations, two folds named |
| `test_two_dimensions_are_refused_naming_the_conflict` | 8 cases |
| `test_the_parameter_that_did_nothing_is_gone` | `maxgap` |
| `test_the_teardrops_row_closed_in_the_argument_scan` | 10 → 0 |

Five negative controls:

| Control | Failures |
|---|---|
| `angle` read from horizontal | 21 |
| truncating upstream's way, at a sampled vertex | 11 |
| joint distance confused with the radius | 5 |
| `cut`'s closed form broken | 6 |
| `flat_top`'s height correction dropped | 1 |

**Two of the five needed the test rewritten before they bit.** The chord-based limit test passed
under the sampled-truncation control, because the chord into the kept vertex is inside the limit by
construction — it is the *tangent* that is past it, so the test had to fit the circle and read the
tangent instead. And asserting only that `flat_top` *changes* the profile passed without its height
correction, since squaring the top off moves the skirt either way; the closed form
`height + inset.x·cos(a)` is what catches it. Both were my tests being weaker than they looked, not
the implementation being wrong, and both are the same mistake: asserting that something differs
rather than what it equals.

### Scan

| | before | after |
|---|---|---|
| `masks.scad:mask2d_teardrop` | 10 | **0** |
| `masks.scad` total | 34 | **24** |
| triaged gaps | 122 | **112** |
| reachable, of 2527 compared | 1571 | **1581** |

The same ten arguments that took the triaged figure *up* in T169 bring it back down here, to the
number it read before — now meaning something different. It is the clearest illustration this
project has that the figure is only as good as what the instrument can see.

### One of T169's own claims was wrong

The generated page said ``masks.scad`` "has **20** public callables that nothing here compares".
20 is the sum across all three triaged files; `masks.scad` has **16**. The template was handed a
total where it asked for a per-file figure, and the mistake is invisible in the rendered page —
both numbers are plausible, and nothing compared them.
`test_the_page_does_not_credit_one_file_with_every_files_uncompared_callables` now asserts both
figures appear where they belong, and asserts they differ, so the test stops being able to pass
vacuously if the counts ever coincide. Corrected rather than carried forward: the per-file list it
introduces was the whole point of that section, so a wrong count in its first sentence undercuts
it.

### Found and not fixed

* **A large asymmetric `inset` on a very obtuse edge folds the outline over itself.** Two of the
  648 combinations in the sweep — `mask_angle=150` with `inset=(2,1)` and no `flat_top` — produce a
  self-intersecting path, which has no interior to subtract. **Upstream folds on exactly those two
  and no others**, checked under OpenSCAD, so it is replicated rather than guarded and the sweep
  pins it in both directions. Guarding it would be a deviation from BOSL2, and worth doing
  deliberately rather than as a side effect of this task.
* **The twelve unported `masks.scad` constructors** from T169 (row 34) are untouched.
* **`Mask2D.tear` keeps upstream's callable name only through `PORTED_AS`.** Nothing in the port
  spells it `teardrop`, and whether to rename the method — `teardrop` is free as a `Mask2D`
  method — is an API question this task did not need to settle.
* **`mask2d_roundover` is missing the same dimension spellings**, and is now the largest row left
  in `masks.scad` at 6: `h`/`height`, `cut`, `joint`, plus `quarter_round` and `clip_angle`. Read
  upstream's resolution before assuming this is a transfer of `_teardrop_dimensions` — the `joint`
  and `cut` forms are identical, but **the `height` correction is not**: the teardrop adds
  `+inset.x·cos(a)` when `flat_top`, and the roundover adds `−inset.x·cos(a)` when **not**
  `flat_top` *and* the edge is acute. `clip_angle` also lets `r` and `height` be given *together*,
  which no other mask does, and `quarter_round` changes which bound `clip_angle` is checked
  against. Sized as its own task, not a rename.
  **Closed by [T171](#t171--the-roundover-you-can-clip-)**, which found all four of those warnings
  right and the four branches to be one relation.

## T169 — The callables the scan cannot see ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2, published and checked), C-21 (one
quantity, every conventional spelling).

**Why:** T168's successor list named three features. Sizing the largest of them meant re-reading
`masks.scad`, and counting what the scan actually reaches turned up something ahead of all three.

### Two correct instruments, and a callable unmeasured between them

| instrument | question | granularity |
|---|---|---|
| `docs/_covgen.py` | is this **file** ported? | one upstream file — `masks.scad`: *ported* |
| `docs/_argcovgen.py` | can each of this **callable's** arguments be given? | callables whose *name* it finds in the port |

Upstream's `mask2d_teardrop` is this port's `mask2d_tear`. So the argument scan skipped that name
**exactly as it skips a name nobody ported**, the coverage table called its file ported, and
thirteen arguments had never been compared with anything.

Neither instrument was wrong. Nothing joined them up.

Ten of the thirteen are gaps: the 2-D mask family's `inset`, `mask_angle`, `flat_top` and
`excess`, the teardrop's own `angle`, and the `d`/`h`/`height`/`cut`/`joint` spellings of its one
dimension. The page had always carried the caveat — *"whether a name is ported at all is the
coverage table's question"* — and the caveat was the hole: that table answers per **file**, so for
a file it calls ported, nothing said which of its callables were.

### `PORTED_AS`, read in both directions

T164 asserted each argument-rename row both ways because a wrong row marks an argument reachable
while nothing says otherwise. A callable rename is the same hazard one level up and sharper: a
wrong row hides **a whole callable's arguments**, and hides them while reporting success. So each
row is checked against upstream's headers, against this port's signatures, and against being a
rename at all — a row for a name the port already has under upstream's spelling is dead weight that
reads as if it did something.

### The rest is published, not inferred

`skipped()` lists the public callables the scan does not compare, per triaged file, with a note
each:

| file | public | compared | not compared |
|---|---|---|---|
| `masks.scad` | 27 | 10 | **16** |
| `shapes2d.scad` | 29 | 26 | 3 |
| `shapes3d.scad` | 31 | 30 | 1 |

Of the 16 in `masks.scad`: two are deprecated upstream (`rounding_angled_edge_mask` and
`rounding_angled_corner_mask`, which upstream forwards), two are attachment operators
(`corner_mask`, `face_mask`), and **twelve are mask constructors this port does not have** — the
corner and cylinder-rim cutters, `mask2d_dovetail`/`ogee`/`rabbet`/`smooth`, `polygon_edge_mask`,
`rounding_hole_mask` and `teardrop_edge_mask`.

That a file can be "ported" with twelve of its public constructors absent is the coverage table's
granularity. Recorded here rather than fixed.

### The denominator was wrong too

```
_HEADER = re.compile(r"^[ \t]*(?:module|function)[ \t]+([A-Za-z_]\w*)[ \t]*\(", re.M)
                       ^^^^^^^
```

That `[ \t]*` meant a `function` declared **inside** a module body counted as an upstream
callable. `rounding_edge_mask` declares `make_path` and `getarc` in its own; `shapes3d.scad` has
16 such, `masks.scad` 15, `joiners.scad` 8. Anchored at column 0:

| | before | after |
|---|---|---|
| upstream callables | 2146 | **2095** |
| arguments they carry | 10453 | **10366** |

**The obvious test for this would have passed with the bug back in.** The fixture is checked in, so
un-anchoring the pattern changes nothing until somebody runs `--refresh` — both of the
fixture-reading tests passed under that control. `test_the_parser_itself_refuses_an_indented_declaration`
reads the pattern's behaviour directly, on the shape of source it got wrong.

### Closing a blind spot raises the gap count

Which is the honest direction, and worth saying plainly: a fix to an instrument that only ever
improved the headline would be the suspicious kind.

| | before | after |
|---|---|---|
| callables compared | 251 | **252** |
| arguments in scope | 2514 | **2527** |
| reachable | 1568 | **1571** |
| triaged gaps | 112 | **122** |
| `masks.scad` | 24 | **34** |

`render()` needed the same fix as `residue()`: its `in_scope` still matched on the bare name, so
the teardrop's ten gaps came off a total that had never counted its thirteen arguments, and the
page rendered 1558 of 2514 — a number belonging to neither reading.

### The tests

| Test | What it pins |
|---|---|
| `test_every_rename_names_a_callable_upstream_really_has` | the left-hand side, against the pinned tree |
| `test_every_rename_names_a_callable_this_port_really_has` | the right-hand side, against the port |
| `test_a_rename_is_not_a_name_upstream_already_shares` | that a row is not dead weight |
| `test_the_renamed_callable_is_actually_compared_now` | the ten gaps, by name and count |
| `test_every_uncompared_callable_in_a_triaged_file_has_a_note` | the triage claim's boundary |
| `test_no_note_describes_a_callable_that_is_compared` | and that no note goes stale |
| `test_a_triaged_files_callables_are_accounted_for_one_way_or_the_other` | compared ∪ listed = every public callable |
| `test_no_upstream_local_helper_is_counted_as_a_callable` | by name, not by count |
| `test_the_parser_itself_refuses_an_indented_declaration` | the pattern, independent of the fixture |
| `test_the_denominator_is_the_column_zero_declarations` | 2095 |
| `test_the_scan_compares_what_it_says_it_compares` | 252, a vacuity check on the headline |
| `test_the_triaged_gap_total_went_up_when_the_blind_spot_closed` | 122, and the direction |

Three negative controls: ignoring the rename table — the original blind spot — fails 5, resolving
the rename but comparing against the wrong signature fails 2, and un-anchoring the pattern fails
exactly the one test that reads the pattern rather than the fixture.

### Found and not fixed

* **`Mask2D.tear(maxgap=)` is a parameter that does nothing**, and it is not BOSL2's — the name
  appears **nowhere** in the pinned tree. It is documented "Maximum gap height (unused, kept for
  compatibility)" and discarded in the body with `_ = maxgap`. That is T158's defect class
  (SPEC B-9 / B-3, a declared option that quietly does nothing) sitting in the one corner no
  instrument had looked at, which is why it survived: the scan reads upstream's arguments against
  the port's, and an argument the port has that upstream has *not* is invisible to it in either
  direction. **Removed by [T170](#t170--the-teardrop-nothing-had-measured-).**
* **The teardrop's ten gaps**, now visible and unbuilt. The four family arguments are the same
  ones T166–T168 built on the other three profiles, so this is a well-understood M.
  **Closed by [T170](#t170--the-teardrop-nothing-had-measured-).**
* **The twelve unported mask constructors** listed above, and the two attachment operators.
* **The scan still cannot see an argument this port has and upstream does not.** `maxgap` was
  found by reading, not measuring. The inverse scan — port arguments with no upstream counterpart
  — would be a different instrument, and would have caught it.

## T168 — The chamfer you can state six ways ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2, published and checked), D-5 (a
dimension with two conventional spellings accepts both), S-26c (a mask names its size measure the
way the rest of the library does), E-4 (bad input raises, naming the fix).

**Why:** T167 recorded the chamfer's `edge` and `angle` spellings as the next tranche — "a
five-way dimension resolution (law of sines, and a quadratic for the `edge` forms), not a geometry
one". Reading upstream for it turned up something larger.

### Six spellings, four quantities

| spelling | measures | relation to the set-backs |
|---|---|---|
| `x`, `y` | the set-backs **along each face** | the legs themselves |
| `width` | the slanted face's horizontal **run** | `x = width + y·cos(a)` |
| `height` | the slanted face's vertical **rise** | `y = height / sin(a)` |
| `edge` | the slanted face's **length** | law of cosines |
| `angle` | the slant's lean from **vertical** | law of sines; defaults to `a/2` |

`cos(90) = 0` and `sin(90) = 1`, so **the two pairs coincide at a right angle.** That is the whole
reason this profile could call its two legs `width`/`height` and be correct — a right angle was
the only edge it could build.

### T167 falsified two rename claims without touching them

T167 made `mask_angle` general and so pulled the pairs apart. It left:

* the port's `width`/`height` denoting upstream's `x`/`y`, so
  `Mask2D.chamfer(width=6, height=4, mask_angle=120)` did not build what
  `mask2d_chamfer(width=6, height=4, mask_angle=120)` builds upstream;
* the argument scan recording that upstream's `w` "is upstream's own second spelling of `x`, so
  the same `width`", and `EXPANSIONS['h'] → height` as "one dimension, named for what it
  measures".

Both records had been **true when written**. Nothing changed them; the thing they described moved.

**The scan could not have caught this.** It compares *names*, and the names still matched. What
moved was what they denote — the one thing a vocabulary table asserts and nothing checks. So four
arguments sat counted-reachable while unreachable, which is the mirror image of the risk
`docs/bosl2_arguments.rst` warns about in its own preamble ("a renaming this table does not know
about looks exactly like a gap").

Hence the headline figure moves by **2** while **six** rows become true:

| | before | after |
|---|---|---|
| reachable, of 2514 compared | 1566 | **1568** |
| triaged gaps | 114 | **112** |
| `masks.scad` | 26 | **24** |
| `mask2d_chamfer` | 2 | **0** — its first row to close completely |

### S-26c is amended, not withdrawn

The requirement said "`width`/`depth`/`length` rather than `x`/`y`", and a test asserted
`"x" not in parameters`. The *rule* — name the measure, not the axis — stands. Its **premise** was
false: `x`/`y` were never axis names for the quantities `width`/`height` describe. So the rule now
says it applies where the measure and the axis name the same thing, and `mask2d_chamfer` keeps all
four names with exactly one meaning each (SPEC §13 rule 5 keeps the ID).

The abbreviations stay out. Upstream's `w` and `h` reach their arguments by the full word, as
everything else in this port does; `w` is recorded as an `EXPANSIONS` row rather than a parameter,
which is honest because upstream genuinely treats `w` and `width` as one argument.

### Nothing released moves

At `mask_angle=90` the new reading of `width`/`height` is arithmetically the old one, so every
call that was possible in 0.8.0 builds the same outline —
`test_the_right_angled_chamfer_is_unchanged` asserts that against a transcription of the
construction replaced, at four shapes. `chamfer_edges` passes the two positionally and only ever
sweeps a cuboid's right-angled edges, so it is unaffected too. The only behaviour that changes
meaning is the angled chamfer T167 added, which is unreleased, and it changes to upstream's.

### Three of upstream's behaviours here are traps

Each is pinned rather than smoothed, and each cost a wrong test first:

| | what it does | why it surprises |
|---|---|---|
| the `edge` forms | a **quadratic**; upstream takes the larger root | both roots are real triangles on the same two lengths, so asking by `x` and `edge` at `mask_angle=30` with legs 6 and 4 returns **6.3923**, not the 4 you started from |
| just above the quadratic's floor | an obtuse edge still has no chamfer | `cos(a) < 0` holds the larger root negative, and upstream's *second* assert is what refuses it |
| `width` alone | **not** symmetric off a right angle | upstream resolves it as `width/tan(lean)` rather than from the triangle — while `edge` alone *is* symmetric at every angle |

My first draft of the tests asserted the opposite of all three. The implementation was already
upstream's; the tests were inventions, and fixing them is what established that the root choice,
the obtuse floor and the width asymmetry are upstream's own.

### The tests

| Test | What it pins |
|---|---|
| `test_the_right_angled_chamfer_is_unchanged` | the released shape, against the old code |
| `test_the_two_pairs_coincide_at_a_right_angle_and_only_there` | why one name carried both meanings, and why it cannot now |
| `test_the_names_denote_four_different_quantities` | **the test that would have caught T167** |
| `test_an_edge_length_closes_the_triangle_by_the_law_of_cosines` | the `edge` forms, by the law of cosines rather than by recovery |
| `test_the_larger_of_the_two_triangles_is_the_one_built` | upstream's root choice, which recovery cannot state |
| `test_the_angle_is_the_slants_lean_away_from_vertical` | `angle`, measured off the outline at five mask angles |
| `test_an_edge_on_its_own_is_the_symmetric_chamfer` | the default lean |
| `test_an_edge_and_a_lean_together_fix_the_slant_outright` | the slant's length and direction, no leg involved |
| `test_a_height_and_a_lean_keep_the_rise_and_the_lean` | `height` as the rise, which `y` cannot state |
| `test_a_width_on_its_own_keeps_the_run_it_was_given` | and that it is *not* symmetric, unlike `edge` |
| `test_giving_nothing_says_what_to_give` | D-2: every dimension optional, so the empty call names the menu |
| `test_an_over_determined_chamfer_is_refused_naming_the_conflict` | upstream's eight conflict checks |
| `test_every_dimension_must_be_positive` | five spellings × two bad values |
| `test_a_lean_the_edge_cannot_hold_is_refused_on_upstreams_own_condition` | `angle > mask_angle − 90`, over a table of eight |
| `test_an_edge_too_short_to_span_the_corner_is_refused` | both of the quadratic's failure modes, separately |
| `test_every_spelling_builds_a_simple_polygon` | T89/T90's defect, five spellings × five angles |
| `test_an_inset_chamfer_keeps_its_legs_whichever_spelling_asked_for_it` | that `inset` is measured from the moved vertex by either pair |
| `test_the_abbreviations_stay_out_of_the_signature` | S-26c, as amended |
| `test_the_scan_no_longer_records_a_rename_that_is_not_one` | the instrument that could not see this |

Four negative controls, each failing the right thing: **treating `height` as the leg — which is
exactly T167's bug — fails 6 cases**, treating `width` as the leg fails 11, taking the quadratic's
smaller root fails 10, and dropping the lean guard fails exactly the four non-fitting rows.

T167's own test file was rewritten to say `x=`/`y=` at its ten call sites, since the legs are what
it always meant; its two right-angled calls stay positional on purpose, because that is the claim
`test_the_right_angled_chamfer_is_unchanged` makes.

`_chamfer_legs` came to 60 lines and `tests/test_function_length.py` refused it, so it is three
functions — the checks, the `width` branch, the dispatch — rather than a raised budget (PLAN S-2).

### Found and not fixed

* **`partition_mask` carries a bare `w` parameter** — the only other upstream callable declaring
  `w`, which is the sense in which it is the last of *that* abbreviation. It is **not** the last
  abbreviation in a public signature, as this entry first claimed: `Mask2D.tear` takes `r` with no
  `radius`, and the five `*_threaded_rod` constructors take `d` and `l`. The four
  `edge_profile`/`corner_profile`/`face_profile`/`edge_profile_asym` methods offer `r`/`d`
  *alongside* `radius`/`diameter`, which is a different question — whether to keep BOSL2-compat
  aliases — and needs deciding before S-26c can be asserted signature-wide.
* **The cove's `bulge` and `quarter_round`, and `h`/`height` on the cove and the roundover.**
  Still the missing half of `flat_top`'s purpose: matching roundings across edges of *different*
  angle needs the size given as a height.
* **`rounding_edge_mask` and `fillet` still take no `rounding`/`chamfer`** end treatments. Twelve
  arguments and the largest row left in `masks.scad`, but a **construction** change rather than a
  resolution one: upstream builds that cutter as a swept vertex array (`vnf_vertex_array` over a
  per-column `pathlist`, each column blended into the end face through three plane
  intersections), where this port extrudes a 2-D profile with a taper. That is an L, and it
  carries a backend question the extrusion route does not.

## T167 — The other two profiles at an angle ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2, published and checked), D-5 (a
dimension with two conventional spellings accepts both), E-4 (bad input raises, naming the fix),
S-26 (masks are first-class shapes).

**Why:** T166 generalised `mask2d_roundover` to any edge angle and left `_mask_corner` and
`_mask_skirt` general, recording this as the smallest open row in `masks.scad`. The cove and the
chamfer were still right-angled.

### The three treatments differ in exactly one number

| treatment | meets each face at | because |
|---|---|---|
| roundover | `radius / tan(a/2)` | its arc is **tangent** to both faces |
| cove | `radius` | its arc is **centred on the vertex** |
| chamfer | its two leg lengths | the caller gives them, and they are **independent** |

That is the whole of the shared helper's `joint` argument — generalised here to take a second
distance, because the chamfer is the one treatment whose two legs are not the same number. And it
is the one thing `arc()` cannot check on your behalf: it reads only the faces' *directions*, which
is exactly how T166's deliberately wrong joint distance passed every test it had.

### Each curve against its own closed form

| | claim | how it is checked |
|---|---|---|
| cove | the circular sector `π r² a/360` | converges **down** onto it as the arc refines, since an inscribed polygon falls short |
| cove | every scoop point is `radius` from the vertex | to 9e-16 at every angle |
| chamfer | the triangle `w·h·sin(a)/2` | **exactly** — a chamfer is a polygon, so there is no arc to discretise |
| chamfer | the slant obeys the law of cosines | a separate claim: a sheared quadrilateral could enclose the same area with the wrong slant |

Both right-angled profiles come out **bit-for-bit unchanged**, asserted against transcriptions of
the implementations replaced rather than against the new formulae.

`inset` arrived on both with the shared helper, so it is measured rather than assumed: the test
recomputes upstream's vertex term — `inset.x/sin(a) + inset.y/tan(a)` — independently, and checks
the scoop is still a radius from *there* and the chamfer's two legs still their own lengths.

### The fit check was the thing to get wrong

A chamfer fits only when

```
width > height · cos(mask_angle)
```

or its slanted face doubles back across the corner. That term is **zero at a right angle and
negative at any obtuse one**, so a port that built only right angles never needed it — and the
first version of this change guarded upstream's *inset* condition (`corner[2].x > 0`) instead,
which cannot fail for a positive width without an inset. It built four shapes upstream refuses:

| | upstream | what the wrong guard built |
|---|---|---|
| `chamfer(1.5, 3.0, mask_angle=30)` | refused | area 1.125, simple outline |
| `chamfer(2.0, 4.0, mask_angle=45)` | refused | area 2.828, simple outline |
| `chamfer(1.0, 5.0, mask_angle=20)` | refused | area 0.855, simple outline |

Each has a positive area and a non-self-crossing outline, so **nothing but that inequality tells
them apart** — which is why the test asserts against the condition itself across a table of eight
cases rather than against a hand-picked failure. Upstream's inset guard is in too, under its own
message, since this port now takes an inset here.

### And a D-5 row closed on the way past

`mask2d_roundover` has taken `radius` and `diameter` for releases; `mask2d_cove` took only the
radius. It takes both now, through the shared `pick_radius`, so giving both raises.

### The measurement

| | before | after |
|---|---|---|
| reachable, of 2514 compared | 1559 | **1566** |
| triaged gaps | 121 | **114** |
| `masks.scad` | 33 | **26** |
| `mask2d_cove` | 8 | **4** |
| `mask2d_chamfer` | 5 | **2** |

### The tests

| Test | What it pins |
|---|---|
| `test_the_right_angled_cove_is_unchanged` | the default cove, against the old code |
| `test_the_right_angled_chamfer_is_unchanged` | the default chamfer, the same way |
| `test_flat_top_is_a_no_op_at_a_right_angle_for_both` | why the argument could be absent this long |
| `test_each_treatment_meets_the_face_where_its_own_geometry_says` | the one difference between the three |
| `test_the_cove_encloses_the_circular_sector` | the sector, and that refining converges |
| `test_every_point_of_the_scoop_is_one_radius_from_the_corner` | centred on the vertex, not tangent |
| `test_an_inset_cove_still_scoops_a_radius_from_the_corner_it_moved_to` | `inset`, newly offered |
| `test_the_cove_takes_a_diameter_as_well_as_a_radius` | D-5 |
| `test_the_chamfer_encloses_the_triangle_its_two_legs_make` | the area, exactly |
| `test_the_chamfers_slant_obeys_the_law_of_cosines` | the slant, which the area does not give |
| `test_an_inset_chamfer_keeps_both_leg_lengths_from_the_corner_it_moved_to` | `inset`, both legs |
| `test_a_chamfer_that_cannot_fit_is_refused_on_upstreams_own_condition` | the inequality, over eight cases |
| `test_an_inset_that_swallows_the_chamfer_is_refused_separately` | upstream's second guard |
| `test_an_angle_that_is_not_an_edge_is_refused_naming_the_caller` | E-2, both constructors |
| `test_both_profiles_stay_simple_polygons` | T89/T90's defect, at every angle |
| `test_the_three_treatments_are_still_three_different_shapes` | T89's defect specifically |
| `test_the_scan_no_longer_reports_the_angle_on_either` | the measurement that opened the task |

Three negative controls, each failing the right thing: the cove given the roundover's tangent
distance fails 16 cases, the chamfer's two legs collapsed to one fails 15, and the fit check
dropped fails exactly the three non-fitting rows.

One test needed loosening for an honest reason rather than a convenient one:
`test_the_three_treatments_are_still_three_different_shapes` compares against `π r²/4`, and an arc
of 32 segments is 0.011 short of the true sector. The arc is refined to `fn=512` rather than the
tolerance widened, because the claim is about π and deserves the tolerance π deserves.

### Found and not fixed

* **The chamfer's `edge` and `angle` spellings.** Upstream resolves its two legs from any of
  `edge`, `angle`, `x`/`w`/`width` and `y`/`h`/`height` — a five-way resolution using the law of
  sines, and a quadratic for the `edge` forms, with its own conflict checks. This port takes the
  two legs directly. That is a dimension-resolution tranche (a D-5 family), not a geometry one.
  **Closed by [T168](#t168--the-chamfer-you-can-state-six-ways-)**, which found the tranche was
  not only a resolution: `w`/`width` and `h`/`height` are *not* the two legs but the slanted
  face's own run and rise, equal to the legs only at a right angle. So this task, by generalising
  `mask_angle`, left the port's `width`/`height` denoting upstream's `x`/`y` and left two of the
  argument scan's rename rows asserting an identity that had just stopped holding.
* **The cove's `bulge`**, which lifts the scoop off the circular arc onto one through a point that
  far off the chord, and **`quarter_round`**, which cuts the corner square instead of scooping it.
* **`h`/`height` on both, and on the roundover.** This is the half of `flat_top`'s purpose that is
  still missing: matching roundings across edges of *different* angle needs the size given as a
  height, and all three profiles take only the radius or the legs.
* **`edge_profile` and friends still pass no `mask_angle`.** The 2-D profiles can be built at any
  angle now and the 3-D `rounding_edge_mask` takes one, but the *attachment* operators
  (`edge_profile`, `face_profile`, `corner_profile`) sweep a mask along a cuboid's edges, which
  are all right-angled. Upstream sets `$edge_angle` per edge from the parent's geometry and the
  masks default to it — a mechanism this port has no equivalent of, and the reason the angled
  masks must still be positioned by hand on a non-box solid.

## T166 — The edge that is not a right angle ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2, published and checked), G-8 (a
parameter the port advertises but does not build refuses as *unimplemented*, not as bad input),
S-26 (masks are first-class shapes), E-2 (a message names the fix).

**Why:** T165 read `masks.scad` and recorded the same quantity missing under three names:

| upstream | spelled | this port, before |
|---|---|---|
| `rounding_edge_mask(ang=)` | the dihedral angle of the edge | absent |
| `mask2d_roundover(mask_angle=)` | the same angle, on the 2-D profile | absent |
| `fillet(angle=)` | the same angle again | **refused** anything but 90 |

`fillet` did not merely lack it. It raised:

```
fillet(): only 90-degree edges (angle=90) are supported in this port.
```

so a prismoid's sloped edge, a pie slice's apex, or any edge of a non-box solid could not be
rounded by this library at all — and BOSL2's own documented example is exactly that:

```python
# masks.scad, the Example under rounding_edge_mask:
#   difference() { pie_slice(ang=70, h=50, d=100, center=true);
#                  #rounding_edge_mask(h=51, r=20.0, ang=70, $fn=32); }
```

### The geometry is one substitution

For a corner of angle `a`, a rounding of radius `r`:

| | general | at `a = 90` |
|---|---|---|
| meets each face at | `joint = r / tan(a/2)` | `r` |
| arc centred along the bisector at | `r / sin(a/2)` | `r·√2` |
| arc sweeps | `180 − a` | `90` |

The right-angled numbers are what the hardcoded construction wrote out, so **the 90-degree
profile has to come out bit-for-bit unchanged** — and `test_the_right_angled_mask_is_unchanged`
asserts that against a *transcription of the implementation that was replaced*, at four radii ×
two insets. A test that re-derived the new formula would pass however far it had drifted.

`arc(corner=P0-P1-P2, radius=)` was already ported and is upstream's own construct, so the bend
itself needed no new code; `_mask_corner` and `_mask_skirt` are upstream's `_inset_corner` split
in two, and `flat_top` came with them. T165's 27-entry anchor table generalised the same way,
because every entry is really a function of `joint`: left at 90 degrees it puts `anchor=RIGHT`
**2.4 radii** adrift on a 45-degree edge.

### The end-to-end measurement

A cross-section check cannot see whether the cutter was aimed correctly *in the solid*, so the
decisive test cuts a real pie slice and measures the **apex clearance** — round a corner of angle
`a` with radius `r` and the nearest remaining material sits `r/sin(a/2) − r` from the edge:

| wedge | mask 70° | mask 90° | mask 120° | wanted |
|---|---|---|---|---|
| 70° | **14.883** | 8.284 | 3.140 | 14.869 |
| 90° | 0.292 | **8.284** | 3.140 | 8.284 |
| 120° | 0.131 | 0.200 | **3.140** | 3.094 |

It discriminates in **both** directions. The obvious alternative — "does the cutter fit inside the
solid?" — does not: a *narrower* mask always fits inside a wider wedge without rounding it, and
measured 0.131 mm of clearance where 3.094 was wanted while leaking only 14 mm³ out of a 120°
wedge against the correct mask's 11 mm³.

### One negative control found a hole in the tests, not in the code

Three controls were run against the implementation:

| control | fails |
|---|---|
| the anchor table left at 90 degrees (what T165 shipped) | 4 cases |
| the cutter forgets to pass the angle to its cross-section | 8 cases |
| the joint distance taken as the radius itself | **nothing, at first** |

The third is the interesting one. `arc(corner=...)` reads only the two legs' **directions**, not
their lengths, so getting the joint distance wrong leaves the bend, the tangency, the enclosed
area and the cut solid all correct — and moves only the excess skirt. Every other geometry
measurement in the file used `excess=0` to keep its closed forms clean, which collapses the skirt
onto the face and hides the error exactly. `test_the_skirt_stands_exactly_the_excess_off_both_faces`
pins it now: the point under the first face is the **mitred corner of both faces offset outward**,
and the point past the second stands the excess off it perpendicularly, directly out from the
tangent point. That control now fails four cases — and not the 90-degree one, where `tan(45) = 1`
makes the two definitions the same number.

Writing that test also caught a sign error in my own first version of it: the second face's
outward normal is `(sin a, −cos a)`, and I had used `(−sin a, cos a)`, which reports every
distance negated. Five cases failed against a correct implementation before the signs were fixed.

### The refusal was also the wrong kind

SPEC G-8 asks for a `Bosl2NotImplementedError` where the port advertises a parameter it does not
build. `fillet(angle=)` raised a `Bosl2ValueError`, which says *bad input* — so it never entered
`tests/test_unimplemented.py`'s list, nothing counted it as debt, and **the only instrument that
found it was T164's argument scan**, which sees a declared argument and cannot see what the body
does with it. A gap recorded as a validation rule is a gap nothing is ratcheting.

The angle is validated once now, in a shared `_check_mask_angle`, which takes the *caller's*
spelling of the argument so that somebody who wrote `angle=` is not told about `mask_angle`
(SPEC E-2). `fillet` calls it directly before forwarding, for the same reason.

### The measurement

| | before | after |
|---|---|---|
| reachable, of 2514 compared | 1556 | **1559** |
| triaged gaps | 124 | **121** |
| `masks.scad` | 36 | **33** |

### The tests

| Test | What it pins |
|---|---|
| `test_the_right_angled_mask_is_unchanged` | the default case moved no geometry, against the old code |
| `test_flat_top_is_a_no_op_at_a_right_angle` | why the argument could be absent this long |
| `test_the_rounding_meets_each_face_at_the_joint` | `r / tan(a/2)`, the number it all turns on |
| `test_the_bend_is_exactly_one_radius_from_its_centre` | tangency, which the joint alone does not give |
| `test_the_skirt_stands_exactly_the_excess_off_both_faces` | the one thing the joint distance sets |
| `test_the_enclosed_area_converges_to_the_closed_form` | the kite less the sector, and that refining converges |
| `test_the_profile_is_a_simple_polygon` | T89/T90's defect, at every angle |
| `test_the_cutter_reaches_the_joint_distance_along_the_first_face` | the extrusion inherits the section |
| `test_the_anchor_box_follows_the_angle` | T165's table, generalised |
| `test_the_mask_rounds_the_wedge_it_is_aimed_at` | end-to-end, through a real boolean |
| `test_a_mask_of_the_wrong_angle_leaves_the_edge_wrong` | its control, failing both ways |
| `test_the_two_backends_build_the_same_angled_cutter` | PAR-5 |
| `test_fillet_builds_the_angle_it_used_to_refuse` | the refusal lifted, against the mask |
| `test_an_angle_that_is_not_an_edge_is_refused_naming_the_argument_the_caller_wrote` | E-2, three spellings |
| `test_the_scan_no_longer_reports_the_angle` | the measurement that opened the task |

`tests/test_shapes3d.py::test_fillet_rejects_non_right_angle` became
`test_fillet_builds_any_angle_two_faces_can_meet_at`, kept in place so the row where the refusal
was pinned now pins the feature.

### Found and not fixed

* **`mask2d_cove` and `mask2d_chamfer` take no `mask_angle` or `flat_top`.** This is now the
  smallest open row in the file and the helpers are already shared: `_mask_corner` and
  `_mask_skirt` are general. What is *not* shared is the curve — a cove is a sector centred on the
  vertex and a chamfer is a chord, so each needs its own reading of upstream's body rather than a
  forward to this one. **Closed by [T167](#t167--the-other-two-profiles-at-an-angle-)**, and the
  reading was indeed the work: the sector and the chord were each three lines, and knowing *which
  distance* each meets the faces at was the whole of it.
* **`rounding_edge_mask` and `fillet` still take no `rounding`/`chamfer`**, the treatments that
  blend the two *ends* of a cutter into the face it stops at. Twelve arguments, one gap.
* **`mask2d_roundover` still has no `cut`, `joint`, `h`/`height`, `quarter_round` or
  `clip_angle`.** The first three are spellings of the one dimension (a D-5 family); `height` is
  the other half of what `flat_top` is for, since matching roundings across edges of *different*
  angle needs both, so the docstring says plainly that only one half is ported.
* **At `excess=0` the roundover profile is degenerate rather than simple** — the skirt collapses
  onto the faces and the path touches itself. Upstream guards this with a `deduplicate` call.
  Pre-existing and family-wide: measured on all five profiles, `chamfer` and `cove` carry
  duplicate vertices at `excess=0` too. Not this task's subject, and `excess=0` is a legal value,
  so it is a defect rather than a limit.
* **Nothing measures this port's masks against upstream's *vertices*.** Every check here is a
  closed form or a property. BOSL2's own `rounding_edge_mask` builds a VNF by a different route
  (a swept `pathlist` rather than an extruded profile), so the two agree on tangency, joint
  distance and anchors without agreeing point for point, and no instrument in this repository can
  say whether that difference matters.

## T165 — The masks nothing could place ✅

**Requirement:** SPEC S-26 (2-D and 3-D masks are first-class shapes), B2-1 (feature compatible
with BOSL2, published and checked), C-10 (one anchor language), S-26c (a mask names its measures
the way the rest of the library does).

**Why:** T164's scan recorded `fillet` as taking no `anchor`, `spin` or `orient`. Reading
`masks.scad` to confirm it turned one constructor into a family:

| | upstream | here, before this task |
|---|---|---|
| `rounding_edge_mask` | `anchor`, `spin`, `orient` | none |
| `chamfer_edge_mask` | `anchor`, `spin`, `orient` | none |
| `fillet` (`shapes3d.scad`) | `anchor`, `spin`, `orient` | none |
| `mask2d_roundover` | `anchor`, `spin` | none |
| `mask2d_chamfer` | `anchor`, `spin` | none |
| `mask2d_cove` | `anchor`, `spin` | none |
| `mask2d_tear` / `step` / `groove` | `anchor`, `spin`, under other names or not at all | none |

All twenty of BOSL2's mask constructors end in `attachable(anchor, spin, …)`, the twelve 3-D ones
with `orient` too. None
of this port's nine took any of the three, so a cutter could only be placed by transforming it
after the fact — and BOSL2's own documented call raised a `TypeError` here:

```python
# masks.scad, the Example under rounding_edge_mask:
#   difference() { cube(size=100, center=false); #rounding_edge_mask(l=100, r=25, anchor=BOTTOM); }
rounding_edge_mask(length=100, radius=25, anchor=Anchor.BOTTOM)  # TypeError, before this task
```

**A gap that uniform is the shape a file-level table cannot show.** `docs/bosl2_coverage.rst` has
`masks.scad` as ported, and it is, module for module — it has been for releases. This is the first
finding the T164 scan made on its own rather than confirming a reading someone had already done.

### The anchor box

`chamfer_edge_mask` is the easy one: upstream gives `attachable` a real `size` of
`[chamfer*2, chamfer*2, l]` and no overrides, so the anchor is plain box arithmetic. Note `l` and
not `l + excess` — the anchor does not move when the excess changes, which is its own assertion.

`rounding_edge_mask` is not a box at all. It is a quarter-round bar in the +X/+Y quadrant with its
sharp edge on the Z axis, so upstream hands `attachable` a **placeholder** `size` of
`[1, 1, length]` and then overrides 27 anchors with functions of the two radii. Reading the anchor
off the placeholder would put `anchor=RIGHT` **half a millimetre** from the axis whatever the
radius was. `_rounding_edge_anchor` transcribes the table, evaluated at the right angle this port
builds (`tan(ang/2)` is 1, the second face lies in +Y, `cutfact` is `1/sin(45) - 1`):

| anchor | point |
|---|---|
| `CENTER`, `LEFT+FWD` | the sharp edge, `[0, 0, 0]` |
| `TOP` / `BOT` | `[0, 0, ±length/2]` |
| `FWD` / `LEFT` | the middle of each flat face, `r_end/2` out |
| `RIGHT` / `BACK` | the far end of each flat face, `r_end` out |
| `BACK+RIGHT` | the arc's nearest point to the edge, `(√2−1)·r_end/√2` on both axes |

where `r_end` is `radius1` at the bottom, `radius2` at the top and their mean across the middle —
the rule `anchor_offset_cyl` already uses along a taper.

**The test transcribes the same table a second time from the same source**, because one
transcription checked against itself passes however wrong it is. And one entry needs no table:
the rounding arc is centred at `(r, r)` with radius `r`, so the point of it nearest the sharp edge
is at `r · (1 − 1/√2)` on both axes — exactly where upstream's `cutfact` puts `BACK+RIGHT`. If
both transcriptions were wrong the same way, that one still says so.

The 2-D profiles are the easy half and were still wrong by omission: upstream passes
`two_d=true, path=path`, which is **extent** anchoring on the outline, and
`pybosl2._anchoring.path_anchor_2d(…, HULL)` has been exactly that arithmetic since T159. For an
L-shaped mask profile the distinction is not academic — a bounding-box corner of one is a point no
part of the mask reaches.

### Nothing existing moves

`anchor=CENTER` resolves to the geometry's own centre point, which for both of these is the origin,
so the default is a **no-op** — upstream's too. That is what lets a mask keep sitting in the corner
it cuts (D-10 is about shapes, not cutters) and what makes the change invisible to `edge_profile`,
`corner_profile`, `face_profile`, `Mask3D`, `cubetruss` and `tripod_mounts`, none of which pass an
anchor. `test_the_centre_anchor_moves_nothing` is that guarantee, per profile.

### The measurement

`masks.scad` is the third file triaged argument by argument, and the first read because the scan
pointed at it:

| | before | after |
|---|---|---|
| reachable, of 2514 compared | 1537 | **1556** |
| triaged gaps (now 3 files) | 91 | **124** |
| unread upper bound | 886 | **834** |
| `masks.scad` | 52, unread | **36**, each with a note |

Triaging corrected the scan twice, both in the direction a vocabulary table is allowed to err:

* `except` expands to **`except_corners` as well as `except_edges`** — the port says which kind of
  thing is being excluded — so `corner_profile(except=)` was a false alarm.
* `mask2d_chamfer`'s `x`, `y` and `w` are S-26c's renames to `width`/`height`, recorded against
  that one callable rather than globally, because `x` and `y` are coordinates elsewhere in BOSL2
  (`mask2d_dovetail` takes both meanings in one signature).

### The tests

| Test | What it pins |
|---|---|
| `test_the_anchor_lands_where_bosl2_puts_it` | all 27 override entries, transcribed twice |
| `test_the_diagonal_anchor_is_the_arcs_own_point` | the one entry derived, not transcribed |
| `test_bosl2s_own_documented_example_lands_on_the_cube_it_cuts` | `anchor=BOTTOM` against `cube(100)` |
| `test_the_chamfer_cutter_anchors_on_the_box_upstream_declares` | the plain `size=`, and that `excess` does not move it |
| `test_the_spin_turns_about_the_anchor_and_not_about_the_corner` | `attachable`'s order, both ways |
| `test_the_orient_sends_the_cutters_axis_where_it_is_pointed` | `orient` |
| `test_fillet_forwards_all_three` | the forward, against the mask |
| `test_a_profiles_anchor_lands_on_its_own_outline` | extent anchoring, not the box |
| `test_a_profile_spins_about_the_origin_after_it_is_anchored` | 2-D spin as a point reflection |
| `test_the_centre_anchor_moves_nothing` (×2) | every existing caller is unaffected |
| `test_every_mask_constructor_can_be_placed` | the family-wide statement, keyword-only |
| `test_an_anchor_moves_the_cutter` | a declared option that does something (PLAN X-8) |
| `test_the_two_backends_place_a_mask_identically` | PAR-5, through the façade |
| `test_the_scan_no_longer_reports_the_placement_arguments` | the measurement that opened the task |

Three negative controls were run against the implementation: reading the anchor off the declared
`[1, 1, length]` box fails 26 cases, box anchoring for the 2-D profiles fails 6, and spinning
before the anchor move fails exactly the one test about the order.

### One defect the new example found

`rounding_edge_mask` had no rendering example, which PLAN §5 asks of anything that produces
geometry, so this task added BOSL2's own documented one. The repo type-checks every docstring
example under `mypy --strict`, and it failed:

```
error: Unsupported operand types for + ("Point" and "Anchor")
```

`Anchor.__add__` returns a `Point`, so a **three**-term anchor sum -- which is how a *corner* is
named, and how this library writes it throughout its own tests -- asks `Point + Anchor` for the
third term. It has always worked (an `Anchor` is iterable and indexable, so `np.asarray` builds a
vector from it), but an `Anchor` is an `Enum` and not a `Sequence`, so the annotation turned it
away. `tests/test_docstring_examples.py` says what to do about that: *"An example is user code --
fix the signature it exercises, and never add a `# type: ignore` to an example"* (PLAN D-P5a). So
`Point.__add__`, `__radd__`, `__sub__` and `__rsub__` accept an `Anchor`. No runtime change, and
the three-term spelling now type-checks for callers too.

### Found and not fixed

* **`rounding_edge_mask` has no `ang`.** Upstream rounds an edge of any dihedral angle between 0
  and 180; this port builds the right-angled cutter and `fillet` refuses anything else by name.
  The override table is a function of `ang`, so the anchors and the geometry are one task.
  **Closed by [T166](#t166--the-edge-that-is-not-a-right-angle-)**, and they were indeed one task.
* **None of the family takes the `rounding`/`chamfer` arguments**, which treat the two *ends* of a
  cutter so it can be blended into the face it stops at — six arguments on `rounding_edge_mask`
  and the same six on `fillet`, which are one gap because the second forwards to the first.
* **`edge_profile` sweeps a hardcoded `size[axis] + 0.1`** where upstream has an `excess`
  argument, defaulting to 0.01. `face_profile` forwards to it and `edge_profile_asym` has it too.
  A constant in the body where upstream has an argument.
* **`corner_profile` has no `axis`**, so the corner cutter's profile is always read in the Z
  corner; upstream turns it with `rot(±120, v=[1,1,1])` for X and Y.
* **The 2-D profiles are missing the family arguments** `mask_angle` (the non-right-angled edge,
  which is the same gap as `ang` above), `inset`, `flat_top`, `quarter_round`, `clip_angle` and
  `bulge`, and the `cut`/`joint`/`h`/`height`/`d` spellings of their one dimension. `Mask2D.cove`
  has no `diameter` where `Mask2D.roundover` has one, which is a D-5 row of its own.
* **`fillet` defaults `excess` to 0.01 and `rounding_edge_mask` to 0.1.** Upstream's own two
  spellings of this mask disagree the same way (the `function` form says 0.1, the `module` form
  0.01), so this is inherited rather than invented — but two cutters that differ by 0.09 mm
  depending on which name you call is a C-21 question.
* **`pybosl2/sdf/shapes3d.py::rounding_edge_mask` is a second, simplified implementation** (one
  radius, no taper) that nothing in the package, the tests or the docs calls. The façade one
  builds on either backend, so this looks like a leftover rather than a backend specialisation.
* **Three of the six 2-D profiles have no upstream name the scan can compare.** `mask2d_tear` and
  `mask2d_step` build what upstream calls `mask2d_teardrop` and `mask2d_rabbet` — a B2-3 question,
  since BOSL2's names are meant to be kept — and upstream has no `mask2d_groove` at all. All three
  gained `anchor` and `spin` anyway, because one family takes one vocabulary (C-21); none of the
  three appears in the scan's gap table, which only compares names that match.
* **`Mask3D.roundover`, `.chamfer` and `.groove` still take none of the three**, and S-26's new
  sentence is scoped to exclude them on purpose: upstream has no module of any of those names, so
  there is no `attachable()` call to read an anchor box off. `reorient` over their own bounding box
  is *a* rule, not *the* rule, and it is not even a safe no-op — `reorient` centres on the box
  first, which moves a cutter that is not centred on its own box. T160 measured three candidate
  rules before picking one for `cross`; the same is owed here.
* **Three upstream 2-D profiles are not ported:** `mask2d_smooth` (a continuous-curvature
  roundover with a `k` parameter), `mask2d_dovetail` and `mask2d_ogee`. That is the coverage
  table's question rather than this scan's — the scan only looks at names that exist here — but it
  came out of reading the file, so it is recorded here.

## T164 — The arguments upstream has ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2, published and checked rather than
asserted), C-21 (one operation, one name), PLAN B-P2 (name differences live in one table).

**Why:** T162 and T163 each found a missing argument by *reading* a `.scad` file, and each
recorded the same successor. T163's closing note put it plainly:

> The instrument this task calls for does not exist: an argument-level scan of the port against
> the BOSL2 sources. Nine arguments were found by *reading* `shapes2d.scad` and `shapes3d.scad`,
> which is not a method that scales to the catalogue.

`docs/bosl2_coverage.rst` already compares this port to upstream, but one **file** at a time,
which is exactly the granularity at which one argument is invisible. Everything else that
measures B-9 compares the two backends to each other, so an argument **neither** backend has
passes all of it.

### The instrument

`docs/_argcovgen.py` parses the `module` and `function` headers of the BOSL2 tree the project
pins and compares them to the signatures of the pybosl2 callables of the same names. The parsed
headers are committed (`docs/bosl2_signatures.json`), so neither the docs build nor the test suite
needs the network, and `--refresh` re-reads them from the pinned tree. The result is published as
`docs/bosl2_arguments.rst`, beside the coverage table and from the same pin.

A name declared as both a module and a function -- which is most of BOSL2's shapes -- is read as
one callable with the union of the two argument lists, because a caller of this port cannot tell
which upstream spelling it is standing in for. The port side is the union of every public
spelling of a name, which is the generous direction and the right one: B-9 makes the façade the
union of what the backends build, so an argument reachable through *any* spelling is reachable.
Which backend has it is PAR-4's question and `tests/test_option_parity.py`'s instrument.

### The first thing it measured was the pin

`docs/_covgen.py` pinned **v2.0.751** (`df336a2c`). T163 read `shapes3d.scad` from **master**. At
the pinned tree the header is

```
module text3d(text, h, size=10, font, spacing=1.0, direction="ltr", language="en", script="latin",
```

-- no `em`, no `thickness`, no `atype`, no `center`. A scan against that tree would have reported
`em` as an argument upstream does not have, the week after it was built because upstream has it.
**A port cannot be measured against a tree older than the source it was read against**, so the
pin moved to **v2.0.791** (`8158a705`) before anything else. The same 56 files; 1573 → **2146**
callables; and `text3d` now reads

```
module text3d(text, h, size, font, spacing=1.0, direction="ltr", language="en", script="latin",
              height, thickness, atype="baseline", center=false, em, anchor, spin=0, orient=UP)
```

which is T152's, T163's and this task's work, upstream.

### What it measures

| | |
|---|---|
| upstream callables | 2146, carrying 10453 arguments |
| names that exist in pybosl2 | **251**, carrying 2514 arguments |
| of those, reachable | **1537** -- under upstream's name or this port's |
| triaged gaps (`shapes2d.scad`, `shapes3d.scad`) | **91**, each with a note saying what it would take |
| not yet read (26 other files) | **886**, an upper bound rather than a gap count |

The 886 is explicitly *not* a gap count. A rename this port made that the table does not know
about looks exactly like a missing feature, so each of those files needs reading before its
number means anything; `threading.scad` alone accounts for 218 and is mostly the `lead_in*`,
`blunt_start*` and `end_len*` alias families.

### The renames are tested harder than the scan

BOSL2 writes OpenSCAD's abbreviations, because OpenSCAD has no keyword-only arguments and every
call site is positional. This port spells them out, so 53 rows of `EXPANSIONS` say "these two
names are one argument": `r`/`radius`, `cap_h`/`cap_height`, `r_maj`/`major_radius`,
`except`/`except_edges` (forced -- `except` is a Python keyword), `id`/`inner_diameter` (forced --
`id` shadows a builtin).

A row with a typo in it marks **every** instance of that argument reachable, and nothing says
otherwise. That is strictly worse than a false alarm, so each row is asserted in three ways: the
pybosl2 spelling must appear in some public signature, the BOSL2 spelling in some upstream header,
and the two may not be the *same* name. **Three failed on the first run, all guesses of mine** --
`cp` claimed a `center_point` this port has not got, `n` claimed a `segments`, and `isize` renamed
a name to itself, which can never change an answer and reads as though it had.

Six rows change no answer today and are kept anyway: the numbered inner and outer radii, which
`SdfBackend._OWN_NAMES` keeps in upstream's spelling, so the union of the public spellings already
holds them. The CSG side really does make that rename, and a table describing whichever backend is
currently the more literal one would answer differently for a reason that has nothing to do with
the caller.

A row in `EXPANSIONS` applies to **every** callable, which is only safe for a name that means one
thing throughout BOSL2 — `r` is a radius everywhere. `R` and `D` are not: they are `egg`'s
blending arc in `shapes2d.scad` and a matrix in `linalg.scad`'s `back_substitute`, which no
name-keyed table can tell apart, so they sit in `RECORDED` against the one callable instead. That
is the same limit `tests/signature_vocabulary.py` records for its own name-keyed rule, and the
same answer: read each use.

### The validation is the previous task

With `em` put back out of reach by hand -- `monkeypatch` on the port side rather than a checkout
of the old tree -- the scan reports `shapes3d.scad:text3d` missing it. Same for `path_text`'s
`language` and `script`, and for 2-D `text`'s `em`: four of the nine arguments T163 found by
reading, each now named by an instrument. The other half of the control asserts those rows are
absent **today** because the arguments are built, not because the scan stopped looking.

### What was fixed: one depth, two names (C-21)

T163's other recorded leftover. BOSL2 takes `h`, `height` **and** `thickness` on both `text3d`
and `path_text` and collapses them with `one_defined()`. This port took `height` on one and
`thickness` on the other and neither on both, so the name of the extrusion depth depended on
which constructor you were in.

Under C-21's own distinction this is D-5's case rather than a synonym pair -- two spellings of a
*dimension*, which the caller may choose between -- and the defect is that the choice was not the
caller's: it was made for them, differently, in two places. Both take both now, through one
resolver (`pybosl2._helpers.text_depth`), on all three spellings of each constructor (CSG, SDF,
façade). Giving two different depths raises naming the fix (E-4): unlike `size` and `em` these are
the same *number* as well as the same dimension, so a call giving both cannot mean anything. The
façade's `height` default moved from `1` to `None` for the reason T163's `size` did -- "left out"
has to be distinguishable from "asked for" -- and every call giving neither builds byte-identically
on both backends, which is asserted rather than assumed.

Both rows it occupied are gone from the scan: `shapes3d.scad:text3d` has no residue at all now,
and `shapes3d.scad:path_text` is down to the one argument T163 recorded as not a pass-through.

### The tests

| Test | What it pins |
|---|---|
| `test_a_module_and_a_function_of_one_name_are_read_as_one_callable` | the parser's union rule |
| `test_a_default_value_with_a_comma_in_it_is_not_read_as_two_arguments` | bracket- and string-aware splitting |
| `test_a_commented_out_argument_is_not_an_argument` | comments stripped before parsing |
| `test_the_parser_finds_what_the_fixture_was_built_from` | a floor on the corpus, and all 56 files |
| `test_the_fixture_is_pinned_to_the_tree_the_coverage_table_pins` | one pin for both pages |
| `test_the_committed_page_matches_the_generator` | the published table is not stale |
| `test_the_scan_actually_compares_something` | the vacuity control |
| `test_every_rename_names_a_parameter_this_port_really_has` | a rename cannot hide a gap |
| `test_every_rename_names_an_argument_upstream_really_has` | and cannot be dead weight |
| `test_no_triaged_callable_grows_its_gap` | the ratchet, failing in both directions |
| `test_no_triaged_callable_carries_a_gap_that_is_not_budgeted` | a new row arrives with its note |
| `test_an_unread_file_does_not_grow` | the per-file upper bounds |
| `test_every_triaged_gap_says_what_it_would_take` | "triaged" means read |
| `test_the_scan_reports_the_arguments_the_last_task_found_by_hand` | it would have caught T163 |
| `test_the_scan_is_quiet_about_those_arguments_now` | its negative control |
| `test_both_text_constructors_take_both_names_for_one_depth` | C-21, on both constructors |
| `test_the_two_spellings_build_the_same_text` | the identity, on all three spellings |
| `test_giving_both_depths_is_refused_naming_the_fix` | E-4 |
| `test_leaving_both_depths_out_is_still_one_deep` | the `1` → `None` move moves no geometry |
| `test_the_depth_resolver_handles_the_three_cases_it_has` | the shared helper directly |

The SDF sampling grid caught its own first version: sampled out in the corners of the box, the
field answers the glyph outline rather than the Z extent, so `height=3` and `height=5` read
identically and the negative control failed. The points sit inside the letters in X and Y now.

### Found and not fixed

* **The 886 arguments in the other 26 files.** Each file needs reading against its source before
  its figure means anything, and the big ones are concentrated: `threading.scad` 218,
  `rounding.scad` 176, `skin.scad` 96, `partitions.scad` 71, `masks.scad` 52, `drawing.scad` 41.
  A file at a time is the natural unit, and each one is a task-sized piece of reading.
* **`fillet` takes no `anchor`, `spin` or `orient` at all**, and none of the rounding/chamfer
  family upstream forwards to `rounding_edge_mask`. Nine arguments, and the attachment three are
  the part that matters. **Closed by [T165](#t165--the-masks-nothing-could-place-)**, which found
  the same three missing on all nine of the port's mask constructors; the rounding/chamfer family
  is still open. The requirement is S-26 rather than C-12, which is about attached *children*.
* **`trapezoid` has no `atype`.** It is the third of BOSL2's three shapes offering the
  box-or-perimeter anchor vocabulary; T160 found `squircle` had none and gave it one, and
  `norm_perim_atype` is already the shared validator, so this is the smallest of the open rows.
* **`regular_prism` is thirty arguments behind** -- the whole tapered prism: per-end inner and
  outer radii and diameters, per-end side lengths, a cone `ang`, the chamfer angles, teardrop and
  clip-angle shaping, the from-the-end chamfers, the texture family and the VNF `style`.
* **`tube` cannot treat its inner edges per end although `rect_tube` can.** A gap between two
  neighbours in this port rather than against upstream, which is the shape of defect PAR-4's
  reverse scan was built for and this scan found from the third direction.
* **`path_text(valign=)`**, still, and for T163's stated reason: upstream's is a number *or* a
  keyword with an optional numeric suffix, computed from the font's ascent and descent, and it
  asserts `valign=="baseline"` without `textmetrics`. A vocabulary with a host dependency.
* **The scan compares names, not meanings.** A pybosl2 parameter that happens to share an
  upstream argument's name but means something else reads as reachable. `tests/signature_vocabulary.py`
  records the same limit for its own name-keyed rule (`path_text(top=)` is a vector where
  `rounded_prism(top=)` is a profile), and the answer there was to read each use rather than to
  trust the name. That reading is what the per-file triage is.

## T163 — The argument that says what a size means ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2 — and a claim nothing measures is a
wish), B-9 (the façade exposes the union of what the backends build), D-5 (two conventional
spellings of one dimension, both accepted, neither required, both together an error), E-4 (bad
input raises, naming the fix).

**Why:** BOSL2's text modules take **two spellings of one dimension** and this port had one of
them. `size` is OpenSCAD's font size; `em` is the font's own declared size — the side of the
invisible square the glyphs are designed inside, which is what "10 point type" means. OpenSCAD
builds `text(size=s)` at an em of `s/0.72`, a bug upstream documents rather than fixes, so the two
differ by **1/0.72 = 1.389x** and `em` is the one a typographer would write.

### Before

| spelling | `em=10` | what a caller had to write |
|---|---|---|
| `flat.text` | `TypeError: unexpected keyword argument 'em'` | `size=7.2` |
| `shapes2d.ops.text` | same | `size=7.2` |
| `sdf.shapes2d.text2d` | same | `size=7.2` |
| `solid.text3d` | same | `size=7.2` |
| `shapes3d.extrusions.text3d` | same | `size=7.2` |
| `sdf.shapes3d.text3d` | same | `size=7.2` |

Measured on the host, `text("Ab")`:

| call | box |
|---|---|
| `size=10` (the default) | 19.0555 x 10.8472 |
| `em=10` ≡ `size=7.2` | 13.7200 x 7.8100 |

So a caller who meant a 10 mm em and wrote `size=10` got letters **5.34 mm wider and 3.04 mm
taller** than they asked for. In three dimensions it moves the anchor too: `text3d(anchor=RIGHT)`
reaches `min_x=-19.6666` at the default and `-14.1600` at `em=10`, because BOSL2 anchors `text3d`
to `attach_geom(size=[size, size, h])` — the resolved size *is* the anchor box.

### The finding: every instrument for B-9 compares the two backends to each other

B-9 has been driven from 146 unreachable options to zero across ten tasks, and it is measured four
ways plus the per-option parity table. Every one of them asks a question about **the two
backends**:

| instrument | the question it asks |
|---|---|
| `test_the_flat_facade_is_the_union.py` reach scan | does the façade expose the *union* of the two backends' options? |
| `test_option_parity.py` | which options does one backend have that the other lacks? |
| the AST scan over the façade's source | does the façade forward what the backends declare? |
| T158's behavioural scan | does each option the signatures declare change the shape it is given to? |

An argument **BOSL2 has that neither backend has** passes all four, and `em` had been passing them
since the text constructors were written. Nothing in this repository compares a signature against
*upstream's*: `docs/bosl2_coverage.rst` maps upstream `.scad` files to the modules that port them,
which is file granularity, and the only records of an argument-level gap are hand-written "found
and not fixed" notes. `em`'s was written in **T152** and sat for eleven tasks. `path_text`'s missing
`language=` and `script=` were never written down at all — they came out of reading
`module path_text` for this task.

That is the same shape as T162's finding one task earlier, from the other direction: there, a
default written as an *expression* of the other arguments was invisible to every signature-reading
instrument; here, an argument missing from *both* sides is invisible to every
backend-against-backend one. In both cases the port's own source is internally consistent and
upstream's is the only place the answer lives.

### What was built

* **`pybosl2._helpers.text_size(size, em)`** — one resolver, BOSL2's own
  `first_defined([size, u_mul(em, 0.72), 10])`, shared by all six spellings rather than copied into
  each. `EM_TO_SIZE = 0.72` and `DEFAULT_TEXT_SIZE = 10.0` are named beside it.
* **`em=` on all six text spellings**, 2-D and 3-D, façade and both backends. In three dimensions
  it feeds the anchor box as well as the glyphs, since the resolved size is what BOSL2 anchors to.
* **`language=` and `script=` on `path_text`**, all three spellings. Plain pass-throughs: both
  backends build each glyph with the same `text2d`, and the CSG dump shows them arriving —
  `language = "fr", script = "Hebr"`, the engine normalising `"hebrew"` to its ISO 15924 tag.

### The signature change, which is the breaking part

`size` went from `10` to `None` in all six, because "both given" cannot be told from "size left
out" while the default is a number — the same move `radius`/`diameter` made under D-5. **No
geometry moves**: a call that gives neither still resolves to 10 and builds byte-identically,
which `test_giving_neither_is_still_the_documented_ten` asserts for all six against the CSG dump
and the sampled field. What changes is `inspect.signature(text).parameters["size"].default`, and
the docstrings now state the default the P-3 way the repo already uses — a `None` signature
default with the resolved value named in the prose, which
`test_documented_defaults_are_real.py` explicitly treats as the correct pattern rather than a
disagreement.

### The constant was checked, not copied

0.72 is upstream's correction for a host bug, so it is a claim about the *host* and worth a
measurement. The one host metric that is an exact fraction of the em is a monospaced font's
advance: at `size = 10 * 0.72`, `font="Liberation Mono"` advances **0.600098** per unit of em for
every glyph tried, which is the 1229/2048 the shipped font file itself declares. So the constant is
exact here rather than a rule of thumb.

**No test asserts a glyph extent**, for the reason T146 recorded and
`test_the_text_centres_where_it_says.py` repeats: a font *name* does not pin a font. The tests
assert that `em=E` builds **exactly** what `size=0.72*E` builds — identity, not a tolerance, since
one resolves to the other before anything is built — and that the two boxes stand in the ratio
0.72 to `size=E`, measured at 0.72 ± 2e-9 relative. Both hold whatever font the host resolved.

Following that through produced a sharper form of T146's note, measured on this machine. Comparing
the host's own advance widths against the shipped `LiberationSans-Regular.ttf`, glyph by glyph:

| `font=` | A | i | W | m | 1 |
|---|---|---|---|---|---|
| `"Arial"` | 1.00000 | 1.00001 | 1.00000 | 1.00000 | 1.00000 |
| `"Helvetica"` | 1.00000 | 1.00001 | 1.00000 | 1.00000 | 1.00000 |
| `"Liberation Sans"` | 1.14844 | 1.11626 | 1.08175 | 1.14525 | 1.21010 |

(each cell the host's advance over the font file's, in em.) `"Arial"` and `"Helvetica"` reach the
shipped Liberation Sans **exactly** — the metric aliases in the app's own `10-liberation.conf` —
while `"Liberation Sans"` reaches something else entirely, and reaches whatever `font=""` reaches.
**The one name that does not get the shipped font is the one this library defaults to.** That is a
host configuration rather than a defect here, and it is the mechanism behind T146's observation:
it is why "Ab" inks a different box on this machine than on CI under the same `font=`.

### Tests

`tests/test_the_em_square.py`, 137 cases:

| test | what it holds |
|---|---|
| `test_an_em_builds_exactly_what_the_size_it_resolves_to_builds` | identity, 6 spellings x 6 ems |
| `test_an_em_is_not_the_size_of_the_same_number` | the control: `em=10` is not silently `size=10` |
| `test_an_em_shrinks_the_letters_by_exactly_the_072_openscad_loses` | the ratio, machine-independent |
| `test_giving_neither_is_still_the_documented_ten` | the `size=None` move moves no geometry |
| `test_giving_both_a_size_and_an_em_is_refused_naming_the_conversion` | D-5/E-4, all six |
| `test_the_em_sets_the_three_dimensional_anchor_box_too` | BOSL2's `size x size x h` |
| `test_the_two_backends_agree_on_an_em_to_the_last_digit` | B-10 |
| `test_the_resolver_handles_the_three_cases_it_has` | the shared helper directly |
| `test_every_spelling_of_text_takes_an_em` | the reach claim, off the signatures |
| `test_path_text_is_the_spelling_that_has_no_em` | its control — the scan is not vacuous |
| `test_path_text_hands_the_language_and_the_script_to_the_font_engine` | the two new pass-throughs |

The negative control matters here more than usual: `em=E` and `size=0.72*E` are *required* to be
identical, so an `em` that was accepted and dropped would pass that test for five of the six values
in the sweep. `test_an_em_is_not_the_size_of_the_same_number` is what makes it evidence, and it is
the instrument T158 built after six declared options turned out to be doing exactly that.

### Found and not fixed

* **`path_text(valign=)`** — the fourth upstream argument in this family, and the only one that is
  not a pass-through. Upstream's is a number **or** a keyword with an optional numeric suffix
  (`"baseline"`, `"ycenter"`, `"top"`, `"ycenter-2"`); it computes a `vadjustment` from the font's
  ascent and descent, and it asserts `valign=="baseline"` unless `textmetrics` is available. A
  vocabulary with a host dependency, not a forwarded argument, and it needs its own measurement of
  what the host reports.
* **One quantity, two names, inside this port.** `text3d` calls the extrusion depth `height` and
  `path_text` calls it `thickness`; BOSL2 accepts `h`, `height` and `thickness` on both and
  collapses them with `one_defined()`. C-21 is about one name for one thing, so this is a real
  inconsistency, and it is a rename rather than a parity gap.
* **The instrument this task calls for does not exist: an argument-level scan of the port against
  the BOSL2 sources.** Nine arguments were found by *reading* `shapes2d.scad` and `shapes3d.scad`,
  which is not a method that scales to the catalogue. It needs the upstream `.scad` files as a test
  fixture and a parser for their `module`/`function` headers, which is why it is its own task
  rather than a part of this one. It is the generalisation of both T162's and T163's findings:
  upstream's source is the only place these answers live.

## T162 — The refusal that fired on the wrong calls ✅

**Requirement:** SPEC B-9 (the façade exposes the union of what the backends build; nothing
declared is quietly dropped), B2-1 (feature compatible with BOSL2), E-4 (bad input raises, naming
the fix).

**Why:** T158 built BOSL2's *inscribed* equal-sided polygon and refused the circumscribed one by
name, on the stated grounds that BOSL2 "reaches that one with a root-find" whose "solution does
not always exist". Both halves of that are true of the **construction**. Neither is true of the
**calls**.

### BOSL2 picks the side count so that the solution exists

`_ellipse_circum_uniform`'s first `let` is the whole point: where no `$fn` names a count, the
resolution-derived one is rounded **up** to a multiple of four, or to 4k+2 where a realigned
non-circular ellipse needs its vertex off the axis. Measured over twelve (radius, realign) pairs
at the default resolution:

| `radius` | `realign=False` | `realign=True` |
|---|---|---|
| `[10, 10]` | 32 sides | 32 sides |
| `[20, 8]` | 32 sides | 30 sides |
| `[20, 10]` | 32 sides | 30 sides |
| `[15, 10]` | 32 sides | 30 sides |
| `[30, 5]` | 32 sides | **no solution** |
| `[8, 20]` | 32 sides | 30 sides |

**Eleven of the twelve have an answer**, and the twelfth is the case upstream documents as
failing — "the sides are nearly coplanar, which is why the solution fails for skinnier
ellipses". So the refusal fired on nearly every call rather than on the ones with no answer.

### What was ported, and what is left over as bad input

Three constructions, as upstream: a circle is closed form; a count that is a multiple of four has
vertices on all four axes and is marched from the minor-axis half-gap; anything else has a vertex
on X+ and is marched from the axis-centred side's length. Both marches are closed by a root-find —
bisection here rather than Brent, because what the polygon is made of is the root and not the path
to it, and over every case measured BOSL2's own bracket already contains the sign change.

The counts that genuinely have no solution are a `Bosl2ValueError` naming **both** ways out, since
the side count and the alignment each decide it. That is bad input under E-4 rather than an unbuilt
feature, so `shapes2d/circle.py::ellipse` leaves `tests/test_unimplemented.py`'s gap list — and
that file's own ratchet, `test_the_gap_list_is_not_stale`, is what caught the row going stale.

### The evidence is four properties, because there is no second implementation

Nothing here can be compared against another backend: `ellipse` is CSG-only and a field has no
facets to place. So the polygon is checked on what the construction cannot fake — **one edge
length**, **every edge tangent** to the ellipse (checked in the frame where the ellipse is the
unit circle, so tangency is the distance from the origin to each edge's line being 1), **every
vertex outside**, **one winding** — over a 156-case sweep whose **103 built and 53 refused are
both asserted as numbers**, because a port that quietly stopped finding roots would pass every
per-case check by refusing. The three worked examples in upstream's own docstring are reproduced,
including the one it documents as having no solution.

**One of the two negative controls corrected a guess of mine.** I expected the equal-*angle*
circumscribed polygon to fail the tangency check as well as the edge-length one. It is tangent to
**1e-16**: an affine map carries tangents to tangents, and that polygon is the affine image of a
circle's regular one. So tangency says nothing at all about uniformity, and the edge-length spread
is the property that separates them — 5.43 mm against under 1e-9 for `r=[20, 8]` at 12 sides. The
tangency check keeps its place in the sweep because it is what would catch a march that drifted
off the ellipse while keeping its edges equal.

### Found by reading the source for the port: a default written as an expression

BOSL2's `realign` is not `realign=false`. It is `default(realign, circum && !uniform)`, so a
circumscribed polygon is realigned unless it is uniform — and the reason is geometric. That
half-step turn puts the polygon's **edge midpoints** on the axes rather than its vertices, so the
polygon touches the ideal ellipse exactly where the radius was asked for.

| `ellipse(radius=10, circumscribe=True)` | reach along +X |
|---|---|
| `realign=False` (what it did) | **10.0551 mm** |
| BOSL2's default, `realign=True` | **10.0** |

Because the difference is a turn of the whole outline and not a change of extent, every vertex was
off, up to **2.0832 mm** for `radius=[20, 8]`. **A default that is an expression of the other
arguments is invisible to every signature scan this port has**, because the signature records the
parameter and not what it resolves to — which is why four B-9 instruments and T158's own
build-and-probe scan all passed over it. It is a tri-state default now (`None` means "BOSL2's
rule"), with both values still reachable in both directions, which is what the test asserts.

**Tests:** `tests/test_an_equal_sided_polygon_outside_the_ellipse.py` — the 156-case property
sweep and its asserted totals, upstream's three documented examples, the side-count choice, the
eleven-of-twelve measurement, the realign default and its two overrides, the anchor radius being
read off the polygon actually built, the two negative controls, and the three refusals.
`tests/test_a_declared_option_does_something.py` keeps the façade-level claim, now that the pair
builds.


## T161 — A cross anchored in its own notch ✅

**Requirement:** SPEC C-10 (one anchor vocabulary, accepted *and answered* everywhere), E-4 (bad
input raises, naming the fix).

**Why:** T160 closed every 2-D anchor against the geometry BOSL2's own source names and left one
behind that BOSL2 has no opinion about. `cross` anchored to its bounding box, and a cross is
concave, so that corner is out in a notch — **10 mm** from the outline for
`cross(size=30, anchor=BACK_RIGHT)`.

### BOSL2 has no `cross` to follow

And not in the sense of "not ported". Its only `cross` is an
**example in `WRITING_DOCS.md`** — `square([size, size/3], center=true)` unioned with
`square([size/3, size], center=true)` — a bare pair of squares with no `attachable()` at all,
which is where this constructor's arms-at-a-third default comes from. So the rule was ours to
pick, and all three were measured before picking one:

| `cross(size=30)` at `BACK_RIGHT` | anchor point | distance from the outline |
|---|---|---|
| `atype=BOX` (what it did) | (15, 15) | **10.0 mm** |
| `atype=HULL` | (10, 10) | 5.0 mm |
| `atype=INTERSECT` (the default now) | (5, 5) | **0.0** |

The ray is the only one of the three that lands on the shape at every anchor and every arm width,
and it degenerates to the box exactly when the arms fill the size, which is the other end of the
range a rule has to be right at. The box is still reachable as `atype=BOX`, so this is a change of
default rather than a loss of behaviour.

**The hull was rejected for a reason worth recording:** its answer changes *kind* with the arm
width. On an equal-armed cross the two extremes tie across the notch and the midpoint of them is
5 mm clear of the shape; with unequal arms there is no tie and the answer is a vertex, on the
shape. A rule that is sometimes on the outline and sometimes not, depending on an argument, is a
poor default even where each individual answer is defensible.

Two things fell out of making the change:

* **`center=` is a bounding-box alignment, not an anchor.** It was spelled as
  `anchor=LEFT+FRONT`, which was harmless only while the anchor rule *was* the box — under the ray
  it would have put `center=False`'s corner 10 mm inside, at (−10, −10) instead of (0, 0). It is
  computed as a box offset directly now, independent of `atype`, which is what it always meant.
* **An arm wider than the overall size on its own axis is refused.** It is a plus with overhanging
  arms rather than a cross, the twelve-point outline is self-crossing for it, and it used to build
  in silence (E-4). The boundary case, an arm exactly as wide as the size, is legal: that is a
  rectangle, and all three rules agree on it.

### One note on the instrument

`cross` is built as a **union** of two overlapping rectangles, so its dump holds two polygons and
neither is the shape. The ray and hull rules survive reading the components back — the farthest
crossing over them is the union's crossing, and the extreme over all their points is the union's
extreme — but *"it landed on the outline"* does not: a point on one rectangle's boundary can be
well inside the union, so the distance to the nearer component boundary is not the distance to the
outline. That one claim is made against a transcription of the twelve-point cross outline instead,
which is also the independent second implementation the rest of the module uses. The previous
test, written in T160, read component zero and got 10.0 — the right number, by the symmetry of an
equal-armed cross at a corner anchor, for the wrong reason.

**Tests:** `tests/test_every_flat_shape_anchors_as_bosl2_does.py` — `cross` joins the main sweep
under the ray rule, with four tests of its own for the rule choice, the hull's change of
character, the arms-fill-the-size degenerate end, and `center=`'s independence from `atype`, plus
one for the refusal.


## T160 — The four shapes the last task wrote down ✅

**Requirement:** SPEC B2-1 (feature compatible with BOSL2), C-10 (one anchor vocabulary, accepted
*and answered* everywhere).

**Why:** T159 closed 2-D anchoring for the nine shapes on `pybosl2.flat` and recorded four
CSG-only constructors it had measured and not fixed. They were invisible to both of its
instruments at once — the cross-backend comparison needs two backends and these have one, and
"the anchor lands on the shape" is already true of a hull anchor on a convex shape, because it is
a vertex of it.

### Re-measured before acting on it, and two of the four numbers were wrong

| shape | T159 recorded | actually | why the difference |
|---|---|---|---|
| `teardrop2d(radius=10)` | 0.5241 mm at `FRONT_LEFT` | **5.0000 mm** at `BACK_LEFT` | 0.52 was its *best* diagonal. At `BACK_LEFT` the tip and a tangent point tie exactly, so the hull answered the middle of them — 5.0 mm from where the ray crosses. |
| `ring(radius1=10, radius2=6)` | "not measured: `ring` composes two circles and keeps no outline to cast a ray against" | **4.1421 mm** at each corner | No outline is needed: the ray against a circle *is* the circle. |
| `reuleaux_polygon(sides=3, radius=10)` | 5.0586 mm at `FRONT` | 5.0586 mm at `FRONT` | — |
| `squircle(size=20)` | 1.6441 mm at `FRONT_LEFT` | 2.0711 mm at each corner | A different call; the rule is the same. |

A recorded finding is a measurement with a shelf life. Re-measuring cost less than any one of the
three would have cost to get wrong — `ring`'s note would have sent the work at a region class it
does not need.

### What BOSL2 does, read off `shapes2d.scad` rather than reconstructed

| shape | BOSL2's `attachable`/`reorient` | ours, before | ours, now |
|---|---|---|---|
| `reuleaux_polygon` | `path=path, extent=false` | hull | `PathAnchor2D(extent=False)` |
| `teardrop2d` | `path=path, extent=false` | hull | `PathAnchor2D(extent=False)` |
| `ring` | `region=[outer, inner], extent=false` | a box of ±outer radius | `EllipseAnchor2D(outer, outer)` |
| `squircle` | `size=size` for `atype="box"` (the default), `path=path, extent=true` for `"perim"` | hull, and no `atype` at all | `TrapezoidAnchor2D` / `PathAnchor2D`, by `atype` |

`ring`'s `rgn_isect` scans both paths of the region and keeps the **farthest** crossing. Both
circles are centred and the inner is the smaller, so the farthest is always the outer one, and the
ray against a circle is the circle: closed form, no region class, and — like `circle` and `ellipse`
since T159 — an anchor that does not move when the facet count does.

### The invariant that tells the rules apart

Not "the anchor lands on the shape", which all four already satisfied: these shapes are convex, so
a hull extreme is a vertex of the outline. The sharper half of the same statement — **a 2-D anchor
is a direction** — is what separates them: for the `size=` and `extent=false` geometries BOSL2's
point lies on the anchor's own line through the centre, and a hull point need not. When it does
not, asking for `FRONT` moves the shape **sideways**: 5.0 mm for a Reuleaux triangle of radius 10,
and the drift moved with the facet count, exactly as the CSG circle's did before T159.

### The instrument, and the one thing it cannot do

The measurement is the **realized translation**, read out of the OpenSCAD dump: a constructor's
whole anchoring contribution is that translation, so comparing it against the point BOSL2's rule
names tests the thing itself rather than a consequence of it. The rule is transcribed from
`attachments.scad::_find_anchor` a second time inside the test, because a test that called
`pybosl2._anchoring` would agree with any defect in it.

The dump prints 6 significant digits, which is enough to **break an exact tie**: a radius-10
teardrop's tip and its two tangent points all reach exactly 10.0 along `BACK_LEFT`, and
10.000000 against 10.000028 once printed. So a hull point recomputed from a dump answers one of
the tied points where the library correctly answers the middle. Rather than loosen the tolerance
until it merged them — which would have shifted a smooth curve's apex by ~0.012 mm, twelve times
the tolerance — the `extent=true` rows are checked on the two properties that survive rounding:
as far along the direction as the outline reaches, and no further sideways than the points that
get there. The midpoint rule stays with T159's
`test_a_tie_for_the_extreme_anchors_at_the_middle_of_it`, on a hexagon whose tie is exact in six
digits, and the hull-versus-ray control writes the teardrop's tied points out as arithmetic.

### What it closed

* All four shapes, at every anchor, to 0.0. And the sweep is now **every** 2-D constructor against
  the geometry its own `attachable()` call names — 22 cases over four rules (`r=`, `size=`,
  `extent=false`, `extent=true`), with `test_the_two_tables_cover_what_shapes2d_exposes` failing if
  a new 2-D name appears in neither the table nor the by-name exclusion list. Nine were already
  right: `circle`, `ellipse`, `rect`, `square`, `right_triangle`, `trapezoid`, `regular_ngon`,
  `polygon`, `star`, plus `egg`, `glued_circles`, `keyhole` and `supershape`.
* **`squircle(atype=)` exists**, in both spellings, with BOSL2's own `"box"` default — it was not a
  wrong default but an unreachable one. The two values coincide at the four edge anchors, where a
  squircle meets its box, and differ by 2.0711 mm at the corners.
* One validator for the `"box"`/`"perim"` vocabulary, `pybosl2._helpers.norm_perim_atype`. Two of
  the three callers had grown a private copy with `rect():` hardcoded in the message, so `squircle`
  would have been a third. `rect`'s copy also only ran on the treated branch after the dedup until
  the test for it was written: a plain rectangle anchors to its box under either value, so the
  branch is never taken and the validation has nothing it is needed for — which is exactly when an
  unknown value slips through (B-9).
* **A latent wrong bounding box, found by changing `ring`.** `_finish` derives the wrapper's
  fallback box by applying the *box* anchor offset to the nominal size. That was right for `ring`
  while `ring` anchored to its box and wrong the moment it anchored to its circle — 2.9289 mm per
  axis at a corner anchor — and it had been wrong for `rect(atype=PERIM)` all along, by 0.5858 mm.
  The fallback is only consulted when the native layer cannot report its own bounds, which is why
  neither was visible. `_finish` takes the realized box now, and both pass it.

### Found and not fixed, and closed by T161

`cross` is ours — and more so than it looked: BOSL2's only `cross` is an *example* in
`WRITING_DOCS.md`, two squares unioned with no `attachable()` at all. It anchored to its bounding
box, which on a concave shape is nowhere near the outline: `cross(size=30, anchor=BACK_RIGHT)` put
the origin **10 mm** out in a notch, the largest remaining 2-D anchor-off-the-shape in the library.
With no upstream rule to follow, T160 asserted the number where it stood rather than moving it.
T161 measured all three rules and moved it.

## T159 — An anchor that lands in thin air ✅

**Requirement:** SPEC PAR-5 (the two backends agree on placement, orientation, **anchoring**,
bounds and units, differing only in tessellation detail), C-10 (one anchor vocabulary, accepted
everywhere), B2-1 (feature compatible with BOSL2).

**Why:** T157 left `star(atype=)` open and T158 left `rect(atype=)` with it, both for the same
stated reason — "not a missing option but a missing agreement" about what a 2-D anchor measures.
Measuring that agreement properly is what this task was for. PAR-5 has twenty-seven tests behind
it and **none of them asked where a flat anchor lands.**

### What the two backends did, before

Agreement is the largest `|field|` over the vertices of the outline the *other* backend built
(T47's instrument, in the plane). Zero means the two put the shape in the same place.

| `pybosl2.flat` call, one anchor at a time | worst disagreement | at |
|---|---|---|
| `polygon(Path2D([[0,0],[20,0],[20,10],[0,14]]))` | **21.00 mm** | `RIGHT` |
| `star(tips=5, radius=20, inner_radius=8)` | **11.18 mm** | `LEFT`, `BACK_RIGHT` |
| `trapezoid(height=12, width1=20, width2=10)` | 9.23 mm | `FRONT` |
| `regular_ngon(sides=5, radius=10)` | 5.59 mm | `LEFT`, `BACK_RIGHT` |
| `circle(radius=10)` | 4.19 mm | the four corners |
| `ellipse(radius=[10, 6])` | 1.41 mm | the four corners |
| `rect(size=[20, 12])`, `square(size=20)` | 0.00 | — |

And the invariant that explains all of it: **an anchor names a point on the shape.** Distance from
the origin to the realized outline, which should be 0 for every anchor but `CENTER`:

| | CSG, before | field, before | both, after |
|---|---|---|---|
| `circle` | 0.0030 face / 0.0120 corner | 0.0 face / **4.1421** corner | 0.0 |
| `ellipse` | 0.0 | 0.0 face / 0.4142 corner | 0.0 (0.033 to the drawn polygon; see below) |
| `polygon` | up to **1.4142** | up to 3.9223 | 0.0 |
| `regular_ngon` | 0.0 | 0.6598 face / **5.5902** corner | 0.0 |
| `star` | 0.0 | 1.3197 face / **11.1803** corner | 0.0 (`atype=HULL` is 6.71 by design) |
| `trapezoid` | 0.0 | 2.3077 side / 4.6154 corner | 0.0 |
| `rect`, `square` | 0.0 | 0.0 | 0.0 |

### The cause, in one sentence of BOSL2's

BOSL2 does not anchor a 2-D shape to its bounding box. `attachable()` is given a *geometry* and
`attachments.scad::_find_anchor` reads the anchor off it. Fetched and read rather than guessed:

| shape | BOSL2's `attachable`/`reorient` | ours, before | ours, now |
|---|---|---|---|
| `circle` | `r=r` | hull of the **tessellation** | `EllipseAnchor2D` |
| `ellipse` | `r=[rx, ry]`, even for the faceted forms | hull of the tessellation | `EllipseAnchor2D` |
| `rect` | `size=size` + a corner override for `atype="perim"` | box; hull with no tie for PERIM | `TrapezoidAnchor2D`; the treated outline for PERIM |
| `square` | `size=size` | box; hull with no tie when treated | `TrapezoidAnchor2D` |
| `trapezoid` | `size=[w1,h], size2=w2, shift=shift` | hull | `TrapezoidAnchor2D` |
| `regular_ngon` | `path=path, extent=false` | hull, and an `atype` BOSL2 does not have | `PathAnchor2D(extent=False)` |
| `star` | `path=path, extent=atype=="hull"` | hull/box/intersect, no tie-breaking | `PathAnchor2D`, by `atype` |
| `polygon` | BOSL2's `polygon()` is the OpenSCAD builtin and has no anchor | **the anchor vector, as millimetres** | `PathAnchor2D` (hull) |
| `text` | n/a — `halign`/`valign` | unchanged | unchanged |

The three geometries live in `pybosl2._anchoring`, whose own docstring already said why: anchoring
is "one implementation rather than two on purpose", after `partitions.py` spent a release as a
drifted duplicate with a passing test suite over code that never ran. The 2-D anchor was the one
that *was* two implementations.

### Four defects the measurement found, and only one on the field side

| defect | measured |
|---|---|
| **`flat.polygon` spent the anchor vector as millimetres.** `_finish`'s second argument is an offset and every other 2-D constructor computes one; this one passed the `Anchor`'s direction vector. | `anchor=RIGHT` moved a 20x14 outline **+1 mm** instead of −20 mm. Box `[1, 21]` where it should be `[-20, 0]`. |
| **The 2-D hull anchor had no tie-breaking.** The 3-D twin has had it since it was written and its tests name the rule — "face is face centre", "edge is edge midpoint". BOSL2 takes the midpoint of the tied extremes. | A hexagon of radius 10 at `anchor=BACK` slid **5 mm sideways**: box x `[-5, 15]`. `rect(rounding=2, atype=PERIM, anchor=LEFT)` answered a tangent point, y=2 — **recorded in the `RectAnchorType` docstring as what PERIM means** (T116), and corrected there now. |
| **The CSG circle anchored to its tessellation.** The anchor went to whichever vertex of the `$fa=12` polygon lay nearest the direction asked for. | `anchor=FRONT` moved a radius-10 circle **1.045 mm sideways** (offset `(1.0453, 9.9452)` for a requested `(0, 10)`), and the error moved with the facet count. |
| **`regular_ngon(chamfer=)` built a self-crossing outline.** Each corner's two points came out in the opposite order to the traversal, so every corner was a bowtie. | Hexagon radius 10, chamfer 1: **149.52 mm² enclosed, where the shape is 241.51** — 38% missing. 6 self-crossings. Triangle chamfer 0.5: 93.42 vs 116.81, 3 crossings. Octagon chamfer 1: 158.00 vs 258.89, 8 crossings. |

The bowtie is the one worth dwelling on: the point *set* was right, so the bounding box was right,
the convex hull was right, and a field sampled on those points agreed to 1.3e-06. Three checks
pass on a shape with more than a third of it missing. Only the traversal order was wrong, and
nothing read the order.

### Two instruments, each refused where it would lie

* **Agreement** — the largest `|field|` over the other backend's outline vertices. Exact: a field
  is a true distance on its own zero set whatever it does elsewhere. The CSG outline is read back
  out of the OpenSCAD dump, which prints 6 significant digits, so a perfect match measures as a
  few times 1e-5 rather than 0.
* **"it landed on the shape"** — the distance from the origin to the **CSG** outline, an exact
  polygon. Deliberately *not* a field sample: `polygon2d`'s convex-deficiency decomposition is a
  true distance only on the boundary, and sampled in the notch of a star it reads **0.0** where the
  real distance is 6.71. Used together with agreement, the CSG number carries the claim for both.

The one shape that does not land on its outline is the one BOSL2 says should not: a `hull` anchor
is on the convex **hull**, so a five-point star's `LEFT` is the midpoint of its two tied leftmost
tips — 6.7146 mm clear of the outline, out in the notch between them. That is what
`atype=INTERSECT` is for, and `atype=INTERSECT` brings the pit itself to the origin (box x
`[-8.18, 28.0]` against the hull's `[0.0, 36.18]`). `ellipse` keeps a 0.033 mm gap to its *drawn*
polygon, which is BOSL2's behaviour too — `reorient(r=[rx, ry], p=path)` anchors to the ideal
curve — and is bounded by the facet's own sagitta, `r·(1 − cos(180/n))`.

### What it closed

* `rect(atype=PERIM)` on the field backend, which T158 refused by name for want of an outline. It
  now differs from `BOX` **only at the four corner anchors**, by `r − r/√2` on each axis, which is
  BOSL2's override rule exactly; an edge anchor is the box face under either. Agreement 1e-05.
* `star(atype=)` on both backends, all three values, agreement 4e-05.
* **The 2-D per-option parity measure is zero** — `OPTION_GAPS_2D` and
  `test_the_flat_facade_is_the_union.py`'s `RECORDED` are both empty tables now, and both are
  ratchets that fail if a gap comes back.
* A 0.309 mm residue on a *rounded* n-gon's vertex-facing anchors, found while fixing the rest:
  the CSG side anchors to the treated path and the field side had only its vertex ring.
  `regular_ngon_path` and `ngon_treatment_inset` moved down to `pybosl2._helpers`, beside
  `rect_path`, so both backends draw the anchor off one function.

### Found and not fixed

Four CSG-only 2-D shapes still anchor by hull where BOSL2 uses something else. None is on the
façade, so none is a PAR-5 or B-9 matter; all four are measured rather than asserted:

| shape | BOSL2 | ours | worst difference |
|---|---|---|---|
| `reuleaux_polygon` | `path=path, extent=false` | hull | **5.0586 mm** at `FRONT` |
| `squircle` | `size=size` (its `atype` defaults to `"box"`) | hull, and no `atype` at all | 1.6441 mm at `FRONT_LEFT` |
| `teardrop2d` | `path=path, extent=false` | hull | 0.5241 mm at `FRONT_LEFT` |
| `ring` | `region=..., extent=false` | a box of ±outer radius | not measured: `ring` composes two circles and keeps no outline to cast a ray against |

`keyhole`, `egg`, `glued_circles`, `supershape` and `right_triangle` were checked against the same
table and already match (`extent=true`, `extent=true`, `extent=true`, `extent=atype=="hull"`,
`size=`). `squircle`'s missing `atype` is a BOSL2 option gap, not a reach gap.

**Also changed, deliberately:** the intersect anchor used to fall back to the hull answer when the
ray missed the outline, silently. It raises now, naming the hull as the alternative, which is
B-9's rule applied to an answer rather than an argument.

## T158 — A declared option that quietly does nothing ✅

**Requirement:** SPEC B-9 (a caller-supplied argument the backend cannot honour is refused by
name, **not dropped**), PAR-4 (parity is measured per option, in both dimensions), B-3
(`effective_defaults()` reports what an omitted argument resolves to).

T157 widened the first of B-9's three instruments to the plane and left the other two open,
needing "a model of the façade's routing". The model turned out to be one line — the 2-D field
constructors carry a `2d` suffix — and widening the other two was the small half of this task.
The large half is what the widening exposed: **every instrument for B-9 reads a signature, and
the one defect B-9 names outright is invisible to a signature.**

| instrument | what it reads | builds the shape? |
|---|---|---|
| `test_backend_matrix.py::test_the_facade_exposes_every_shared_constructors_full_surface` | `solid._SHARED_3D` signatures | no |
| `test_option_parity.py`'s `GAPS` | both backends' signatures | no |
| `test_the_flat_facade_is_the_union.py` (T157) | the 2-D signatures | no |
| `test_backend_matrix.py::test_the_facade_forwards_what_it_declares` | the façade's **source**, by AST | no |

So an option the façade declares, documents, accepts and then drops passes all four.

### Six of them were doing exactly that

| call | CSG backend | SDF backend, before T158 |
|---|---|---|
| `square(size=20, rounding=4)` | corner cut back to (10, −6) | **field identical to the untreated square at every sampled point** |
| `square(size=20, chamfer=4)` | corner cut back to (10, −6) | **field identical to the untreated square** |
| `square(size=20, center=False)` | translated to span 0..20 | **still centred on the origin** |
| `circle(points=Path2D(3 pts))` | circumcircle, centre (10, 3.4286) | **unit circle at the origin** |
| `circle(corner=..., radius=6)` | tangent circle, centre (6, 6) | **unit circle at the origin** |
| `rect(atype="nonsense")` | `atype must be one of 'box', 'perim'` | **accepted, anchored to the box** |

`square(size=20, rounding=2)` is the façade's own rendered docstring example.

**Not one of the six needed a field invented.** `circle(points=)` and `circle(corner=)` are
closed-form arithmetic that was already written and called only by the CSG constructor
(`circle_from_3pts`, `circle_from_corner`, now behind one shared decision, `circle_fit_2d`);
`square2d` already delegated to `rect2d` and merely declined to pass `rounding` and `chamfer` on;
`center` is an anchor spelled as a boolean, which is what T40 found it to be in three dimensions.
This is T40's shape exactly — not hard geometry, unexamined plumbing.

### The instrument: build it, with a *list* of probe values

For every option of every `pybosl2.flat` constructor, on both backends: build with the option left
out, build again with each of a list of values, and classify as **honoured**, **refused** or
**dropped**. Only the third is a defect. 150 tests.

The list is the part that makes it work. One value per option is a coin toss, and these four read
as drops on the first pass and are not:

| probe | why it looked like a drop |
|---|---|
| `square(center=True)` | already the default |
| `rect(atype=PERIM)` | the two coincide at a centre anchor and on an untreated rectangle |
| `regular_ngon(align_side=[0,1])` | one step is a symmetry of a hexagon |
| `trapezoid(flip=True)` | only decides which way a **negative** treatment points |

Four more needed a different base, not a different value — `ellipse(diameter=)` cannot show
against a base that gives `radius`, nor `regular_ngon(side=)`, nor `star(step=)` against one that
gives `inner_radius` — so the scan carries per-option base overrides, and a base one backend
refuses (a negative trapezoid rounding, on the field) reports "refused" rather than "dropped".

**The evidence is not the same strength on the two backends, and the file says so.** On the field
backend the fingerprint is the field sampled on a grid: realized geometry. On the CSG backend it
is the OpenSCAD source, and for the three constructors that emit a native primitive call —
`square`, `circle`, `text` — that source *records the argument* whether or not the engine acts on
it. Measured: `text(language="fr")` changes the dump and leaves the glyphs alone. A CSG verdict of
"honoured" here therefore means "reached the backend call", which is the claim the AST scan
already makes; the geometric claim is the field one. Both are asserted, because a drop before the
backend call is still a drop.

### What the fixes agree with

T47's instrument, in the plane: is the field zero at every vertex of the outline the *other*
backend builds. A bounding box cannot tell a rounded corner from a chamfered one of the same
depth.

| fix | agreement | negative control |
|---|---|---|
| `square(rounding=4)` | **< 1e-12** against `_rect_path`'s 64-segment outline | the untreated square is **> 1mm** from it |
| `square(chamfer=4)` | **< 1e-12** against the chamfered outline | — |
| `circle(points=)` | **0.0** at all three given points | — |
| `circle(corner=)` | **8.9e-16** at both tangent points, −6 at the centre | — |
| `ellipse(uniform=True)` | edge lengths equal to **< 1e-9**, n = 5, 6, 8, 12, both alignments | the equal-angle polygon's differ by **> 1mm** |

### The seventh: a 2-D corner anchor that three of nine constructors refused

`anchor=[-1, -1]` is the obvious way to write the front-left corner of a 2-D shape.

| | `[-1, -1]` | `[-1, -1, 0]` |
|---|---|---|
| CSG `circle`, `rect`, `square` | **`No Anchor member matches vector [-1, -1]`** | ok |
| CSG `ellipse`, `polygon`, `regular_ngon`, `star`, `text`, `trapezoid` | ok | ok |
| SDF, all nine | ok | ok |

`resolve_anchor` searched the `Anchor` members for an exact match and every member's value is a
triple, so the two-component form matched nothing. The fix is padding, and the test is that the
two spellings build the same shape for all nine constructors on both backends.

### `ellipse(uniform=)` was ignored on the backend that has facets too

The CSG constructor's own docstring said *"`uniform` (equal-length approximating segments) is not
implemented"*. B-9's carve-out excuses a backend with no facets for ignoring where a polygon's
vertices go; it does not excuse the polygon. BOSL2's `_ellipse_refine` is an iterative refinement
— take the equal-angle points, divide each angular step by its edge's share of the mean,
renormalise to a full turn, repeat — and it is ported as such, with `_ellipse_refine_realign` for
the other alignment, because there is no closed form. Converges to 1e-12 in both families.

`uniform=True, circumscribe=True` is **refused by name**: BOSL2 reaches that one with a root-find
over a marching construction, and asserts itself for a non-circular ellipse with `realign=true`
and a multiple of four sides, so the solution does not always exist. Handing back the inscribed
polygon instead would be inside the ellipse everywhere, which is the opposite of what
`circumscribe` asks for. Registered in `KNOWN_GAPS`.

### The two instruments T157 left 3-D-only

`SolidBackend.constructor_2d` is the lookup that was missing: `pybosl2.shapes2d.<name>` against
`pybosl2.sdf.shapes2d.<name>2d`. With it:

* **`effective_defaults()`** answers for all nine 2-D shapes. It previously said *"the sdf backend
  has no shape constructor 'rect'"* for every one of them — the one tool that reports what an
  omitted argument resolves to could not be pointed at a third of the library. No name is used in
  both dimensions, so trying 3-D then 2-D is exact, and the refusal for a name in neither now
  says so.
* **The per-option parity measure**, in the plane: **26 forward, 2 reverse** on first reading.

| category | count | why it is not debt |
|---|---|---|
| `anchor`, `spin` | 15 | applied by the façade's `_placed_2d`, not by each primitive (SPEC C-10) — the opposite of T40's choice in 3-D, and **recorded against the behavioural scan** rather than waived |
| `path`→`paths`, `tips`→`num_sides` | 2 | spellings, now in `SdfBackend._OWN_NAMES_2D` |
| `uniform`, `realign`, `circumscribe` | 3 | tessellation (B-9's carve-out) |
| `circle(points=, corner=)`, `square(center=)` | 4 | the façade reduces each to something the backend already builds, and the behavioural scan proves it end to end |
| `rect(atype=)`, `star(atype=)` | 2 | honest debt, both recorded |

`_OWN_NAMES_2D` is kept apart from the 3-D table rather than merged into it because `sides` and
`tips` both mean `num_sides` — `regular_ngon`'s and `star`'s spellings of one parameter — so the
union would not invert, and the 3-D table's inverse is relied on. The 2-D reverse scan therefore
asks "does some CSG name this shape takes map to it" instead of inverting, which is exact.

### Left open, deliberately

* **`star(atype=)`** — T157's PAR-5 finding, unchanged: the CSG star anchors to a box of ±radius
  and the field to the star's real bounding box, 1.91mm apart at `anchor=LEFT` on
  `tips=5, radius=20, inner_radius=8`, and the field matches none of CSG's three atypes. The
  anchoring has to be reconciled before the choice can be exposed.
* **`ellipse(uniform=True, circumscribe=True)`** — refused by name, with the reason and BOSL2's
  own non-existence assertion recorded in `KNOWN_GAPS`.
* **`text(language=, script=)`** — both backends hand these to the host's font engine, which is
  where the glyphs come from in either case (B-10). Measured on this machine: the shaper leaves
  `Ab` alone for `fr` and `he` alike, so there is nothing for the two to differ about. Recorded in
  `ACCEPTED_AND_IGNORED` with that measurement rather than claimed as parity.

### Found and not fixed

Nothing. Every drop the scan found is closed or recorded with its measurement.

## T157 — The flat façade is narrower than the shapes under it ✅

**Requirement:** SPEC B-9 (the façade exposes the **union** of what the backends build, and a
caller-supplied argument the backend cannot honour is refused by name, not dropped), PAR-4 (parity
is measured per option), E-8 (a wrong answer we can see coming is an error), G-6.

B-9 has been measured since T39, and driven from **146 unreachable options to zero** across nine
tasks. Every instrument that measured it walks `pybosl2.solid`:

| instrument | what it scans |
|---|---|
| `test_backend_matrix.py::test_the_facade_exposes_every_shared_constructors_full_surface` | `solid._SHARED_3D` |
| `test_option_parity.py`'s `GAPS` | `solid.__all__` |
| `effective_defaults()` | the 3-D constructor lookup — it answers *"the sdf backend has no shape constructor 'rect'"* for every 2-D shape there is |

So the question had never been asked of `pybosl2.flat`. Asking it found **18 unreachable
options** — 15 real, 3 spellings the façade already carries under another name — against **0** for
the same scan over the 3-D façade:

| shape | unreachable | kind |
|---|---|---|
| `ellipse` | `circumscribe`, `uniform` | tessellation |
| `rect` | `atype` | anchor vocabulary |
| `regular_ngon` | `chamfer`, `align_tip`, `align_side` | shape |
| `star` | `align_tip`, `align_pit`, `atype` | shape, anchor vocabulary |
| `trapezoid` | `rounding`, `chamfer`, `flip`, `fn`, `fa`, `fs` | shape, tessellation |

Each one was reachable only by importing `pybosl2.shapes2d`, which ties the caller's code to the
CSG backend — the single thing B-9 exists to prevent. **Fourteen are closed.**

### A dilation is a union, not a growth

The SDF `regular_ngon` refused `rounding=` with *"the sdf ngon has no corner rounding; build it on
the csg backend, or round the field with `.round()` afterwards."* Both halves are wrong, and the
second is wrong in a way worth keeping: **the hint recommends a route that does not work.**

Growing a field is `f - r`, which is the dilation only where `f` is a true Euclidean distance.
`_polygon_sdf_xy` documents what the convex-polygon field actually is — `max` over the edges'
half-planes, "exact perpendicular distance near every face and a sign-correct **underestimate out
past vertices**" — and dilating an underestimate rounds the corner by too little:

| outline | `offset(r)` error | where |
|---|---|---|
| 12-gon, r=10, rounding 0.8 | 0.0216 mm | at BOSL2's own outline |
| hexagon, r=20, rounding 3 | 0.4019 mm | " |
| square, r=15, rounding 2 | 0.5504 mm | " |
| pentagon, r=12, rounding 1.5 | 0.2865 mm | " |
| triangle, r=25, rounding 4 | **1.9120 mm** | " |

The ordering is the mechanism: the sharper the corner, the larger the underestimate.

What does work is a **union**. Every point within `r` of a convex `P` has its nearest point of `P`
on an *edge*, so `P ⊕ ball(r)` is `P` together with one stadium per edge — and a stadium is
`segment_distance - r`, which is exact in a min/max tree. `_dilated_polygon_sdf` is that, and
against BOSL2's own outline:

| outline | worst \|field\| at the outline |
|---|---|
| hexagon / pentagon / triangle / square / 12-gon | 3.6e-15 / 2.4e-15 / 7.1e-15 / 3.6e-15 / 2.7e-15 |
| trapezoid: upright / sheared / rectangular / tapered | 3.1e-15 / 2.4e-15 / 2.0e-15 / 8.9e-15 |

That makes **ten stated reasons in this campaign not to survive being checked**, and the second of
them ours. The identity behind it is worth stating once: a regular n-gon's rounding insets the
vertex by `r/sin((180-360/n)/2)`, and since `sin(90 - 180/n) = cos(180/n)`, inset-then-dilate lands
back on the original apothem exactly.

### Two chamfer conventions, which are not interchangeable

BOSL2 cuts a chamfered corner two different ways, and this matters because they look alike:

* **`trapezoid` and `rect`** cut at the corner circle's **tangent chord** — the same circle a
  rounding would arc around, sampled at two points.
* **`regular_ngon`** cuts **perpendicular to the vertex axis**, at `chamfer·cot(180/n)` either
  side of the inset vertex.

Using the trapezoid's construction on an n-gon is wrong by 0.40mm on a hexagon and 2.0mm on a
triangle, so each builds its own and a test holds the two apart.

### The defect the measurement found rather than needed

BOSL2 guards an n-gon's corner treatment with `inset >= radius`. That is the **rounding's** limit
exactly — its arcs meet there, and the field agrees with the outline to 1e-14 right up to it. It is
not the chamfer's: a chamfer face has to stay inside its own half-step or neighbouring faces cross,
which gives `chamfer <= radius / (cot²(180/n) + sec(180/n))`.

| polygon | old guard allowed | real limit | factor |
|---|---|---|---|
| 12-gon, r=10 | 9.659 | **0.668** | 14.4 |
| octagon, r=12 | 11.09 | 1.736 | 6.4 |
| hexagon, r=20 | 17.32 | 4.814 | 3.6 |
| triangle, r=25 | 12.50 | 10.71 | 1.2 |

Everything in between built a **self-intersecting outline** and extruded it in silence. One of them
was a fixture in this suite: `test_shapes2d_object.py` asserted that `octagon(radius=12,
chamfer=2)` cut the corner, and it did — through the opposite side. Both backends refuse it now
with the limit named (E-8), and the fixture keeps the case with a chamfer the shape can take.

### What closed, and how

| option | SDF route | measured |
|---|---|---|
| `regular_ngon(rounding=)` | inward offset dilated back out | 3.6e-15 |
| `regular_ngon(chamfer=)` | the 2n-gon cut perpendicular to each vertex axis | 4.0e-15 |
| `trapezoid(rounding=)` | same dilation, on an outline whose corners all differ | 3.1e-15 |
| `trapezoid(chamfer=)` | the corner circles' tangent chords | 1.6e-15 |
| `regular_ngon(align_tip=, align_side=)` | a turn about the origin | 1.8e-15 |
| `star(align_tip=, align_pit=)` | the same turn; a pit is half a step from a tip | 1.8e-15 |
| `trapezoid(flip=)` | accepted, inert — it only turns a *negative* treatment, and those are refused | — |
| `ellipse(circumscribe=, uniform=)`, `trapezoid(fn=, fa=, fs=)` | tessellation, accepted and ignored under B-9's carve-out | — |
| `rect(atype=)` | `BOX` is what the field already does, to the last digit; `PERIM` refused by name | — |

A per-corner list or a negative treatment is refused by name on the field backend: a per-corner
rounding is not one Minkowski sum, and a negative one is a concave fillet *outside* the corner —
a subtraction rather than a dilation. A list of zeros asks for nothing and is not refused, which is
B-9's carve-out and the hole T40 found in it.

Two bounds defects came with the construction. The dilation's box is the **offset** outline's grown
by the radius, not the untreated outline's — reporting the latter made a rounded hexagon of radius
20 claim 20.0 where it reaches 19.54, out by the rounding's own sagitta and in the direction that
makes a bound useless (S-2b). And the fit guard was wrong twice: `_is_convex` on the offset outline
passes a diamond offset past its own incircle, since an inverted diamond is still convex. It is a
half-plane test now, and it bites exactly at the incircle.

### Left open, deliberately

* **`star(atype=)` is not a missing option but a missing agreement.** The CSG star anchors to a box
  of ±radius in both axes; the field anchors to the star's real bounding box. On `tips=5,
  radius=20, inner_radius=8, anchor=LEFT` those differ by **1.91mm**, and the field matches *none*
  of the three atypes CSG offers (hull, box, intersect). Exposing the choice would promise a
  decision between anchor rules while the default rule itself disagrees across the backends, so
  the anchoring has to be reconciled first — a PAR-5 defect this task found by asking B-9's
  question. It is the one row in `RECORDED`, with that measurement as its reason.
* **The other two instruments stay 3-D-only.** Widening them needs a model of the façade's
  *routing* that the reach measure does not: `square` is built by `rect2d` on the field backend,
  and the 2-D primitives leave `anchor`/`spin` to the façade's own `_placed_2d` wrapper. Widened
  naively, the per-option parity measure reports 33 gaps of which 20 are false — 17 `anchor`/`spin`
  pairs and 3 on `square`. The real residue is `circle(corner=, points=)` and the two `atype`s.
* **`effective_defaults()` cannot see a 2-D shape at all**, so B-9's carve-out — tessellation
  options may be ignored "provided `effective_defaults()` says so" — is met by the docstrings here
  rather than by that function. `ellipse(realign=)` has been accepted and ignored without it since
  it was written; `circumscribe` and `uniform` join it.

### Found and not fixed

* **The 3-D reach scan was reading `csg - sdf`, not the union.** It is the union now, which is what
  B-9 says, and the change found nothing in three dimensions — the figure reads zero either way.
  But the narrower question could not see an option *both* backends build that the façade does not
  expose, and that is the half that was failing in two dimensions (`star`'s `outer_radius`).
* **`regular_ngon`'s `treatment=` group refused a chamfer** on the stated ground that "a polygon's
  corners round and do not chamfer" (G-6's second worked example). That described the façade's
  signature, not the polygon. The rule keeps one example now — `teardrop`, whose rim genuinely has
  no rounded form on either backend — and G-6 carries a note saying why the other went.
* **`fa` is still accepted and unused on the trapezoid's rounding**, as everywhere else the curve
  sampler counts fragments by length.

## T156 — A bevel tooth is not a loft, and the price of pretending it is ✅

**Requirement:** SPEC S-46a (a refusal names a reason the spec accepts), E-8 (where no check is
possible the limit is recorded), PAR-1.

T155 left a decision rather than a conclusion: it recorded *"one loft per tooth, between planar
sections, unioned — a loft whose sections lie in arbitrary planes, and `teeth` times the field"*
as the route that would close `BevelGear` and `WormGear`, and said the choice was about cost.
**This task measures that route. It is priced wrong in both directions, and the decision closes
against building it.** That is the ninth stated reason in this campaign not to survive being
checked, and the first one that was mine.

### Cheaper than recorded: the `teeth` lofts are not needed

Written in coordinates on the pitch cone's apex — `z = pr/tan(pitch_angle) + (pr−rr)·sin(pitch_angle)`,
the same point T155 derived — a ring is not `teeth` transformed profiles. It is **one** fixed
planar profile under `u(v) · zrot(θ(v))`, where

```
P(q) = (q1,  q2·cos(pitch_angle) + pr,  q2·sin(pitch_angle) − pr/tan(pitch_angle))
```

is the flat tooth outline the part already extrudes. Checked against the part's own transform
chain — not against the mesh, which would only check the mesh against itself — over the same six
argument sets T155 used:

| | worst &#124;claim − part's own chain&#124; |
|---|---|
| all six argument sets | **7.1e-15 … 1.4e-14 mm** |

And the gear is its own rotational copy: every tooth is the first turned by `360/teeth`, to
**0.0 mm**. So the azimuth folds modulo `360/teeth` and **one** profile test serves every tooth.
`slices` leaves with it, as the tessellation of a smooth two-parameter motion (SPEC B-9) — the
same carve-out `linear_extrude(twist=)` got in T142.

### Dearer than recorded: what is left is not an algebraic solve

One tooth's sections are planar, as T155 measured. They are **not parallel**, which T155 did not
measure, and a loft field's station is not the pencil ratio between the two bounding planes unless
they are. Keying it there is a reparametrisation of the ruling, so it misplaces the surface:

| Argument set | planes apart | closest plane separation inside the slab | crack at the blank/tooth seam | p95 |
|---|---|---|---|---|
| `mod=5, teeth=20` | 1.36° | 1.644 mm | 0.0142 mm | 0.0128 |
| `mod=5, teeth=30, pitch_angle=30` | 0.66° | 1.692 | 0.0067 | 0.0063 |
| `mod=5, teeth=20, spiral_angle=0` | 0.26° | 1.962 | 0.0005 | 0.0004 |
| `mod=5, teeth=20, slices=12` | 0.57° | 0.676 | 0.0026 | 0.0022 |
| `mod=3, teeth=40, face_width=20` | 2.74° | 2.870 | 0.0796 | 0.0702 |
| **`mod=2, teeth=12, pitch_angle=60`** | **36.11°** | **0.003** | **singular** | **1.585** |
| `WormGear mod=5, teeth=30` | 6.00° | 1.152 | 0.0094 | 0.0055 |
| `WormGear mod=3, teeth=20` | 6.00° | 0.838 | 0.0059 | 0.0030 |

The last bevel row is the one that settles it. On a 60° cone a slab's two section planes stand
36° apart and their line of intersection passes **0.003 mm** from the slab's own surface, so the
pencil ratio is singular *inside* the solid it is supposed to describe.

"Crack" is the right word rather than "error", and that is the second half of the finding. The
decomposition T155's route needs does hold, and it is held by a test: the gear is a **flat**-section
blank — the `2·teeth`-gon of root-land endpoints, which do share a height at every station, so the
existing `lofted_prism` builds it — unioned with `teeth` **tilted**-section lofts, at a volume
ratio of 1.00 within 2%. But the two pieces share a chord at every station, that chord's ruled
quad is not planar, and the blank keys it on `z` while the tooth keys it on the pencil. Two
parametrisations of one interface leave a gap in the solid, not a surface slightly out of place.

Three further facts close off the routes that would have avoided a station altogether:

| If this were true | then | measured |
|---|---|---|
| side faces planar | a slab is a polyhedron: an intersection of half-spaces | **0.043 … 1.412 mm out of plane** |
| sections are scalings about one point | the apex projection reads the station off directly | residual **0.18 … 1.03 mm** |
| a tooth section is convex | the slab is a hull of two convex sections | **exactly two reflex corners**, where each flank meets the root land |

### What exactness would actually require

With the structure known, membership is **one scalar equation** in **one** unknown:

```
n · zrot(−θ(u)) X = u·d          for the fixed profile's own plane (n, d)
```

and `θ(u)` is closed form — the station's distance from the gear centre is `u·ocone_rad`, the
cutter arc is a circle of known radius about a known centre, so the law of cosines gives the arc
angle and with it the station point (checked to 1e-9 over all six sets). It is still
**transcendental** in `u`, because `θ(u)` enters inside a cosine and does not come back out.

**The spiral is the whole obstacle.** `θ` swings **14.47°** across the default gear's face width;
were it constant the apex projection above would be exact, cheap, and per *gear* rather than per
tooth. So the limit is not "a loft is hard" but "this gear's station is the root of a
transcendental equation", which is a sentence a reader can check and act on.

### What changed

Nothing about the built geometry: both parts refuse exactly as before. What changed is the stated
reason on both, the fourth narrowing of
`test_each_refusal_names_a_reason_the_spec_accepts` — its vocabulary is now the single word
*transcendental*, and the three wordings it has retired were each retired by measurement — and
`tests/test_a_bevel_tooth_is_a_cone_scaling.py` (49 tests), which fails if any of the facts above
stops being true. Four negative controls were run against it: perturbing the apex by 0.001 mm,
putting `sin` where the profile needs `tan`, dropping the `/sin(pitch_angle)` from `θ`, and
folding on `360/(teeth+1)`. The first one **passed** on the first attempt, which was the test's
fault and not the gear's — the apex appeared on both sides of the comparison and cancelled. It is
built from `pitchoff` on one side and the apex on the other now, and the control bites.

**T14 closes here**, at 49 of 51, with its last two refusals characterised rather than estimated.

## T155 — A gear's ring is not a section ✅

**Requirement:** SPEC S-46a (a refusal names a reason the spec accepts), E-8 (where no check is
possible the limit is recorded), PAR-1.

**What this task does is measure the last two refusals, and it does not close them.** `BevelGear`
and `WormGear` are what is left of T14's eleven. Both carried: *"a field reads a loft pointwise by
recovering which station a point belongs to — `z` for a twisted prism, `atan2` for a helix — and
then undoing that station's transform. A cone-swept tooth's station is recoverable from neither."*

### Half of that is false, which makes eight of eleven

A bevel gear's station **is** recoverable from the point, and analytically rather than by fitting.
A ring's profile origin lands at radius `u·pr` and height `(1−u)·pr/tan(pitch_angle) + pitchoff`,
so measured from `z = pr/tan(pitch_angle) + pitchoff` its distance is `u·pr/sin(pitch_angle)` — a
function of the station alone. The spherical radius about that apex separates every section:

| Argument set | min gap between sections | widest section band |
|---|---|---|
| `mod=5, teeth=20` | +1.28 mm | 0.56 |
| `mod=5, teeth=30, pitch_angle=30` | +1.51 | 0.27 |
| `mod=2, teeth=12, pitch_angle=60` | +0.69 | 0.42 |
| `mod=5, teeth=20, slices=12` | +0.20 | 0.56 |
| `mod=3, teeth=40, face_width=20` | +3.00 | 0.18 |

### What is actually in the way, and it is checkable

**A ring of these lofts is not a section.** Each ring is `teeth` copies of a flat profile, one per
tooth, each carried by its own transform — so measured against its own best-fit plane:

| | whole ring | one tooth |
|---|---|---|
| `BevelGear` | **44.13 mm out of plane** | **0.000000** |
| `WormGear` | **34.32 mm out of plane** | **0.000000** |

No scalar station has level sets coinciding with such rings, so *recovering a station does not
recover a section*. Keying the interpolation on the sphere that does separate them misplaces the
surface by a median **0.09 mm** and a worst **0.55 mm** over the default gear's 1,680 vertices,
where the rest of this backend agrees with its meshes to about 1e-15. That is not a small
discrepancy of the same kind; it is a different solid, which is why nothing shipped.

`WormGear` is the worse of the two: `_m_xrot` carries each section about the hob's axis *before*
the per-tooth turn, so every tooth's station turns about a **different axis**, and a scan over
offsets of a single such axis leaves the sections overlapping by about 4° against bands 3.7° wide.
There is not even a separating station there to approximate with.

### The route that would close them, priced rather than taken

The same measurement names it: **one loft per tooth**, each between genuinely planar sections,
unioned. One tooth's ring is planar to 0.000000, so a loft whose sections lie in *arbitrary
planes* — rather than at heights, which is what `lofted_prism` does — has an exact station per
tooth. The cost is that primitive plus `teeth` times the field: 20 to 40 unioned lofts of six
sections each. **So this is a decision about cost, not a question about whether it can be done**,
and it is recorded here in those terms rather than settled.

> **T156 settled it, and this paragraph is wrong in both directions.** The `teeth` lofts are not
> needed — a ring is one profile under `u·zrot(θ)` about the cone apex, turned `teeth` times — and
> the per-tooth station is not exact either, because consecutive sections are planar but *not
> parallel*. See [T156](#t156--a-bevel-tooth-is-not-a-loft-and-the-price-of-pretending-it-is-).
> Every measurement above still stands; it is the conclusion drawn from them that moved.

The third narrowing of `test_each_refusal_names_a_reason_the_spec_accepts` goes with it. Its
vocabulary has now been narrowed three times and every time by a reason that turned out to be
false: "non-convex" (wrong about five parts, T142), "a station that cannot be recovered from the
point" (wrong about this one), and what it accepts now is the ring that is not a section.

**Nothing about the built geometry changes in this task.** The two parts refuse exactly as before,
for a reason that is now measured, with `tests/test_the_gear_ring_is_not_a_section.py` failing if
any of the four facts it rests on stops being true.

## T154 — The loft interpolates its sections, and `Rail` is four of them ✅

**Requirement:** SPEC PAR-1 (anything expressible as a field is available on the SDF backend),
S-46a (a refusal names a reason the spec accepts), PAR-4 (one rule, not two spellings of it).

**The primitive T14 named, built and measured.** Two of its last four parts were recorded as
needing *"a lofted prism whose cross-section is interpolated per point from tree-valued vertices
— a new primitive either way, not a route."* T153 found one of them (`ThinningWall`) needed no such
thing. `Rail` does, and this task establishes why with two measurements rather than an assertion:

| Measurement | Result |
|---|---|
| `Rail`'s side faces, out of plane | **0.4423** where the profile pinches |
| why | the pinch moves outward toward the tapered ends, so those faces are genuinely ruled |
| its profile at the waist | **reflex**, so eroding the profile's field rounds what a loft mitres |

So no number of plane cuts describes it — which is what T153's route was — and the interpolation
is unavoidable.

### What the field does

The station comes from `z`, as it does for every other loft in the module; what is undone is not a
transform but the **interpolation**. Each vertex of the section is the linear interpolation of two
rings' corresponding vertices, so every coordinate is an expression, and the section's own field is
the decomposition `pybosl2/sdf/paths.py` already uses for a fixed outline — its convex hull minus
the pockets between hull and boundary — emitted against those expressions.

**The decomposition is now computed once and emitted twice**, which is the shape PAR-4 asks for:
`_decomposition_plan` answers *which* convex pieces a polygon is, in indices; the float emitter
folds each edge's coefficients at build time as it always did, and the new one builds them as
expressions. Routing the existing path through the expression emitter would have cost every part a
tree node per edge where it now has a constant, which is why there are two emitters and one plan.

| Check | Result |
|---|---|
| a two-section loft against this backend's own `prismoid`, 567 points | **0 sign disagreements**, values identical inside to 1e-9 |
| identical sections | an exact prism (−5.0 at the centre of a 10mm cube) |
| `Rail`'s 28 mesh vertices, through the field | worst **3e-5**, which is the 4-decimal sections this test types in |
| the V-groove | empty: +2.0 at its middle, +0.5 at its mouth, −2.05 in the web below |

### The bug it nearly shipped with

The plan was first taken from the loft's **first** section — for a rail, the end ring, where two
chamfer vertices have merged into their neighbours. `_is_convex` sees a convex polygon there, so
the decomposition became the section's convex hull and **filled the V-groove**: the notch read 2.44
inside the material and one mesh vertex sat 1.05 outside the field. Nothing else in the suite would
have noticed a rail with no groove in it.

The plan comes from the section with the most distinct vertices now, and **that section's winding
orders every ring**: normalising each ring's winding independently is the other way to break this,
since it would reverse one ring and not another and destroy the vertex correspondence the whole
construction rests on.

### And `Rail` is four sections

`lofted_prism` is a shared constructor now. The CSG half is the short half, because a stack of
corresponding rings *is* a vertex grid: `VNF.vertex_array(grid, caps=BUTT, col_wrap=True)` builds
the surface and its caps, and BOSL2's own `vnf_vertex_array` was already in the library. The rule
for what makes a loft is checked once, in `plan_lofted_prism`, so the two backends cannot disagree
about what they were given (PAR-4). Neither side anchors: the sections carry coordinates and the
heights say where they go, which is how the rest of the extrusion family behaves.

`Rail` is its four rings — tapered, body, body, tapered — turned a quarter turn to put the length
along y. **Volume ratio 1.00000000** against the 52-face polyhedron on three argument sets, with
every mesh vertex on the field (worst 2.7e-15). 49 of the 51 parts build on either backend now, and
the two that refuse are both lofts whose sections are scaled as well as turned.

**It is the one refusal of the eleven whose stated reason was right.** T142 found seven were wrong
and T153 found `ThinningWall`'s was too; this one measured out as recorded, and cost the only
primitive the campaign has had to build.

### Two errors, and only one of them was catchable by the check I had

* **The ring order.** The sections were first written in the order the measured points sort into,
  which joins the waist vertices to each other and reads the profile as a notch cut into the top.
  The polyhedron's own order joins them to the **bottom corners** — a dovetail the slider grips.
  Both readings use the same eight points, so **every mesh vertex lies on both** and the vertex
  check could not tell them apart: 6192.609 against 6861.199, found only by comparing volumes.
  *A vertex set does not pin a connectivity*, which is the lesson worth keeping: "every vertex
  lies on the field" is necessary and not sufficient, and the volume is what discriminates.
* **The anchoring.** Both constructors first re-centred the loft by an anchor, which moves the
  solid away from the heights the caller gave. The extrusion family here is absolute —
  `linear_extrude` runs from 0 to its height — so the loft honours its coordinates and takes no
  anchor at all.

### And a hole in `VNF.vertex_array` that only one gate could see

The first loft build had Rail's exact volume and exact bounding box and was **not watertight**: 12
edges used once. A row that names the same point twice -- the loft idiom for a vertex that
disappears -- made two indices for one point, and the cap cannot wind the zero-length edge between
them while the side cells can, so each held a boundary the other did not match. A row's twins are
welded to one index now, which is a fix for any capped vertex array, not just this part. *Volume
and box agreed throughout; `is_watertight` was the only thing that noticed, which is the argument
for measuring a mesh four ways.*

### Found by converting it: `Rail` built a self-intersecting solid

A tall, narrow rail drives the tapered end ring's waist vertices *past* the centreline —
`x7 = w/2 - attack_len·sin(30°) - h/2·sin(angle)` goes negative, −0.468 for `l=150, w=8, h=12` —
so the section crosses itself and encloses no single area. **The polyhedron triangulated it
anyway**, for the whole campaign, and nothing noticed. A mesh will happily triangulate a bow tie
while a field decomposes it into something else, so the two backends would describe different
solids from the same numbers. `plan_lofted_prism` refuses it by name, which is what E-8 is for.
* **A degenerate edge is floored, not skipped.** The float emitter drops a zero-length edge at
  build time; an expression's length is only zero at some stations, so it is floored at 1e-9 of the
  section's scale instead. That matters within a nanometre of a station where two vertices meet,
  and at such a station the edge lies in the end cap, where reading zero is the right answer.
