# RevealNails V2 - interface validation report

This report has two parts that must not be confused:

1. **Geometry validation** - computed by the Blender script from the model. It can say how much of
   each shell an interface pattern covers and whether that coverage follows the intended order.
2. **Physical validation** - whether a real adhesive interface releases at the required force.
   Only physical testing can establish this. **It has not been done.**

## Part 1 - Geometry validation (computed)

| Interface | Between shells | Pattern | Intended release | Coverage (measured on mesh) |
|---|---|---|---|---|
| D | 4-5 | sparse stripes | 1st | 16.2% |
| C | 3-4 | dot matrix | 2nd | 29.2% |
| B | 2-3 | perimeter band | 3rd | 55.1% |
| A | 1-2 | full film | 4th | 86.7% |

| Check | Result | Detail |
|---|---|---|
| Coverage rises along the intended release order (D < C < B < A) | PASS | D 16% < C 29% < B 55% < A 87% |
| Each coverage step is at least 1.30x (geometry design rule) | PASS | D->C 1.80x, C->B 1.89x, B->A 1.57x |
| Every interface lies inside the gap between its two shells | PASS | gap 0.030 mm each |
| Every interface has adhesive geometry | PASS | minimum coverage 16.2% |

Remaining stack height over the natural nail after each reveal (assumes each interface
leaves with the shell removed - design intent, not verified):

| Shells left | Stack height |
|---|---|
| 5 | 1.17 mm |
| 4 | 0.94 mm |
| 3 | 0.71 mm |
| 2 | 0.48 mm |
| 1 | 0.25 mm |

A PASS above means the *geometry* matches the intended hierarchy. It does **not** mean the
interfaces will release in that order. Coverage is only one influence on release force; the
adhesive formula, surface treatment (primer / release coat), shell stiffness, peel angle, peel rate
and interface geometry all matter, and can outweigh coverage.

## Part 2 - Physical validation

**Status: NOT PERFORMED. Release forces are unknown. The D -> C -> B -> A order is an *intended*
release hierarchy, not a proven one.**

Needed before any claim about sequential removal:

- Peel tests of each interface on flat coupons of the real shell material, at the peel angle and
  rate a wearer actually uses, then on curved nail-shaped samples.
- Repeat after realistic wear: water, soap, heat, hand cream and several days of flexing.
- A statistical margin between neighbours: the weakest measured release of each interface must stay
  above the strongest measured release of the interface above it.
- Sequential-removal trials on finger forms, recording any case where a lower shell lifts.
- Confirm which surface the adhesive stays on after peeling (it should leave with the removed shell).
- Skin and nail compatibility testing of the adhesive by a qualified cosmetic safety assessor.
