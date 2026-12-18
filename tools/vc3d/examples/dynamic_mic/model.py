"""Handheld dynamic microphone, built from its reference sheet (refsheet.json).

Every size comes from ``D`` (cited facts or listed estimates); see refsheet.md.
Millimetres, Z up, connector end on Z = 0. Each part is a named object that hangs
on the handle by a prismatic ``explode_<part>`` joint along +Z, so a video can pull
the mic apart, hide a part or highlight it. Generic design: no logo, no text.
"""
import math

import sand3d as s3d

# Tiny sizes no source needs to give (bevels, roundings); listed so a reviewer sees them.
COSMETIC = {"edge_round": 0.6, "seam_groove": 0.3, "band_chamfer": 0.4,
            "coil_wall": 0.3, "film_t": 0.25, "gap": 0.4, "cart_wall": 1.2,
            "front_plate": 2.4, "mesh_band": 1.6, "tab": 1.6}

# How far each part slides along +Z when fully exploded (mm). Layout, not a measurement.
EXPLODE = {"xlr_insert": -40, "transformer": -18, "shock_mount": 8, "magnet_cup": 40,
           "capsule_housing": 62, "magnet": 86, "pole_piece": 92, "voice_coil": 104,
           "diaphragm": 116, "windscreen": 150, "grille": 200}

LABELS = {"handle_body": "Handle", "xlr_insert": "XLR connector", "transformer": "Transformer",
          "shock_mount": "Rubber shock mount", "capsule_housing": "Cartridge front",
          "magnet_cup": "Gold rear can", "magnet": "Magnet", "pole_piece": "Pole piece",
          "voice_coil": "Voice coil", "diaphragm": "Diaphragm", "windscreen": "Foam windscreen",
          "grille": "Grille"}

# Animated teardown (vc3d/animate.py): the diaphragm and the voice coil glued behind it move
# together with the sound; the coil glows with the loudness, as that is where the signal is made.
TEARDOWN = {"moving": ["diaphragm", "voice_coil"],
            "focus": ["diaphragm", "voice_coil", "pole_piece", "magnet"],
            "glow": ["voice_coil"], "travel_mm": 2.4, "wiggle_hz": 4.0,
            "pointers": {"diaphragm": "Diaphragm", "voice_coil": "Voice coil", "magnet": "Magnet"},
            "titles": {"start": "Dynamic microphone", "teardown": "What's inside",
                       "sound": "Sound moves the diaphragm"},
            "note": "Movement enlarged and slowed so you can see it"}

# Camera views. "side" matches the reference photo (side elevation, orthographic).
VIEWS = {
    "side": {"dir": (0, -1, 0), "ortho": True, "fill": 1.08, "res": (700, 1600), "match_image": "side_photo",
             "silhouette_tolerance_mm": 1.0,
             "background": (0.92, 0.92, 0.92), "floor": False},
    "hero": {"dir": (0.55, -1.0, 0.42), "fill": 1.25, "res": (1600, 1600)},
    "exploded": {"dir": (0.6, -1.0, 0.18), "fill": 1.12, "res": (1080, 1920), "explode": 1.0, "floor": False},
    "cutaway": {"dir": (0.35, -1.0, 0.5), "fill": 1.05, "res": (1600, 1600), "cutaway": True,
                "cutaway_keep": ["xlr_insert"], "frame": [95, 170]},
}


