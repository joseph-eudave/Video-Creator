# Reference sheet: Handheld dynamic vocal microphone (generic)

- **Object id:** `dynamic_mic`
- **Archetype:** Classic cardioid handheld dynamic vocal mic. Outside sizes follow the Shure SM58, the best documented example of the type; the model is generic.
- **Units and axes:** mm, Z up, connector end on Z = 0, grille on top
- **Brand policy:** Generic object: no logos, model names or printed text. The reference photo shows a brand logo on the collar; the model leaves that band plain.

## Sources

| id | kind | title | read on |
|---|---|---|---|
| `shure_spec` | spec_sheet | [Shure SM58 user guide and specifications (PDF)](https://www.fullcompass.com/common/files/1626-ShureSM58SpecsSheet.pdf) | 2026-12-15 |
| `wiki_sm58` | encyclopedia | [Shure SM58 (Wikipedia)](https://en.wikipedia.org/wiki/SM58) | 2026-12-15 |
| `shure_inside` | manufacturer_page | [How they did it: inside the SM58](https://www.shure.com/en-US/insights/how-they-did-it-inside-the-sm58) | 2026-12-15 |
| `shure_features` | manufacturer_page | [SM58 features](https://www.shure.com/en-MEA/performance-production/louder/sm58-features) | 2026-12-15 |
| `commons_sm58` | image_page | [File:Shure SM58.jpg (Wikimedia Commons)](https://commons.wikimedia.org/wiki/File:Shure_SM58.jpg) | 2026-12-15 |
| `commons_diagram` | image_page | [File:Tauchspulenmikrofon.svg (Wikimedia Commons)](https://commons.wikimedia.org/wiki/File:Tauchspulenmikrofon.svg) | 2026-12-15 |

## Facts

| id | value | kind | confidence | source | quote or method |
|---|---|---|---|---|---|
| `overall_length` (overall length) | 162 mm | stated | high | `shure_spec` | OVERALL DIMENSIONS ... 162 mm (6 3/8in.) |
| `head_diameter` (grille (head) diameter) | 51 mm | stated | medium | `shure_spec` | OVERALL DIMENSIONS ... 51 mm (2 in.) |
| `tail_diameter` (diameter at the connector end) | 23 mm | stated | medium | `shure_spec` | OVERALL DIMENSIONS ... 23 mm (29/32in.) |
| `net_weight` (net weight) | 298 g | stated | high | `shure_spec` | 298 grams (10.5 oz) |
| `housing_finish` (housing and grille finish) | dark gray enamel handle, matte silver steel mesh grille text | stated | high | `shure_spec` | Dark gray, enamel-painted, die cast metal; matte-finished, silver colored, spherical steel mesh grille |
| `cartridge_type` (cartridge type) | dynamic (moving coil) text | stated | high | `shure_spec` | Dynamic (moving coil) |
| `connector` (connector) | male 3-pin XLR text | stated | high | `shure_spec` | Three-pin professional audio connector (male XLR type) |
| `foam_lining` (foam inside the grille) | open-cell foam lining the grille text | stated | medium | `wiki_sm58` | paraphrase: the rounded grille is lined with reticulated open-cell foam that acts as a pop filter |
| `shock_mount` (capsule shock mount) | capsule floats in a soft rubber mount text | stated | medium | `wiki_sm58` | paraphrase: a pneumatic shock mount, the capsule held in a soft rubber balloon |
| `diaphragm_shape` (diaphragm shape) | Mylar film, central dome with a ring-shaped surround text | stated | medium | `shure_inside` | paraphrase: a Mylar diaphragm molded in a doughnut shape with a central dome; the voice coil is attached to its rear |
| `transformer` (transformer in the handle) | transformer inside the handle, held in adhesive text | stated | medium | `shure_features` | paraphrase: a transformer in the handle is secured with adhesive compound |
| `photo_tail_width` (width at the tail (photo)) | 22.8 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 225), scaled so its height equals fact 'overall_length'; widest width between z=2 and z=4 mm above the base |
| `handle_w_z30` (handle width 30 mm up) | 24.2 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: same silhouette and scale; widest width between z=30 and z=32 mm |
| `handle_w_z60` (handle width 60 mm up) | 27.1 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: same silhouette and scale; widest width between z=60 and z=62 mm |
| `handle_w_z90` (handle width 90 mm up) | 30.4 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: same silhouette and scale; widest width between z=90 and z=92 mm |
| `handle_w_z106` (handle width at the top of the taper) | 32.9 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: same silhouette and scale; widest width between z=106 and z=108 mm |
| `handle_top_z` (top of the handle collar) | 115 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure profile: height where the width jumps from 33 mm (handle) to 37 mm (grille base), between z=114 and z=116 |
| `seam_z` (seam line on the handle) | 111 mm | measured_from_image | low | `side_photo` | visible horizontal seam line at photo pixel row 262 (top of silhouette at row 16, 0.2069 mm per px): (798 - 262) x 0.2069 = 110.9 mm |
| `grille_base_width` (width of the grille's base ring) | 37.4 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: same silhouette and scale; widest width between z=117 and z=119 mm |
| `grille_band_z` (height of the grille's middle band) | 136 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure profile: centre of the widest plateau (49.7 mm wide from z=134 to z=138) |
| `grille_band_h` (height of the grille's middle band) | 4 mm | measured_from_image | low | `side_photo` | vc3d.imgmeasure profile: length of the widest plateau, z=134 to z=138 |
| `photo_head_width` (widest width of the head, at the middle band (photo)) | 50.1 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=137.5 and z=138.5 mm above the base. 1.8 percent under the stated 51 mm; the model scales every head width from the photo by 51 / 50.1. |
| `head_w_z124` (grille mesh width 124 mm up (photo)) | 42.8 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=123.5 and z=124.5 mm above the base |
| `head_w_z130` (grille mesh width 130 mm up (photo)) | 46.6 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=129.5 and z=130.5 mm above the base |
| `head_w_z144` (grille mesh width 144 mm up (photo)) | 46.3 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=143.5 and z=144.5 mm above the base |
| `head_w_z150` (grille mesh width 150 mm up (photo)) | 41.8 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=149.5 and z=150.5 mm above the base |
| `head_w_z156` (grille mesh width 156 mm up (photo)) | 33.3 mm | measured_from_image | medium | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=155.5 and z=156.5 mm above the base |
| `head_w_z158` (grille mesh width 158 mm up (photo)) | 28.6 mm | measured_from_image | low | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=157.5 and z=158.5 mm above the base |
| `head_w_z160` (grille mesh width 160 mm up (photo)) | 22.1 mm | measured_from_image | low | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=159.5 and z=160.5 mm above the base |
| `head_w_z161` (grille mesh width 161 mm up (photo)) | 14.7 mm | measured_from_image | low | `side_photo` | vc3d.imgmeasure: silhouette of image 'side_photo' (pixels with any channel < 240, to keep the bright mesh edge), scaled so its height equals fact 'overall_length'; widest width between z=160.5 and z=161.5 mm above the base |
| `mesh_cells_across` (diamond mesh cells across the grille's front) | 14 count | measured_from_image | low | `side_photo` | counted by eye on a 4x enlargement of the band area: about 14 diamond cells across the visible width |
| `photo_cart_front_ratio` (cartridge front section width / handle top width) | 0.866 ratio | measured_from_image | low | `sm58_parts` | pixel extents read on a 10 px grid over the photo (scripts/grid.py): black front section x 458..633 = 175 px; handle top section beside it, at its printed band, x 639..841 = 202 px. Both lie at about the same distance from the camera; perspective adds a few percent of doubt. |
| `photo_cart_rear_ratio` (gold rear can width / cartridge front width) | 0.68 ratio | measured_from_image | low | `sm58_parts` | pixel extents read on a 10 px grid over the photo (scripts/grid.py): gold can x 502..621 = 119 px over the front section's 175 px |
| `photo_diaphragm_ratio` (diaphragm (foam disc) width / cartridge rim width) | 0.83 ratio | measured_from_image | low | `sm58_front` | along the long axis of the tilted circles: foam disc from (315,78) to (413,190) = 149 px; outer rim from (300,68) to (418,203) = 179 px. The foam lies on the diaphragm and covers it edge to edge. |
| `photo_dome_ratio` (dome width / diaphragm width) | 0.5 ratio | measured_from_image | low | `sm58_front` | the raised centre under the foam, from (340,103) to (388,160) = 75 px, over the foam disc's 149 px on the same axis |
| `ws19_coil_at_dome` (where the coil sits) | the coil former stands at the rim of the central dome text | measured_from_image | medium | `ws19_capsule` | seen on the photo: the coil former rises straight from the dome's edge; the dome is 70 px wide on a 218 px diaphragm (0.32) in this older capsule |
| `ws19_pole_in_gap` (magnet layout) | centre pole piece on the magnet, inside an iron cup; the coil moves in the ring-shaped gap between them text | measured_from_image | medium | `ws19_magnet` | seen on the photo |
| `cart_front_d` (cartridge front section diameter) | 28.5 mm | derived | low | `sm58_parts` | photo_cart_front_ratio x handle_w_z106 (0.866 x 32.9) |
| `cart_rear_d` (gold rear can diameter) | 19.4 mm | derived | low | `sm58_parts` | photo_cart_rear_ratio x cart_front_d (0.68 x 28.5) |
| `diaphragm_d` (diaphragm diameter) | 23.7 mm | derived | low | `sm58_front` | photo_diaphragm_ratio x cart_front_d (0.83 x 28.5) |
| `coil_d` (voice coil and dome diameter) | 11.8 mm | derived | low | `sm58_front` | photo_dome_ratio x diaphragm_d (0.5 x 23.7); the coil sits at the dome's rim (ws19_coil_at_dome) |
| `magnet_d` (magnet and pole diameter) | 10.4 mm | derived | low | `ws19_magnet` | coil_d minus the coil wall (2 x 0.3) and the gap (2 x 0.4): the pole fills the coil with a small gap (ws19_pole_in_gap) |

## Estimates (no source gives these)

| id | value | why |
|---|---|---|
| `handle_wall` | 2.0 mm | No source gives the die-cast wall; 2 mm is a sturdy wall that leaves room for the connector and capsule. |
| `xlr_insert_d` | 19.0 mm | Must fit inside the 23 mm tail with the 2 mm wall. |
| `xlr_pin_d` | 1.6 mm | Typical XLR pin size; the XLR standard was not read for this sheet. |
| `xlr_pin_circle_d` | 10.0 mm | Pins spaced to fit the 19 mm insert; not from the XLR standard. |
| `shock_od` | 29.0 mm | Fills the handle bore at the top (33 mm outside minus two 2 mm walls); wraps the gold rear can, as the parts photo shows the can going into the handle. |
| `foam_t` | 3.0 mm | Thickness of the foam lining is not published. |
| `grille_wire_d` | 0.7 mm | Looks about 0.7 mm in the enlarged photo; not measured precisely. |
| `transformer_size` | 14.0 mm | Size not published; a small cube that fits the 25 mm bore. |
| `band_wall` | 1.0 mm | Thickness of the middle band beyond the mesh; read by eye from the photo, not measured. |
| `cart_front_len` | 14.0 mm | Read by eye on the front photo: the black front section is about half as long as it is wide. Both photos are at an angle, so not measured. |
| `cart_rear_len` | 26.0 mm | Read by eye on the parts photo: the gold can shows a bit longer than it is wide, behind the front section. Tilted view, not measured. |
| `magnet_len` | 12.0 mm | Magnet plus pole; hidden in every photo. About half the can's depth, as in the capsule photo. |
| `coil_len` | 3.0 mm | Coil winding height; hidden in the photos. A thin winding, like the coil former in the capsule photo. |
| `dome_depth` | 3.0 mm | How far the dome rises; the foam in the front photo shows a clear bump. About a quarter of its width. |

## Reference images

| id | view | licence | author | use | file |
|---|---|---|---|---|---|
| `side_photo` | side elevation, grille up, plain white background | CC BY 2.5 | Iain Fergusson (Iainf); derivative work: Binksternet | modelling_only | [refs/side_photo_commons_sm58.png](refs/side_photo_commons_sm58.png) ([page](https://commons.wikimedia.org/wiki/File:Shure_SM58.jpg)) |
| `diagram` | schematic cross-section | CC BY-SA 3.0 (also GFDL 1.2, CC BY-SA 2.5/2.0/1.0) | Arne Nordmann (norro) | modelling_only | [refs/diagram_dynamic_mic.png](refs/diagram_dynamic_mic.png) ([page](https://commons.wikimedia.org/wiki/File:Tauchspulenmikrofon.svg)) |
| `sm58_parts` | from above at an angle: an SM58 taken apart, cartridge lying front-down beside the handle's top section | Unknown; a private modelling reference, never shown in a video | Unknown (sent by Joseph) | modelling_only | [refs/sm58_parts_laid_out.jpg](refs/sm58_parts_laid_out.jpg) ([page](Sent by Joseph in this task's thread on 2026-12-15 (where the photo first appeared is unknown))) |
| `sm58_front` | cartridge front at an angle, grille removed | Unknown; a private modelling reference, never shown in a video | Unknown (sent by Joseph) | modelling_only | [refs/sm58_cartridge_front.jpg](refs/sm58_cartridge_front.jpg) ([page](Sent by Joseph in this task's thread on 2026-12-15 (where the photo first appeared is unknown))) |
| `sm58_tail` | handle top section from below | Unknown; a private modelling reference, never shown in a video | Unknown (sent by Joseph) | modelling_only | [refs/sm58_cartridge_tail.jpg](refs/sm58_cartridge_tail.jpg) ([page](Sent by Joseph in this task's thread on 2026-12-15 (where the photo first appeared is unknown))) |
| `ws19_capsule` | WWII army moving-coil mic capsule taken apart, from the front: outer pole piece, diaphragm, clamp ring | Unknown (photos submitted by members of the Wireless-Set-No19 Group); a private modelling reference, never shown in a video | Members of the Wireless-Set-No19 Group | modelling_only | [refs/ws19_capsule_parts.png](refs/ws19_capsule_parts.png) ([page](https://www.royalsignals.org.uk/articles/mic-element/mic.htm)) |
| `ws19_magnet` | the same capsule, magnet side: iron cup with magnet and centre pole piece, next to the diaphragm in its outer pole piece | Unknown (photos submitted by members of the Wireless-Set-No19 Group); a private modelling reference, never shown in a video | Members of the Wireless-Set-No19 Group | modelling_only | [refs/ws19_magnet_side.png](refs/ws19_magnet_side.png) ([page](https://www.royalsignals.org.uk/articles/mic-element/mic.htm)) |

## Parts

| part | what it is | driven by |
|---|---|---|
| `handle_body` | Handle | `overall_length`, `tail_diameter`, `handle_w_z30`, `handle_w_z60`, `handle_w_z90`, `handle_w_z106`, `handle_top_z`, `seam_z`, `handle_wall` |
| `xlr_insert` | XLR connector | `connector`, `xlr_insert_d`, `xlr_pin_d`, `xlr_pin_circle_d` |
| `transformer` | Transformer | `transformer`, `transformer_size` |
| `shock_mount` | Rubber shock mount | `shock_mount`, `shock_od`, `cart_rear_d` |
| `capsule_housing` | Cartridge front | `cart_front_d`, `photo_cart_front_ratio`, `cart_front_len` |
| `magnet_cup` | Gold rear can (magnet cup) | `cart_rear_d`, `photo_cart_rear_ratio`, `cart_rear_len`, `coil_d` |
| `magnet` | Magnet | `magnet_d`, `magnet_len`, `ws19_pole_in_gap` |
| `pole_piece` | Pole piece | `magnet_d`, `ws19_pole_in_gap` |
| `voice_coil` | Voice coil | `coil_d`, `coil_len`, `ws19_coil_at_dome` |
| `diaphragm` | Diaphragm | `diaphragm_shape`, `diaphragm_d`, `coil_d`, `dome_depth`, `photo_dome_ratio` |
| `windscreen` | Foam windscreen | `foam_lining`, `head_diameter`, `foam_t`, `head_w_z130`, `head_w_z150` |
| `grille` | Grille | `head_diameter`, `overall_length`, `photo_head_width`, `grille_base_width`, `grille_band_z`, `grille_band_h`, `head_w_z124`, `head_w_z130`, `head_w_z144`, `head_w_z150`, `head_w_z156`, `head_w_z160`, `mesh_cells_across`, `grille_wire_d`, `housing_finish`, `head_w_z158`, `head_w_z161` |
