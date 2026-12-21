"""One table for lesson 01 (Phase 9 by hand): writes shotplan.json, script.en.json, script.es.json.
Run: python lesson01_table.py <lesson dir>"""
import json
import sys
from pathlib import Path

L = Path(sys.argv[1])

# id, act, claims, EN, ES, labels EN, labels ES, sfx
SEGS = [
 ("s01", "hook", ["c2"], "Air doesn't fly to your ear. It wiggles in place.",
  "El aire no vuela hasta tu oído. Solo vibra en su lugar.", ["one bit of air"], ["una porción de aire"], None),
 ("s02", "hook", ["c1"], "That tiny wiggle carries almost every sound you hear.",
  "Y aun así, esa pequeña vibración transporta casi todos los sonidos que oyes.", ["speaker", "ear"], ["altavoz", "oído"], None),
 ("s03", "hook", [], "Here it is in slow motion, from a speaker to your ear.",
  "Aquí lo ves en cámara muy lenta, de un altavoz hasta tu oído.", ["slowed way down"], ["cámara lenta"], None),
 ("s03b", "hook", ["c13"], "Most sounds start with something vibrating: a string, your vocal folds, a drum skin.",
  "La mayoría de los sonidos empiezan con algo que vibra: una cuerda, tus cuerdas vocales, el parche de un tambor.", [], [], None),
 ("s04", "source", ["c3"], "A speaker has a cone that moves forward and back, many times a second.",
  "Un altavoz tiene un cono que se mueve hacia adelante y hacia atrás, muchas veces por segundo.", ["cone"], ["cono"],
  {"tag": "whoosh", "at": "start"}),
 ("s05", "source", ["c4"], "When the cone pushes forward, it squeezes the air right in front of it.",
  "Cuando el cono empuja hacia adelante, aprieta el aire que tiene justo enfrente.", ["push"], ["empuja"], None),
 ("s06", "source", ["c4"], "The bits of air crowd together. That crowded patch is a compression.",
  "El aire se amontona. Esa zona apretada se llama compresión.", ["compression"], ["compresión"], {"tag": "pop", "at": "end"}),
 ("s07", "source", ["c5"], "When the cone pulls back, it leaves extra room, and the air spreads out.",
  "Cuando el cono retrocede, deja más espacio y el aire se expande.", ["pull back"], ["retrocede"], None),
 ("s08", "source", ["c5"], "That thinner patch is called a rarefaction.",
  "Esa zona menos densa se llama rarefacción.", ["rarefaction"], ["rarefacción"], None),
 ("s09", "travel", ["c6"], "A compression does not stay at the cone. Each crowded layer pushes the next one.",
  "La compresión no se queda en el cono. Cada capa apretada empuja a la siguiente.", [], [], {"tag": "whoosh", "at": "start"}),
 ("s10", "travel", ["c6"], "Layer by layer, the squeeze moves forward through the air.",
  "Capa por capa, el apretón avanza por el aire.", ["squeeze travels"], ["viaja el apretón"], None),
 ("s11", "travel", ["c6"], "The cone keeps moving, so it sends a steady train of compressions and rarefactions.",
  "El cono sigue moviéndose y manda un tren constante de compresiones y rarefacciones.",
  ["compression", "rarefaction"], ["compresión", "rarefacción"], None),
 ("s11b", "travel", ["c6"], "Here is what a steady train like that sounds like.",
  "Así suena un tren constante como ese.", [], [],
  None, {"source": {"type": "osc", "wave": "sine", "freq": 220, "dur": 3},
         "envelope": {"a": 0.05, "d": 0.1, "s": 0.9, "r": 0.4}}),
 ("s12", "stays", ["c2"], "Now follow one bit of air: the orange dot.",
  "Ahora sigue una porción de aire: el punto naranja.", ["resting spot"], ["punto de reposo"],
  {"tag": "whoosh", "at": "start"}),
 ("s13", "stays", ["c2"], "A compression nudges it forward. A rarefaction lets it slide back.",
  "Una compresión lo empuja hacia adelante. Una rarefacción lo deja regresar.", [], [], None),
 ("s14", "stays", ["c2"], "It keeps swinging around the same resting spot. It never makes the trip to your ear.",
  "Sigue oscilando alrededor del mismo punto. Nunca hace el viaje hasta tu oído.", [], [], None),
 ("s14b", "stays", ["c2"], "Even at a loud concert, the wave doesn't carry the stage's air to you.",
  "Hasta en un concierto a todo volumen, la onda no trae hasta ti el aire del escenario.", [], [], None),
 ("s15", "stays", ["c2", "c6"], "What travels is the pattern of squeezes and spreads.",
  "Lo que viaja es el patrón de apretones y expansiones.",
  ["pattern travels", "air stays"], ["viaja el patrón", "el aire se queda"], None),
 ("s16", "direction", ["c7"], "Notice the direction. The air moves back and forth along the line the wave travels.",
  "Fíjate en la dirección. El aire va y viene sobre la misma línea por donde viaja la onda.",
  ["wave travels", "air moves"], ["la onda viaja", "el aire se mueve"], {"tag": "whoosh", "at": "start"}),
 ("s17", "direction", ["c7"], "That makes sound in air a longitudinal wave.",
  "Por eso, el sonido en el aire es una onda longitudinal.", ["longitudinal"], ["longitudinal"], {"tag": "impact", "at": "end"}),
 ("s18", "direction", ["c8"], "On a rope, the rope moves up and down while the wave runs sideways.",
  "En una soga, la soga sube y baja mientras la onda avanza a lo largo de ella.", ["rope"], ["soga"], None),
 ("s19", "direction", ["c8"], "That is a transverse wave. Sound in air does not move like the rope.",
  "Esa es una onda transversal. El sonido en el aire no se mueve como la soga.", ["transverse"], ["transversal"], None),
 ("s19b", "direction", ["c12"], "Why? Air can't pull sideways on its neighbors. It can only be squeezed and spread.",
  "¿Por qué? El aire no puede tirar de lado de sus vecinos. Solo se puede apretar y expandir.", [], [], None),
 ("s20", "graph", ["c9"], "So how do we draw sound? Put a pressure sensor in the air, like a microphone.",
  "¿Entonces cómo dibujamos el sonido? Pon un sensor de presión en el aire, como un micrófono.",
  ["microphone"], ["micrófono"], {"tag": "whoosh", "at": "start"}),
 ("s21", "graph", ["c9"], "Each compression raises the pressure a little above normal air pressure.",
  "Cada compresión sube la presión un poco por encima de lo normal.", [], [], None),
 ("s22", "graph", ["c9"], "Each rarefaction drops it a little below normal.",
  "Cada rarefacción la baja un poco por debajo de lo normal.", [], [], None),
 ("s23", "graph", ["c9"], "Draw that pressure over time, and you get the familiar wavy line.",
  "Dibuja esa presión a lo largo del tiempo y obtienes la conocida línea ondulada.", [], [], None),
 ("s24", "graph", ["c9", "c10"], "That graph shows pressure against time, not air moving up and down.",
  "Esa gráfica muestra la presión en función del tiempo, no aire que sube y baja.", [], [], None),
 ("s24b", "graph", ["c9"], "Up on the graph means more squeezed air. Down means more spread out air.",
  "Arriba en la gráfica es aire más apretado. Abajo es aire más expandido.", [], [], None),
 ("s24c", "graph", ["c14"], "A louder sound squeezes harder, so the line swings higher and lower.",
  "Un sonido más fuerte aprieta más, así que la línea sube y baja más.", ["louder"], ["más fuerte"], None),
 ("s25", "ear", ["c11"], "At your ear, the same compressions and rarefactions reach your eardrum.",
  "En tu oído, esas mismas compresiones y rarefacciones llegan a tu tímpano.", ["eardrum"], ["tímpano"],
  {"tag": "whoosh", "at": "start"}),
 ("s26", "ear", ["c11"], "They push it in and out. Tiny bones pass that motion to your inner ear.",
  "Lo empujan hacia adentro y hacia afuera. Tres huesecillos pasan ese movimiento a tu oído interno.", [], [], None),
 ("s26b", "ear", ["c1", "c11"], "There it becomes nerve signals, and your brain hears them as sound.",
  "Ahí se vuelve señales nerviosas, y tu cerebro las oye como sonido.", ["inner ear"], ["oído interno"], None),
 ("s27", "recap", ["c2"], "So sound is not air flying to you.",
  "Así que el sonido no es aire que vuela hacia ti.", [], [], {"tag": "whoosh", "at": "start"}),
 ("s28", "recap", ["c1", "c2"], "It is a pressure pattern passing through air that stays in place.",
  "Es un patrón de presión que pasa por un aire que se queda en su lugar.", ["pressure pattern"], ["patrón de presión"], None),
 ("s29", "next", [], "Next: how fast that pattern repeats, and why that mainly sets the pitch.",
  "En el siguiente: qué tan rápido se repite ese patrón, y por qué define sobre todo la altura.", [], [], None),
]