def build(D, explode=0.0):
    s3d.facets(96)
    L = D.fact("overall_length")
    head_d = D.fact("head_diameter")
    top_z = D.fact("handle_top_z")

    body = handle_body(D, L, top_z)
    xlr = xlr_insert(D)
    xfmr = transformer(D)
    shock = shock_mount(D, top_z)
    # Inner parts follow real photos: an SM58 taken apart (refs/sm58_*.jpg) for the cartridge
    # sizes, and an opened moving-coil capsule (refs/ws19_*.png) for how the coil, dome and
    # magnet sit. The cartridge's black front stands on the handle's top inside the grille;
    # its gold rear can goes down into the handle, wrapped in the rubber shock mount.
    front_top = top_z + D.est("cart_front_len")
    plate_z = front_top - COSMETIC["front_plate"]  # top of the gold can's front plate (outer pole)
    housing = cartridge_front(D, top_z, front_top)
    cup, magnet, pole = magnet_assembly(D, top_z - D.est("cart_rear_len"), plate_z)
    coil_h = D.est("coil_len")
    coil_z = plate_z - coil_h * 0.45  # the coil sits in the gap, half below the plate's face
    coil = voice_coil(D, coil_z, coil_h)
    diaphragm = diaphragm_part(D, coil_z + coil_h)
    centre = L - head_d / 2  # the grille ball's centre, so its top is the mic's top
    foam = windscreen(D, centre, head_d, top_z)
    grille = grille_ball(D, centre, head_d, top_z)

    base = s3d.local(body)
    parts = (xlr, xfmr, shock, housing, cup, magnet, pole, coil, diaphragm, foam, grille)
    for part in parts:
        travel = EXPLODE[part.name]
        s3d.joint(f"explode_{part.name}", part, base, kind="prismatic", axis="+Z",
                  range=(min(0, travel), max(0, travel)))
    mic = s3d.assembly("dynamic_mic", body, *parts, top=s3d.Frame((0, 0, top_z)))
    if explode:
        for name, travel in EXPLODE.items():
            s3d.pose(mic, travel * explode, joint=f"explode_{name}")
    return mic


def handle_body(D, L, top_z):
    """Die-cast handle: the measured taper from the tail up to the collar, hollow inside."""
    wall = D.est("handle_wall")
    r = {z: D.fact(f) / 2 for z, f in ((30, "handle_w_z30"), (60, "handle_w_z60"),
                                         (90, "handle_w_z90"), (106, "handle_w_z106"))}
    r_tail = D.fact("tail_diameter") / 2
    seam = D.fact("seam_z")
    r_top = r[106]
    g, e = COSMETIC["seam_groove"], COSMETIC["edge_round"]
    bore_xlr = D.est("xlr_insert_d") / 2 + 0.1
    outline = [(bore_xlr, 0), (r_tail - e, 0), (r_tail, e), (r[30], 30), (r[60], 60), (r[90], 90),
               (r[106], 106), (r_top, seam - 0.5), (r_top - g, seam - 0.2), (r_top - g, seam + 0.2),
               (r_top, seam + 0.5), (r_top, top_z - e), (r_top - e, top_z),
               (r_top - wall, top_z), (r_top - wall, 70), (r_tail + 1.5 - wall, 22),
               (bore_xlr, 22)]
    body = s3d.revolve("handle_body", outline)
    s3d.material(body, "painted_metal", color="#2e3033", roughness=0.5)  # fact housing_finish
    return body


def xlr_insert(D):
    """Male 3-pin XLR insert (fact connector): a plastic disc with three brass pins."""
    d, pin_d, circle = D.est("xlr_insert_d"), D.est("xlr_pin_d"), D.est("xlr_pin_circle_d")
    z, h, pin_len = 8, 12, 7.5
    disc = s3d.at(s3d.cylinder("xlr_disc", d, h), z=z)
    pins = s3d.at(s3d.cylinder("xlr_pin", pin_d, pin_len),
                  on=s3d.ring(3, circle / 2, start=90).move(z=z - pin_len))
    pins = s3d.merge(*pins)
    s3d.material(disc, "plastic", color="#151515")
    s3d.material(pins, "brass", color="#d8b45a")
    return s3d.group("xlr_insert", disc, pins)


def transformer(D):
    """Small transformer in the handle (fact transformer), with its copper winding showing."""
    a = D.est("transformer_size")
    core = s3d.at(s3d.box("xfmr_core", a, a * 0.7, a), z=62)
    s3d.chamfer(core, 0.5, edges="all")
    wind = s3d.at(s3d.tube("xfmr_winding", a * 0.62, a * 0.36, a * 0.8), z=62 + a * 0.1)
    s3d.material(core, "steel", color="#55595e")
    s3d.material(wind, "copper", color="#c4703a", roughness=0.35)
    return s3d.group("transformer", core, wind)


def shock_mount(D, top_z):
    """Soft rubber sleeve the capsule floats in (fact shock_mount)."""
    od = D.est("shock_od")
    h = D.est("cart_rear_len") - 4
    sleeve = s3d.at(s3d.tube("shock_sleeve", od, D.fact("cart_rear_d") + 0.4, h), z=top_z - h)
    s3d.fillet(sleeve, 1.2, edges="bottom")
    s3d.material(sleeve, "rubber", color="#1c1c1c")
    return s3d.group("shock_mount", sleeve)


