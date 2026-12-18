"""__OBJECT__, built from its reference sheet (refsheet.json).

Rules (see GUIDE.md): every size comes from D.fact(...) or D.est(...); millimetres; Z up;
each part is a group named exactly as in the sheet's "parts"; every part except the base
hangs on the base by a prismatic explode_<part> joint. No logos or printed text.
"""
import sand3d as s3d

COSMETIC = {"edge": 0.5}          # tiny sizes no source needs to give (bevels, film thickness)
EXPLODE = {}                      # part name -> mm it slides along Z when exploded
LABELS = {"body": "Body"}         # part name -> label shown in videos

VIEWS = {
    "hero": {"dir": (0.55, -1.0, 0.42), "fill": 1.25, "res": (1600, 1600)},
    # "side": {"dir": (0, -1, 0), "ortho": True, "res": (700, 1600), "match_image": "<image id>",
    #          "background": (0.92, 0.92, 0.92), "floor": False},
    # "exploded": {"dir": (0.6, -1.0, 0.2), "res": (1080, 1920), "explode": 1.0, "floor": False},
    # "cutaway": {"dir": (0.35, -1.0, 0.5), "res": (1600, 1600), "cutaway": True},
}


def build(D, explode=0.0):
    s3d.facets(96)
    L = D.fact("overall_length")
    body = s3d.cylinder("body_shell", L * 0.3, L)
    s3d.material(body, "painted_metal", color="#2e3033")
    body = s3d.group("body", body)
    parts = ()                    # the other part groups
    base = s3d.local(body)
    for part in parts:
        travel = EXPLODE[part.name]
        s3d.joint(f"explode_{part.name}", part, base, kind="prismatic", axis="+Z",
                  range=(min(0, travel), max(0, travel)))
    obj = s3d.assembly("__OBJECT__", body, *parts)
    if explode:
        for name, travel in EXPLODE.items():
            s3d.pose(obj, travel * explode, joint=f"explode_{name}")
    return obj