CLAIMS = {
 "c1": "Sound reaches a listener as a pressure wave travelling through the air.",
 "c2": "The air does not travel to the listener; each small parcel of air swings about its resting spot.",
 "c3": "A loudspeaker cone moves forward and back many times a second.",
 "c4": "When the cone moves forward it squeezes the air in front of it: a compression (higher density and pressure).",
 "c5": "When the cone moves back the air spreads out: a rarefaction (lower density and pressure).",
 "c6": "Compressions and rarefactions travel away from the source, each layer of air pushing the next.",
 "c7": "Sound in air is a longitudinal wave: the air moves back and forth along the direction the wave travels.",
 "c8": "On a rope the wave is transverse: the rope moves perpendicular to the direction the wave travels.",
 "c9": "A pressure sensor (microphone) records pressure above and below normal air pressure; plotted against time it gives the familiar wave graph.",
 "c10": "A sound wave graph shows pressure against time, not air moving up and down.",
 "c14": "A louder sound has larger pressure swings above and below normal air pressure (larger amplitude).",
 "c12": "Air (a gas) does not resist sideways shear, so sound travels through it only as a longitudinal (compression) wave.",
 "c13": "Most sounds start with something vibrating, such as a string, the vocal folds or a drum skin, which pushes on the air.",
 "c11": "At the ear, compressions and rarefactions push the eardrum in and out, the middle-ear bones pass the motion to the inner ear, which turns it into nerve signals the brain hears as sound.",
}

