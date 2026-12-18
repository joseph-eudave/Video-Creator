"""6.5-inch cone woofer, built from its reference sheet (refsheet.json).

Every size comes from ``D`` (cited facts or listed estimates); see refsheet.md.
Millimetres, Z up, the front of the driver faces +Z and the back of the magnet sits on
Z = 0. Each part hangs on the basket by a prismatic ``explode_<part>`` joint along Z,
so a video can pull the driver apart, hide a part or highlight it.
Generic design: no logo, no label, no printed text.
"""
import math

import sand3d as s3d

# Small sizes no source needs to give (wall and film thicknesses, rounding); listed for review.
COSMETIC = {"cone_t": 0.6, "surround_t": 0.8, "spider_t": 0.5, "former_t": 0.2, "edge": 0.4,
            "leg_width_deg": 12, "surround_roll_h": 4.0, "spider_rolls": 5, "vent_d": 6}

# How far each part slides along Z when fully exploded (mm). Layout, not a measurement.
EXPLODE = {"back_plate": -60, "magnet": -40, "top_plate": -20, "spider": 24, "voice_coil": 60,
           "cone": 80, "surround": 95, "dust_cap": 110, "gasket": 125}

LABELS = {"basket": "Basket", "gasket": "Gasket", "back_plate": "Back plate and pole",
          "magnet": "Ferrite magnet", "top_plate": "Top plate", "voice_coil": "Voice coil",
          "spider": "Spider", "cone": "Cone", "surround": "Surround", "dust_cap": "Dust cap",
          "terminals": "Terminals"}

# Parts that really move together when the speaker plays (for explainer plans).
MOVES_WITH_SOUND = ["cone", "dust_cap", "voice_coil"]

VIEWS = {
    "hero": {"dir": (0.45, -1.0, 0.95), "fill": 1.2, "res": (1600, 1600)},
    "rear34": {"dir": (0, -0.82, 0.58), "rotate_deg": (180, 0, 0), "fill": 1.15, "res": (1200, 1060),
               "compare_image": "rear_photo", "background": (1, 1, 1), "floor": False,
               "compare_note": "Visual comparison only: the photo is a 12-inch driver of the same build, "
                               "used for the look of the parts; sizes come from the 6.5-inch datasheets."},
    "exploded": {"dir": (0.6, -1.0, 0.3), "fill": 1.1, "res": (1080, 1920), "explode": 1.0, "floor": False},
    "cutaway": {"dir": (0.35, -1.0, 0.45), "fill": 1.1, "res": (1600, 1600), "cutaway": True},
}


def build(D, explode=0.0):
    s3d.facets(128)
    z = levels(D)
    basket = basket_part(D, z)
    gasket = gasket_part(D, z)
    back, magnet, top = motor(D, z)
    coil = voice_coil(D, z)
    spider = spider_part(D, z)
    cone = cone_part(D, z)
    surround = surround_part(D, z)
    cap = dust_cap(D, z)
    terms = terminals(D, z)

    base = s3d.local(basket)
    for part in (gasket, back, magnet, top, coil, spider, cone, surround, cap):
        travel = EXPLODE[part.name]
        s3d.joint(f"explode_{part.name}", part, base, kind="prismatic", axis="+Z",
                  range=(min(0, travel), max(0, travel)))
    woofer = s3d.assembly("woofer_6in5", basket, gasket, back, magnet, top, coil, spider, cone,
                          surround, cap, terms, front=s3d.Frame((0, 0, z["front"])))
    if explode:
        for name, travel in EXPLODE.items():
            s3d.pose(woofer, travel * explode, joint=f"explode_{name}")
    return woofer


