# RevealNails – Blender prototype

A parametric Blender model of the five-layer RevealNails press-on system.

> **Status:** this is a visualization. The shell dimensions are editable design placeholders. The four controlled-release adhesive interfaces are **unvalidated concepts**: their pattern, chemistry, thickness and peel force have not been tested. Only the base layer's conventional press-on glue is an existing method.

## Run

```bash
blender -b -P revealnails_prototype.py -- --out ./output            # Blender 4.2+ / 5.x
python3 revealnails_prototype.py --out ./output                     # or with `pip install bpy`
# options: --no-render, --samples 64, --preview (40% resolution)
```

Edit the `DIM` dictionary at the top of the script, in millimetres, then re-run. Both scenes share the same mesh data, so they stay in sync.

## What's in `output/`

| File | Content |
|---|---|
| `revealnails_prototype.blend` | Scenes `RevealNails_Stacked` and `RevealNails_Exploded`, each with Shells, Adhesive_Interfaces, Cameras (Perspective, Top, Side), Stage_Lighting and Labels collections |
| `revealnails_stacked_product.png` | Stacked product render |
| `revealnails_exploded_engineering.png` | Exploded engineering render, with every part labelled |
| `revealnails_side_view_layers.png` | True-scale orthographic side view showing the five shell edges |
| `revealnails_stacked_top.png` | Orthographic top view |
| `textures/art_*.png` | Procedural artwork for each shell (also packed into the .blend) |

## Layer stack (default values)

| Layer | Part | Thickness |
|---|---|---|
| Top | Shell 5 – Fuchsia Heart (worn first) | 0.20 mm |
| | Interface D – release stripes *(concept)* | 0.03 mm |
| | Shell 4 – Berry Ombré | 0.20 mm |
| | Interface C – dot matrix *(concept)* | 0.03 mm |
| | Shell 3 – Rose Polka | 0.20 mm |
| | Interface B – perimeter band *(concept)* | 0.03 mm |
| | Shell 2 – Petal French | 0.20 mm |
| | Interface A – full film *(concept)* | 0.03 mm |
| | Shell 1 – Bare Blush (base) | 0.20 mm |
| Bottom | Conventional press-on glue | 0.05 mm |
| | **Total** | **1.17 mm** |

Each shell is offset along the surface normal of the one below it, so the layers nest exactly instead of being stacked flat. Every shell and interface object has `spec_status` and dimension metadata in its Custom Properties. A text block named `RevealNails_SPEC_STATUS` in the .blend lists the status and the dimensions.

## Open engineering questions (not answered by this model)

- Release order: the top interface must let go before the ones below it. That needs peel strength to rise from D to A. This is a requirement, not a result.
- How the wearer starts the peel: no pull tab or edge feature is modelled yet.
- Whether a 0.20 mm shell is stiff and durable enough, how long the interfaces stay stable on the nail, and what residue they leave.