# shots: (id, segments (first, last), span within (first frac, last frac) -> we use whole segments,
#   camera from, to, look_from, look_to, lens, move, wave, extras, labels [(seg, idx, anchor, colour)])
# world: x along the air column (cone face x=-3.0, column to 4.4, ear canal 4.5..5.4), z up, camera at -y.
SHOTS = [
 ("A", "s01", "s01", (0.55, -1.9, 0.30), (0.45, -1.55, 0.22), (0.4, -0.6, 0.0), (0.4, -0.6, 0.0), 42, "push_in",
  {"clock": "run", "speed": 1.0, "front": "full"}, {"tracer": True, "rest": False},
  [("s01", 0, "tracer_up", "tracer")]),
 ("B", "s02", "s02", (0.7, -10.5, 2.4), (0.7, -9.6, 2.0), (0.7, 0.0, 0.1), (0.7, 0.0, 0.1), 26, "push_in",
  {"clock": "run", "speed": 1.0, "front": "full"}, {"tracer": True},
  [("s02", 0, "speaker_top", "label_text"), ("s02", 1, "ear_top", "label_text")]),
 ("C", "s03", "s03b", (-3.6, -6.2, 1.6), (3.4, -6.2, 1.6), (-2.2, 0.0, 0.0), (4.6, 0.0, 0.0), 30, "truck_right",
  {"clock": "run", "speed": 1.0, "front": "full"}, {"tracer": True},
  [("s03", 0, "column_top_mid", "label_text")]),
 ("D", "s04", "s04", (-1.2, -3.2, 0.9), (-1.6, -2.6, 0.7), (-3.1, 0.0, 0.0), (-3.1, 0.0, 0.0), 34, "push_in",
  {"clock": "restart", "speed": 1.0, "front": "off"}, {"cone_only": True},
  [("s04", 0, "cone_top", "label_text")]),
 ("E", "s05", "s08", (-1.0, -4.6, 0.5), (-0.4, -4.6, 0.5), (-1.7, 0.0, 0.0), (-1.1, 0.0, 0.0), 32, "truck_right",
  {"clock": "restart", "speed": 0.35, "front": "from_cone"}, {},
  [("s05", 0, "cone_front", "label_text"), ("s06", 0, "first_compression", "compression"),
   ("s07", 0, "cone_front", "label_text"), ("s08", 0, "first_rarefaction", "rarefaction")]),
 ("F", "s09", "s10", (-2.6, -5.0, 0.4), (2.6, -5.0, 0.4), (-2.2, 0.0, 0.0), (3.0, 0.0, 0.0), 32, "truck_right",
  {"clock": "restart", "speed": 1.0, "front": "from_cone"}, {},
  [("s10", 0, "front_top", "compression")]),
 ("G", "s11", "s11b", (0.6, -7.0, 4.8), (0.6, -7.8, 4.2), (0.6, 0.0, 0.0), (0.6, 0.0, 0.0), 28, "pull_out",
  {"clock": "run", "speed": 1.0, "front": "full"}, {},
  [("s11", 0, "comp_band", "compression"), ("s11", 1, "rare_band", "rarefaction")]),
 ("H", "s12", "s14", (0.4, -2.6, 0.45), (0.4, -2.2, 0.35), (0.4, -0.6, 0.0), (0.4, -0.6, 0.0), 36, "push_in",
  {"clock": "run", "speed": 0.5, "front": "full"}, {"tracer": True, "rest": True, "dim": True},
  [("s12", 0, "rest_top", "tracer")]),
 ("I", "s14b", "s15", (0.4, -5.2, 1.0), (0.4, -6.0, 1.2), (0.9, 0.0, 0.0), (0.9, 0.0, 0.0), 30, "pull_out",
  {"clock": "run", "speed": 0.7, "front": "full"}, {"tracer": True, "rest": True, "dim": True},
  [("s15", 0, "front_top_right", "compression"), ("s15", 1, "tracer_down", "tracer")]),
 ("J", "s16", "s17", (0.6, -0.4, 6.5), (0.6, -0.3, 5.6), (0.6, 0.0, 0.0), (0.6, 0.0, 0.0), 30, "crane_down",
  {"clock": "run", "speed": 0.7, "front": "full"}, {"tracer": True, "arrows": True},
  [("s16", 0, "arrow_wave", "label_text"), ("s16", 1, "arrow_air", "tracer"), ("s17", 0, "column_top_mid_far", "label_text")]),
 ("K", "s18", "s19b", (0.6, -7.6, 1.1), (0.6, -7.0, 1.1), (0.6, 0.0, 0.7), (0.6, 0.0, 0.7), 30, "push_in",
  {"clock": "run", "speed": 0.7, "front": "full"}, {"rope": True},
  [("s18", 0, "rope_top", "rope"), ("s19", 0, "rope_top", "rope")]),
 ("L", "s20", "s20", (3.4, -2.8, 0.6), (2.9, -2.4, 0.5), (2.4, -0.8, 0.0), (2.4, -0.8, 0.0), 34, "push_in",
  {"clock": "run", "speed": 0.5, "front": "full"}, {"sensor": True},
  [("s20", 0, "sensor_top", "label_text")]),
 ("M", "s21", "s22", (0.2, -6.4, 0.9), (0.8, -6.4, 0.9), (1.4, 0.0, 0.95), (2.0, 0.0, 0.95), 30, "truck_right",
  {"clock": "run", "speed": 0.5, "front": "full"}, {"sensor": True, "graph": True},
  []),
 ("M2", "s23", "s24b", (1.0, -7.4, 1.3), (1.0, -6.8, 1.1), (1.7, 0.0, 1.0), (1.7, 0.0, 0.95), 30, "push_in",
  {"clock": "run", "speed": 0.5, "front": "full"}, {"sensor": True, "graph": True},
  []),
 ("M3", "s24c", "s24c", (1.0, -6.8, 1.1), (1.0, -7.6, 1.4), (1.7, 0.0, 0.95), (1.7, 0.0, 1.0), 30, "pull_out",
  {"clock": "run", "speed": 0.5, "front": "full", "amp_scale": 1.6}, {"sensor": True, "graph": True},
  [("s24c", 0, "column_low_right", "compression")]),
 ("N", "s25", "s26", (4.7, -4.2, 0.9), (4.9, -3.4, 0.6), (5.0, 0.0, 0.1), (5.1, 0.0, 0.05), 32, "push_in",
  {"clock": "run", "speed": 0.6, "front": "full"}, {"ear_cut": True},
  [("s25", 0, "eardrum_top", "label_text")]),
 ("Q", "s26b", "s26b", (5.0, -3.6, 1.0), (5.5, -2.7, 0.7), (6.0, 0.0, 0.0), (6.05, 0.0, 0.0), 34, "push_in",
  {"clock": "run", "speed": 0.6, "front": "full"}, {"ear_cut": True, "nerve": True},
  [("s26b", 0, "inner_ear_top", "label_text")]),
 ("O", "s27", "s27", (0.4, -1.9, 0.3), (0.45, -2.6, 0.45), (0.4, -0.6, 0.0), (0.4, -0.6, 0.0), 40, "pull_out",
  {"clock": "run", "speed": 0.7, "front": "full"}, {"tracer": True, "rest": True},
  []),
 ("P", "s28", "s29", (0.7, -8.6, 1.8), (0.7, -11.0, 2.6), (0.7, 0.0, 0.1), (0.7, 0.0, 0.1), 26, "pull_out",
  {"clock": "run", "speed": 1.0, "front": "full"}, {"tracer": True},
  [("s28", 0, "column_top_mid", "label_text")]),
]