def levels(D):
    """Heights of the main layers, from the back of the magnet (Z = 0) to the front of the gasket."""
    z = {"back": 0.0}
    z["magnet"] = D.est("back_plate_t")
    z["top_plate"] = z["magnet"] + D.fact("magnet_height")
    z["gap_top"] = z["top_plate"] + D.fact("gap_height")
    z["front"] = D.fact("overall_depth")
    z["flange"] = z["front"] - D.fact("flange_thickness")          # back of the flange
    z["flange_top"] = z["flange"] + D.est("flange_t")               # where the gasket starts
    z["shelf"] = z["gap_top"] + 12                                  # spider shelf in the basket
    z["neck"] = D.est("cone_neck_z")
    z["rim"] = z["flange_top"] - 1.5                                # cone rim, just under the flange top
    return z


def _offset(line, t):
    """Shift a polyline (r, z) by t along its left-hand normal; returns the shifted points."""
    out = []
    for i, (r, zz) in enumerate(line):
        a = line[max(i - 1, 0)]
        b = line[min(i + 1, len(line) - 1)]
        dr, dz = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dr, dz) or 1.0
        out.append((r - dz / n * t, zz + dr / n * t))
    return out


def basket_part(D, z):
    """Stamped steel basket: motor seat, spider shelf, legs with windows, flange with holes."""
    t = D.est("basket_t")
    r_out = D.fact("outer_diameter") / 2
    r_cut = D.fact("cutout_diameter") / 2 - 0.9          # stays inside the baffle hole
    r_seat_in = D.est("top_plate_id") / 2 + 1
    r_magnet = D.fact("magnet_diameter") / 2
    r_spider = D.est("spider_od") / 2
    back = [(r_seat_in, z["gap_top"]), (r_magnet, z["gap_top"]), (r_magnet + 6, z["shelf"]),
            (r_spider + 3, z["shelf"]), (r_cut, z["flange"] - 1.5), (r_cut, z["flange"]),
            (r_out, z["flange"])]
    front = _offset(back, t)
    front[-1] = (r_out, z["flange"] + D.est("flange_t"))
    outline = back + list(reversed(front))
    basket = s3d.revolve("basket_shell", outline)
    # Windows between the legs: wedges cut out of the sloped wall above the shelf.
    n = int(D.est("spoke_count"))
    leg = COSMETIC["leg_width_deg"]
    win = 360 / n - leg
    tools = []
    for k in range(n):
        prof = [(r_spider - 2, z["shelf"] + 3.0), (r_out + 5, z["shelf"] + 3.0),
                (r_out + 5, z["flange"] - 4.0), (r_spider - 2, z["flange"] - 4.0)]
        w = s3d.revolve(f"window_{k}", prof, angle=win)
        tools.append(s3d.at(w, rz=k * 360 / n + leg / 2))
    s3d.cut(basket, *tools)
    # Round vents in the sloped collar, one under each window (cools the coil; seen in the photo).
    r_v, z_v = r_magnet + 12, (z["gap_top"] + z["shelf"]) / 2  # start outside, drill inwards
    vents = []
    for k in range(n):
        a = k * 360 / n + 180 / n
        vents.append(s3d.local(basket, x=r_v * math.cos(math.radians(a)), y=r_v * math.sin(math.radians(a)),
                               z=z_v, ry=90, rz=a))
    s3d.hole(basket, COSMETIC["vent_d"], on=vents, depth=18)
    s3d.hole(basket, D.fact("bolt_hole_d"),
             on=s3d.ring(int(D.fact("bolt_holes")), D.fact("bolt_circle") / 2, start=45))
    s3d.material(basket, "painted_metal", color="#1d1e20", roughness=0.45)
    return s3d.group("basket", basket)


def gasket_part(D, z):
    """Foam gasket on the front of the flange; clamps the surround's outer lip."""
    r_out = D.fact("outer_diameter") / 2
    r_in = D.est("surround_clamp_d") / 2 + 1.5
    h = D.fact("flange_thickness") - D.est("flange_t")
    g = s3d.at(s3d.tube("gasket_ring", 2 * r_out, 2 * r_in, h), z=z["flange_top"])
    s3d.hole(g, D.fact("bolt_hole_d"), on=s3d.ring(int(D.fact("bolt_holes")), D.fact("bolt_circle") / 2, start=45))
    s3d.material(g, "rubber", color="#2b2c2e", roughness=0.9)
    return s3d.group("gasket", g)