def cartridge_front(D, z0, z1):
    """Black front section of the cartridge (sm58_parts, sm58_front): a short cylinder with
    rear ports in its floor, six tabs on its rim and a woven mesh band at its base."""
    d, wall, floor = D.fact("cart_front_d"), COSMETIC["cart_wall"], 1.6
    rear = D.fact("cart_rear_d") / 2 + 0.1
    outline = [(rear, 0), (d / 2, 0), (d / 2, z1 - z0), (d / 2 - wall, z1 - z0),
               (d / 2 - wall, floor), (rear, floor)]
    shell = s3d.revolve("cartridge_front_shell", outline)
    s3d.hole(shell, 1.8, on=s3d.ring(8, (d / 2 - wall + rear) / 2))  # ports seen in sm58_parts
    shell = s3d.at(shell, z=z0)
    t = COSMETIC["tab"]
    tabs = s3d.at(s3d.box("cartridge_tab", t, t, t),
                  on=s3d.ring(6, d / 2 - wall - t / 2).move(z=z1))
    tabs = s3d.merge(*tabs)
    band = s3d.at(s3d.tube("cartridge_mesh_band", d - 0.1, d - 2 * wall, COSMETIC["mesh_band"]), z=z0)
    s3d.material([shell, tabs], "plastic", color="#141516", roughness=0.45)
    s3d.material(band, "brushed_steel", color="#b9bcc0", roughness=0.5)
    return s3d.group("capsule_housing", shell, tabs, band)


def magnet_assembly(D, z0, plate_z):
    """Gold rear can (sm58_parts) that doubles as the magnet cup: its front plate is the outer
    pole, with the ring gap the coil moves in; magnet and centre pole stand inside
    (ws19_pole_in_gap)."""
    d, m_d, length = D.fact("cart_rear_d"), D.fact("magnet_d"), D.est("magnet_len")
    plate = COSMETIC["front_plate"]
    gap_d = D.fact("coil_d") + 2 * COSMETIC["gap"]
    h = plate_z - z0
    floor = 1.4
    outline = [(0, 0), (d / 2, 0), (d / 2, h), (gap_d / 2, h), (gap_d / 2, h - plate),
               (d / 2 - 0.8, h - plate), (d / 2 - 0.8, floor), (0, floor)]
    cup = s3d.at(s3d.revolve("rear_can", outline), z=z0)
    s3d.chamfer(cup, 0.3, edges="all")
    pole_h = 2.5
    m_z = plate_z - length
    magnet = s3d.at(s3d.cylinder("magnet_disc", m_d, length - pole_h), z=m_z)
    pole = s3d.at(s3d.cylinder("pole_disc", m_d, pole_h), z=plate_z - pole_h)
    s3d.material(cup, "brass", color="#c9a24a", roughness=0.3)
    s3d.material(magnet, "steel", color="#9aa3ad", roughness=0.3)
    s3d.material(pole, "brushed_steel")
    return s3d.group("magnet_cup", cup), s3d.group("magnet", magnet), s3d.group("pole_piece", pole)


def voice_coil(D, z, h):
    d = D.fact("coil_d")
    coil = s3d.at(s3d.tube("coil_winding", d, d - 2 * COSMETIC["coil_wall"], h), z=z)
    s3d.material(coil, "copper", color="#c4703a", roughness=0.3)
    return s3d.group("voice_coil", coil)


def diaphragm_part(D, z):
    """Mylar film (fact diaphragm_shape): a dome as wide as the coil standing at its rim
    (ws19_coil_at_dome, photo_dome_ratio) and a flat ring out to the cartridge rim."""
    d, dome_d, t = D.fact("diaphragm_d"), D.fact("coil_d"), COSMETIC["film_t"]
    dome = s3d.at(s3d.shell(s3d.dome("diaphragm_dome", dome_d, D.est("dome_depth")), t, open="-Z"), z=z)
    surround = s3d.at(s3d.tube("diaphragm_surround", d, dome_d - 0.4, t), z=z)
    s3d.join(dome, surround)
    s3d.material(dome, "glossy_plastic", color="#e0c875", opacity=0.9)
    return s3d.group("diaphragm", dome)