RENAME = {s[0]: f"s{k + 1:02d}" for k, s in enumerate(SEGS)}
SEGS = [(RENAME[s[0]],) + tuple(s[1:]) for s in SEGS]
SHOTS = [(sh[0], RENAME[sh[1]], RENAME[sh[2]]) + tuple(sh[3:-1]) + ([(RENAME[a], b, c, d) for a, b, c, d in sh[-1]],)
         for sh in SHOTS]
order = [s[0] for s in SEGS]
EN_MAX, ES_MAX = 16, 20
plan = {
 "_doc": ("Phase 9.1 shot plan (plan/roadmap-v3.md), written by hand on 2026-12-20 for Topic 1 lesson 01. It sits "
          "between the script and the render: claims and caps per segment, the exact labels, and the shots "
          "air_blender.py renders (one camera move per shot, hard cuts). Positions are metres in the scene of "
          "air_blender.py: x along the air column (cone face at x = -3.0, ear canal from 4.5), z up, the camera on -y. "
          "Labels are per language (labels_en, labels_es); both videos share the shots and the continuity bible."),
 "lesson": "01-sound-is-a-pressure-wave",
 "languages": ["en", "es"],
 "target_s": 190, "max_total_s": 225, "max_words": {"en": EN_MAX, "es": ES_MAX},
 "claims": CLAIMS,
 "segments": [{"id": i, "act": act, "claims": cl, "must_say_en": en, "labels_en": le, "labels_es": ls,
               "max_words": {"en": EN_MAX, "es": ES_MAX}} for i, act, cl, en, es, le, ls, sfx, *_ in SEGS],
 "shots": [],
}
for sid, a, b, cf, ct, lf, lt, lens, move, wave, extra, labs in SHOTS:
    plan["shots"].append({"id": sid, "segments": [a, b], "lens_mm": lens, "move": move,
                          "camera": {"from": cf, "to": ct, "look_from": lf, "look_to": lt},
                          "wave": wave, "show": extra,
                          "labels": [{"slot": [s, k], "anchor": an, "colour": col} for s, k, an, col in labs]})
