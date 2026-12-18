# Reference sheet: 6.5-inch woofer (generic)

- **Object id:** `woofer_6in5`
- **Archetype:** Typical 6.5-inch cone woofer with a stamped steel basket and a ferrite magnet. Frame sizes come from the Ciare NDI6.50W-8 datasheet; motor, coil and cone sizes from the MCM 55-5665 datasheet, a 6.5-inch woofer of the same class. The model is generic, not a copy of either.
- **Units and axes:** mm, Z up, front of the driver facing +Z, back of the magnet on Z = 0
- **Brand policy:** Generic object: no logos, labels or printed text. The reference photo shows a sticker on the basket; the model leaves it off.

## Sources

| id | kind | title | read on |
|---|---|---|---|
| `ciare_spec` | spec_sheet | [Ciare NDI6.50W-8 datasheet (PDF)](https://en.toutlehautparleur.com/media/catalog/product/datasheet/ciare/NDI6.50W-8.pdf) | 2026-12-15 |
| `mcm_spec` | spec_sheet | [MCM 55-5665 6.5 in. woofer datasheet (PDF)](https://www.farnell.com/datasheets/2364870.pdf) | 2026-12-15 |
| `commons_rear` | image_page | [File:12zollhinten.jpg (Wikimedia Commons)](https://commons.wikimedia.org/wiki/File:12zollhinten.jpg) | 2026-12-15 |
| `commons_diagram` | image_page | [File:Speaker-cross-section.svg (Wikimedia Commons)](https://commons.wikimedia.org/wiki/File:Speaker-cross-section.svg) | 2026-12-15 |

## Facts

| id | value | kind | confidence | source | quote or method |
|---|---|---|---|---|---|
| `outer_diameter` (outer diameter of the frame) | 165 mm | stated | high | `ciare_spec` | paraphrase: outside diameter 165 mm |
| `cutout_diameter` (baffle cut-out diameter) | 145 mm | stated | high | `ciare_spec` | paraphrase: baffle cut-out diameter 145 mm |
| `overall_depth` (overall depth, front of gasket to back of magnet) | 74.5 mm | stated | medium | `ciare_spec` | paraphrase: overall depth 74.5 mm |
| `flange_thickness` (flange plus gasket thickness) | 2.5 mm | stated | medium | `ciare_spec` | paraphrase: flange and gasket thickness 2.5 mm |
| `bolt_circle` (mounting hole circle diameter) | 154.5 mm | stated | high | `ciare_spec` | paraphrase: mounting holes on a 154.5 mm circle |
| `bolt_holes` (number of mounting holes) | 4 count | stated | high | `ciare_spec` | paraphrase: 4 mounting holes |
| `bolt_hole_d` (mounting hole diameter) | 5 mm | stated | high | `ciare_spec` | paraphrase: mounting holes 5 mm |
| `magnet_diameter` (ferrite magnet diameter) | 100 mm | stated | high | `mcm_spec` | paraphrase: magnet ferrite Y35, 100 x 20 mm, 503 g |
| `magnet_height` (ferrite magnet height) | 20 mm | stated | high | `mcm_spec` | paraphrase: magnet ferrite Y35, 100 x 20 mm, 503 g |
| `gap_height` (magnetic gap height) | 6 mm | stated | high | `mcm_spec` | paraphrase: gap height 6 mm |
| `coil_diameter` (voice coil diameter) | 38.5 mm | stated | high | `mcm_spec` | paraphrase: voice coil diameter 38.5 mm |
| `winding_length` (voice coil winding height) | 21 mm | stated | high | `mcm_spec` | paraphrase: voice coil winding length 21 mm, 2 layers |
| `piston_diameter` (effective piston diameter) | 127 mm | stated | medium | `mcm_spec` | paraphrase: effective piston diameter 127 mm |
| `xmax` (one-way linear excursion (Xmax)) | 7.5 mm | stated | high | `mcm_spec` | paraphrase: Xmax 7.5 mm |
| `materials` (materials) | die-cast aluminium basket, paper and Kevlar cone, rubber surround, paper dust cap text | stated | high | `mcm_spec` | paraphrase: basket die-cast aluminium; cone paper + Kevlar; surround rubber; dust cap paper with copper ring |
| `cone_diameter` (cone outer diameter) | 117.5 mm | derived | medium | `piston_diameter` | Piston = cone + 2 x (surround width / 3); surround outer edge at the estimate surround_clamp_d 146: w = 1.5 x (146 - 127) / 2 = 14.25, cone = 146 - 2w = 117.5 |

## Estimates (no source gives these)

| id | value | why |
|---|---|---|
| `surround_clamp_d` | 146 mm | Surround glued just outside the 145 mm cut-out, under the gasket. |
| `basket_t` | 1.2 mm | Stamped steel sheet, as in the reference photo. |
| `spoke_count` | 6 count | 6.5-inch stamped baskets usually have 4 to 6 legs; the 12-inch photo shows about 8. |
| `flange_t` | 1.5 mm | Part of the stated 2.5 mm flange plus gasket. |
| `back_plate_t` | 6 mm | Same steel thickness as the top plate (gap height). |
| `pole_d` | 36.5 mm | Leaves room for the 38.5 mm coil and its former in the gap. |
| `pole_vent_d` | 10 mm | Common vent size; the photo shows a vented pole. |
| `magnet_id` | 50 mm | Ring magnets this size usually have about half the outside diameter as the hole. |
| `top_plate_id` | 40 mm | Coil 38.5 mm plus a small gap. |
| `spider_od` | 120 mm | Must sit on the basket shelf inside the cone. |
| `dust_cap_d` | 48 mm | A little wider than the coil, as in the diagram. |
| `cone_neck_z` | 47.5 mm | Just above the spider, so the coil stays centred in the gap at rest. |

## Reference images

| id | view | licence | author | use | file |
|---|---|---|---|---|---|
| `rear_photo` | rear three-quarter, magnet up | Public domain | Günther Nubert | modelling_only | [refs/rear34_photo_commons_12in.png](refs/rear34_photo_commons_12in.png) ([page](https://commons.wikimedia.org/wiki/File:12zollhinten.jpg)) |
| `diagram` | schematic cross-section | CC BY-SA 3.0 (also GFDL) | Iain (en.wikipedia User:Iain) | modelling_only | [refs/diagram_cross_section.png](refs/diagram_cross_section.png) ([page](https://commons.wikimedia.org/wiki/File:Speaker-cross-section.svg)) |

## Parts

| part | what it is | driven by |
|---|---|---|
| `basket` | Basket (frame) | `outer_diameter`, `cutout_diameter`, `overall_depth`, `flange_thickness`, `bolt_circle`, `bolt_holes`, `bolt_hole_d`, `basket_t`, `spoke_count`, `flange_t` |
| `gasket` | Gasket | `outer_diameter`, `flange_thickness`, `flange_t`, `surround_clamp_d` |
| `back_plate` | Back plate and pole piece | `magnet_diameter`, `back_plate_t`, `pole_d`, `pole_vent_d`, `gap_height` |
| `magnet` | Ferrite magnet | `magnet_diameter`, `magnet_height`, `magnet_id` |
| `top_plate` | Top plate | `magnet_diameter`, `gap_height`, `top_plate_id` |
| `voice_coil` | Voice coil | `coil_diameter`, `winding_length`, `gap_height`, `xmax` |
| `spider` | Spider | `spider_od`, `coil_diameter` |
| `cone` | Cone | `cone_diameter`, `piston_diameter`, `cone_neck_z`, `materials` |
| `surround` | Rubber surround | `cone_diameter`, `surround_clamp_d` |
| `dust_cap` | Dust cap | `dust_cap_d` |
| `terminals` | Terminals |  |
