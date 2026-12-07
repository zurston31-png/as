# RevealNails – Version 2

Version 1 is unchanged in `../revealnails_prototype.py` and `../output/`. Version 2 is a separate script with its own output.

```bash
blender -b -P revealnails_v2.py -- --out ./output     # or: python3 revealnails_v2.py --out ./output
# options: --no-render, --samples 64, --preview
```

## What changed from Version 1

1. **Intended release hierarchy.** In Version 1 the top interface (D) covered *more* area than C and B. Version 2 orders the interfaces as an **intended** release hierarchy, D → C → B → A: D is meant to release first, A last. The pattern sizes are in `ADHESIVE_GEOMETRY` at the top of the script.
2. **Automatic geometry checks.** Each run measures how much of the shell each interface covers, using the Blender meshes themselves, and writes `output/geometry_validation_report.md`. The run fails if the geometry stops matching the intended order. Re-running the checks with the Version 1 pattern values gives FAIL, as it should.
3. **Finger model.** The new scene `RevealNails_OnFinger` shows an idealised fingertip and natural nail plate in six stages: the bare nail, day 1, and after each of the four reveals. Each stage is labelled with the remaining stack height.

## Geometry validation vs physical validation

| | Geometry validation | Physical validation |
|---|---|---|
| Question | Does the interface coverage follow the intended order? | Does a real interface release at the required force? |
| Who can answer | This script (Blender) | Peel testing on real materials only |
| Status | **PASS** (see report) | **NOT PERFORMED** |

Coverage is **not** peel strength. Release force also depends on the adhesive formula, surface treatment (primer and release coat), shell stiffness, peel angle, peel rate and interface geometry. A geometry PASS only means the model is consistent with the intended hierarchy.

Current coverage (measured): D 16% < C 29% < B 55% < A 87%.

## Remaining stack height over the natural nail

| Stage | Shells | Height |
|---|---|---|
| Day 1 | 5 | 1.17 mm |
| Reveal 1 | 4 | 0.94 mm |
| Reveal 2 | 3 | 0.71 mm |
| Reveal 3 | 2 | 0.48 mm |
| Reveal 4 | 1 | 0.25 mm |

This assumes each interface leaves with the shell removed above it. That is the design intent and has not been verified.

## Output

- `revealnails_v2.blend`: scenes Stacked, Exploded and OnFinger
- `geometry_validation_report.md`: Part 1 (computed geometry checks) and Part 2 (physical validation: not performed, with the tests needed)
- `revealnails_finger_reveal_sequence.png`, `revealnails_finger_side_profile.png`: new in Version 2
- `revealnails_exploded_engineering.png`: interface labels now show coverage and intended release order
- `revealnails_stacked_product.png`, `revealnails_side_view_layers.png`, `revealnails_stacked_top.png`

## Limits

- The fingertip is an idealised shape, not a scan. Use a measured finger scan for real fit and comfort studies.
- Peel-start features (side-corner lift zone, stepped edges) are the next planned step and are not modelled yet.