# every segment is covered by exactly one shot, in order
cov = []
for sh in plan["shots"]:
    i, j = order.index(sh["segments"][0]), order.index(sh["segments"][1])
    cov += order[i:j + 1]
assert cov == order, cov

def script(lang):
    segs = []
    for i, act, cl, en, es, le, ls, sfx, *demo in SEGS:
        s = {"id": i, "kind": "intro" if act == "hook" else "recap" if act in ("recap", "next") else "teach",
             "narration": en if lang == "en" else es, "on_screen": le if lang == "en" else ls,
             "visual": {"type": "diagram", "nodes": ["Speaker", "Air", "Ear"] if lang == "en" else ["Altavoz", "Aire", "Oído"]},
             "shot": next(sh["id"] for sh in plan["shots"]
                          if order.index(sh["segments"][0]) <= order.index(i) <= order.index(sh["segments"][1]))}
        if sfx:
            s["sfx"] = sfx
        if demo:
            s["demo"] = demo[0]
            s["visual"] = {"type": "scope"}
        segs.append(s)
    en_ = lang == "en"
    return {
     "version": "1.0", "project": "01-sound-is-a-pressure-wave",
     "title": "Sound Is a Pressure Wave" if en_ else "El sonido es una onda de presión",
     "language": lang,
     "audience": "Curious beginners in music and music production, teens and adults" if en_ else
                 "Principiantes curiosos de la música y la producción musical, adolescentes y adultos",
     "objectives": ["Air doesn't fly to your ear; it wiggles in place while a pressure wave travels."] if en_ else
                   ["El aire no viaja hasta tu oído: vibra en su lugar mientras viaja una onda de presión."],
     "segments": segs,
     "ui": {"title": "Sound Is a Pressure Wave" if en_ else "El sonido es una onda de presión"},
     "packaging": {
      "title": "Does Air Travel to Your Ear When You Hear Sound?" if en_ else "¿El aire viaja hasta tu oído cuando escuchas?",
      "description": ("Sound is a pressure wave: the air only swings around its resting spot while compressions and "
                      "rarefactions travel from the speaker to your eardrum. Longitudinal vs transverse, and what a "
                      "sound wave graph really shows.") if en_ else
                     ("El sonido es una onda de presión: el aire solo oscila alrededor de su punto de reposo mientras "
                      "las compresiones y rarefacciones viajan del altavoz a tu tímpano. Onda longitudinal frente a "
                      "transversal, y qué muestra de verdad la gráfica de una onda."),
      "hashtags": ["#soundwaves", "#howsoundworks", "#musicproduction"] if en_ else ["#ondasdesonido", "#acustica", "#produccionmusical"],
      "thumbnail_text": "Air Stays Put" if en_ else "El aire no viaja"},
     "sources": ["https://www.acs.psu.edu/drussell/Demos/waves/wavemotion.html",
                 "http://hyperphysics.phy-astr.gsu.edu/hbase/Sound/tralon.html",
                 "http://hyperphysics.phy-astr.gsu.edu/hbase/Sound/sound.html",
                 "http://hyperphysics.phy-astr.gsu.edu/hbase/Sound/ear.html"],
     "hooks": ["Does air actually fly to your ear?"] if en_ else ["¿El aire de verdad vuela hasta tu oído?"],
     "written_by": "Claude Code (director, Phase 9 by hand)",
     "phase9": {"shotplan": "shotplan.json", "continuity": "../../continuity.json",
                "director_edit": {"by": "Claude Code", "date": "2026-12-20",
                                  "why": "owner asked to redo lesson 01 from scratch with Phase 9; narration written "
                                         "to the shot plan's claims and caps, then checked by the pipeline's rules "
                                         "and its reviewer"}},
    }

L.mkdir(parents=True, exist_ok=True)
(L / "shotplan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
for lang in ("en", "es"):
    (L / f"script.{lang}.json").write_text(json.dumps(script(lang), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
for lang, mx in (("en", EN_MAX), ("es", ES_MAX)):
    k = 3 if lang == "en" else 4
    words = [len(s[k].split()) for s in SEGS]
    over = [(s[0], n) for s, n in zip(SEGS, words) if n > mx]
    print(lang, "words", sum(words), "over cap:", over)