def head_profile(D, top_z):
    """The grille's outline as (z, radius) points, measured on the photo.

    Photo widths are scaled by head_diameter / photo_head_width, so the head is the
    stated 51 mm at its band while keeping the photo's shape (slightly pointed on top).
    """
    k = D.fact("head_diameter") / D.fact("photo_head_width")
    band_z = D.fact("grille_band_z")
    under_band = D.fact("head_diameter") / 2 - D.est("band_wall")
    pts = [(top_z + 4.5, D.fact("grille_base_width") / 2)]
    for z in (124, 130):
        pts.append((z, D.fact(f"head_w_z{z}") * k / 2))
    pts.append((band_z, under_band))
    for z in (144, 150, 156, 158, 160, 161):
        pts.append((z, D.fact(f"head_w_z{z}") * k / 2))
    pts.append((D.fact("overall_length"), 0.0))
    return pts


def _smooth(pts, n=12):
    """Catmull-Rom through (z, r) points, n samples per span; keeps every input point."""
    out = []
    ext = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    out.append(pts[-1])
    return [(z, max(r, 0.0)) for z, r in out]


def windscreen(D, centre, head_d, top_z):
    """Open-cell foam lining just inside the grille (fact foam_lining)."""
    inset = D.est("grille_wire_d") + 0.3
    t = D.est("foam_t")
    prof = [(z, r) for z, r in _smooth(head_profile(D, top_z)) if z >= top_z + 6]
    outer = [(max(r - inset, 0.0), z - (0.6 if r < 4 else 0)) for z, r in prof]
    inner = [(max(r - inset - t, 0.0), z - t * 0.9) for z, r in reversed(prof)]
    outline = outer + inner
    foam = s3d.revolve("windscreen_foam", outline)
    s3d.material(foam, "foam", color="#2a2a2c", roughness=1.0)
    return s3d.group("windscreen", foam)


def grille_ball(D, centre, head_d, top_z):
    """Steel head of woven diamond mesh on the measured outline: base ring, mesh, middle band."""
    wire = D.est("grille_wire_d")
    base_w = D.fact("grille_base_width")
    band_z, band_h = D.fact("grille_band_z"), D.fact("grille_band_h")
    r_handle = D.fact("handle_w_z106") / 2
    z_ring = top_z + 4.5
    ring_outline = [(r_handle - 1.5, top_z), (r_handle, top_z), (base_w / 2, top_z + 2.5),
                    (base_w / 2, z_ring), (base_w / 2 - 1.5, z_ring), (r_handle - 1.5, top_z + 2.5)]
    ring = s3d.revolve("grille_base_ring", ring_outline)
    band = s3d.at(s3d.tube("grille_band", head_d, head_d - 2 * D.est("band_wall") - 1.2, band_h),
                  z=band_z - band_h / 2)
    s3d.chamfer(band, COSMETIC["band_chamfer"], edges="all")
    # Mesh: two families of 45-degree spirals (loxodromes) on the measured surface.
    # Along a meridian of arc length s, a 45-degree line turns by ds / r.
    prof = list(reversed(_smooth(head_profile(D, top_z), n=40)))  # from the top down
    prof = [(z, r - wire / 2) for z, r in prof]
    start = next(i for i, (z, r) in enumerate(prof) if r >= 4.0)  # stop short of the pole
    track, theta = [], 0.0
    for i in range(start, len(prof)):
        if i > start:
            (z0, r0), (z1, r1) = prof[i - 1], prof[i]
            theta += math.hypot(z1 - z0, r1 - r0) / ((r0 + r1) / 2)
        track.append((prof[i][0], prof[i][1], theta))
    step = max(1, len(track) // 48)
    track = track[::step] + ([track[-1]] if (len(track) - 1) % step else [])
    n = int(round(D.fact("mesh_cells_across") * math.pi))
    wires = []
    for sign in (1, -1):
        for k in range(n):
            t0 = 2 * math.pi * k / n
            pts = [(r * math.cos(t0 + sign * th), r * math.sin(t0 + sign * th), z) for z, r, th in track]
            with s3d.facets(5):
                wires.append(s3d.wire("grille_wire", s3d.spline(pts), wire))
    mesh = s3d.merge(*wires)
    cap_z, cap_r = track[0][0], track[0][1]
    cap = s3d.at(s3d.dome("grille_cap", 2 * cap_r + 1.5, D.fact("overall_length") - cap_z), z=cap_z)
    s3d.material([ring, band, mesh, cap], "brushed_steel", color="#c8cbd0", roughness=0.45)
    return s3d.group("grille", ring, band, mesh, cap)