def motor(D, z):
    """Ferrite motor: back plate with a vented pole, ring magnet, top plate (gap = top plate)."""
    r_m = D.fact("magnet_diameter") / 2
    r_pole = D.est("pole_d") / 2
    r_vent = D.est("pole_vent_d") / 2
    e = COSMETIC["edge"]
    outline = [(r_vent, z["back"]), (r_m - e, z["back"]), (r_m, z["back"] + e), (r_m, z["magnet"]),
               (r_pole, z["magnet"]), (r_pole, z["gap_top"] - e), (r_pole - e, z["gap_top"]),
               (r_vent, z["gap_top"])]
    back = s3d.revolve("back_plate_steel", outline)
    magnet = s3d.at(s3d.tube("magnet_ring", 2 * r_m, D.est("magnet_id"), D.fact("magnet_height")), z=z["magnet"])
    top = s3d.at(s3d.tube("top_plate_ring", 2 * r_m, D.est("top_plate_id"), D.fact("gap_height")), z=z["top_plate"])
    s3d.chamfer(top, e, edges="all")
    s3d.material([back, top], "brushed_steel", color="#a9adb3", roughness=0.35)
    s3d.material(magnet, "plastic", color="#3a3b3d", roughness=0.8)  # ferrite: dark grey ceramic
    return s3d.group("back_plate", back), s3d.group("magnet", magnet), s3d.group("top_plate", top)


def voice_coil(D, z):
    """Copper winding centred in the gap (overhung: Xmax = (winding - gap) / 2) on a paper former."""
    d = D.fact("coil_diameter")
    h = D.fact("winding_length")
    assert abs((h - D.fact("gap_height")) / 2 - D.fact("xmax")) < 0.5  # overhang matches the stated Xmax
    mid = (z["top_plate"] + z["gap_top"]) / 2
    z0 = mid - h / 2
    winding = s3d.at(s3d.tube("coil_winding", d, d - 0.8, h), z=z0)
    ft = COSMETIC["former_t"]
    former = s3d.at(s3d.tube("coil_former", d - 0.8, d - 0.8 - 2 * ft, z["neck"] + 1 - z0), z=z0)
    s3d.material(winding, "copper", color="#c4703a", roughness=0.3)
    s3d.material(former, "plastic", color="#d9c48f", roughness=0.8)
    return s3d.group("voice_coil", winding, former)


def spider_part(D, z):
    """Corrugated fabric disc that centres the coil; its outer edge sits on the basket shelf."""
    r_in = D.fact("coil_diameter") / 2 - 0.4
    r_out = D.est("spider_od") / 2
    t = COSMETIC["spider_t"]
    base = z["shelf"] + D.est("basket_t") + 0.05
    amp, rolls = 1.3, COSMETIC["spider_rolls"]
    r0, r1 = r_in + 3, r_out - 3
    line = [(r_in, base + 1.2)]
    steps = 24 * rolls
    for i in range(steps + 1):
        r = r0 + (r1 - r0) * i / steps
        line.append((r, base + 1.2 + amp * math.sin(2 * math.pi * rolls * i / steps)))
    line.append((r_out, base + 1.2))
    line = [(r, zz - 1.2 * (r - r0) / (r_out - r0) if r > r0 else zz) for r, zz in line]  # outer edge on the shelf
    outline = line + [(r, zz + t) for r, zz in reversed(line)]  # straight-up offset never crosses itself
    spider = s3d.revolve("spider_disc", outline)
    s3d.material(spider, "foam", color="#c9a96a", roughness=0.95)
    return s3d.group("spider", spider)


def cone_diameter(D):
    """Cone size from the stated piston diameter: piston = cone + 2 x (surround width / 3).

    The sheet stores the result as the derived fact cone_diameter; this re-derives it and
    stops the build if the two disagree, so the sheet and the model cannot drift apart.
    """
    clamp, piston = D.est("surround_clamp_d"), D.fact("piston_diameter")
    w = 1.5 * (clamp - piston) / 2
    d = clamp - 2 * w
    assert abs(d - D.fact("cone_diameter")) < 0.05, (d, D.fact("cone_diameter"))
    return d


def cone_z(D, z, r):
    """Height of the cone's back face at radius r: a slightly curved (flared) cone."""
    r0 = D.fact("coil_diameter") / 2
    r1 = cone_diameter(D) / 2
    u = min(max((r - r0) / (r1 - r0), 0.0), 1.0)
    return z["neck"] + (z["rim"] - z["neck"]) * u ** 0.8


def cone_part(D, z):
    """Paper and Kevlar cone (fact materials) from the coil former to the surround."""
    r0 = D.fact("coil_diameter") / 2 - 0.4
    r1 = cone_diameter(D) / 2
    t = COSMETIC["cone_t"]
    line = [(r0 + (r1 - r0) * i / 40, 0) for i in range(41)]
    line = [(r, cone_z(D, z, r)) for r, _ in line]
    outline = line + [(r, zz + t) for r, zz in reversed(line)]
    cone = s3d.revolve("cone_paper", outline)
    s3d.material(cone, "plastic", color="#2a2b2d", roughness=0.85)
    return s3d.group("cone", cone)


def surround_part(D, z):
    """Rubber half-roll from the cone edge to a flat lip under the gasket."""
    r_in = D.fact("cone_diameter") / 2 - 1.5            # glued over the cone edge
    r_lip = D.est("surround_clamp_d") / 2
    a = (r_lip - r_in) / 2
    rc = r_in + a
    zb0, zb1 = z["rim"] + COSMETIC["cone_t"], z["flange_top"]
    hroll = COSMETIC["surround_roll_h"]
    line = [(r_in, zb0)]
    for i in range(1, 48):
        th = math.pi * i / 48
        base = zb0 + (zb1 - zb0) * i / 48
        line.append((rc - a * math.cos(th), base + hroll * math.sin(th)))
    line += [(r_lip, zb1), (r_lip + 1.5, zb1)]
    t = COSMETIC["surround_t"]
    outline = line + list(reversed([(r, zz - t) for r, zz in line]))
    sur = s3d.revolve("surround_rubber", outline)
    s3d.material(sur, "rubber", color="#18191a", roughness=0.7)
    return s3d.group("surround", sur)


def dust_cap(D, z):
    """Paper dust cap over the coil (fact materials)."""
    d = D.est("dust_cap_d")
    base = cone_z(D, z, d / 2) + COSMETIC["cone_t"] - 0.3
    cap = s3d.at(s3d.shell(s3d.dome("dust_cap_dome", d, d * 0.2), 0.5, open="-Z"), z=base)
    s3d.material(cap, "plastic", color="#202123", roughness=0.6)
    return s3d.group("dust_cap", cap)


def terminals(D, z):
    """Push terminals on one basket leg, just under the flange, inside the cut-out."""
    zc = z["flange"] - 9
    block = s3d.at(s3d.box("terminal_block", 2.4, 14, 7), x=D.fact("cutout_diameter") / 2 - 2.6, z=zc)
    tabs = [s3d.at(s3d.box(f"terminal_tab_{i}", 0.5, 3, 6), x=D.fact("cutout_diameter") / 2 - 3.2,
                   y=s, z=zc - 5) for i, s in enumerate((-4, 4))]
    s3d.material(block, "plastic", color="#7a1f1f", roughness=0.5)
    s3d.material(tabs, "brass", color="#d8b45a")
    return s3d.group("terminals", block, *tabs)
