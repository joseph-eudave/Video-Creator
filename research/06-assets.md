# 06 — ASSETS: free and CC libraries with programmatic access

**Topic:** 06 · **Run date:** 2026-12-05 · **Owner of slots:** ASSETS (primary), plus the MUSIC bed fallback named in `03-daw.md`.
**Brief compliance flag (one line, per §1):** nothing here contradicts `00-brief.md`; where I extend it, it is the *licence matrix* (four CC classes the brief's §7 table folds together) and a `provenance.json` schema the brief names but does not specify (§8 row 6). Both are additions, not corrections.

---

## What this stage has to do

ASSETS turns a script's search terms into files on disk that a monetised YouTube + Shorts/Reels/TikTok video may legally contain, each carrying a machine-readable reason why. It is not a downloader. It is a **licence-evidence machine with a downloader attached**: the stage's real output is `provenance.json` per asset plus a project-level `credits.json`, and its real failure mode is a video that ships with a CC BY still and no credit line — which is a licence breach that no amount of editing skill repairs.

Three consequences drive every choice below.

1. **The licence is per item, not per site.** Every one of these libraries hosts mixed licences. Pixabay's Content License coexists with trademarked content inside its own files; Wikimedia Commons is a *host*, not a licence; ccMixter's site text is CC BY-NC while individual tracks are BY. A source is therefore never "cleared" — an *item* is, and the item's licence must be captured at download time or it is lost.
2. **"Free" and "commercial" are different axes.** The brief's §7 test governs. BBC Sound Effects is free and non-commercial. Jamendo's public API tier is free and non-commercial. YouTube Audio Library is free, commercial-safe *on YouTube only* — and a Shorts cut that also goes to TikTok is a different platform. These are the three traps that will actually bite this channel.
3. **Automation is often contractually restricted even when the licence is open.** Pixabay forbids systematic mass downloads and permanent hotlinking; ZapSplat forbids bots and scrapers outright; Unsplash's API requires hotlinked URLs and a download-tracking ping per use. A bulk crawler is not a neutral engineering choice here — for three of these sources it is a terms breach. The pipeline must therefore be a **curated cache**, filled by human-approved searches and topped up by hand, not a mirror.

VRAM is irrelevant to this stage: nothing here needs a GPU, so every entry is `min_vram_gb = 0`, `t0_fallback = fits`, and CPX behaves identically to T3. That is a genuine finding, not a dodge — and it is why ASSETS is the one slot that makes the CPX path *indistinguishable* from the 5090 path.

---

## The licence matrix (the part the pipeline enforces)

Four verdicts per item, kept separate exactly as the brief demands. A row passes only if the field that governs *this* use passes.

| Class | Obligation for a monetised video | Pipeline action | Seen in |
|---|---|---|---|
| **CC0 / Public Domain Mark / US federal PD** | None. Prove it anyway. | `attribution_required:false`; keep TASL for audit | Poly Haven, ambientCG, Kenney, Met, Smithsonian, NASA (mostly) |
| **CC BY 4.0 / 3.0** | Credit title, author, source, licence (TASL) in the description; on-screen where practical | `attribution_required:true`; block publish until TASL non-empty | Incompetech, many Freesound items, Wikimedia |
| **CC BY-SA 3.0/4.0** | Credit **plus** share-alike on any *adaptation*. Using it unmodified inside a video is normally a collection, not an adaptation — but that is a judgement, recorded per asset | `attribution_required:true` + `sharealike:true` + `adaptation_note` required before publish | ESA (CC BY-SA 3.0 IGO), some Wikimedia |
| **CC BY-NC / NC-SA / NC-ND** | **Fails.** NC excludes "primarily intended for commercial advantage" — monetised social video is that | Hard reject at import; never enters the catalogue | ccMixter site text, many FMA and Freesound items, BBC RemArc |
| **Royalty-free ToS (bespoke)** | Obey that library's own terms per item; they change without notice | Store `licence_url` + `terms_snapshot_sha256` at download | Pexels, Pixabay, Coverr, ZapSplat, Uppbeat |
| **Platform-library-only** | Licensed for use *on that platform*. Not for your export elsewhere | `platform_scope:["youtube"]`; the Shorts/TikTok branch of DELIVER must refuse it | YouTube Audio Library |
| **Proprietary store, editorial-only** | No commercial/promotional use; commentary context only | Reject for tutorials-as-promotion | Sketchfab editorial licences |
| **No licence stated** | Default copyright: all rights reserved | Reject. Log the URL so it is not re-tried | Most "free LUT" packs, "free download" pages |

Two rules the matrix makes mechanical:

- **NC is detected before download, not after.** Every fetcher maps the source's licence string to a closed enum (`CC0`, `PDM`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `CC-BY-NC-*`, `RF-TOS`, `PLATFORM-YOUTUBE`, `PROPRIETARY`, `NONE`). `CC-BY-NC-*` and `NONE` exit non-zero; the asset is never written.
- **The share-alike question is answered in the record, not in someone's head.** `adaptation: "none" | "cut" | "graded" | "composited"` is stored per use. Cutting a CC BY-SA clip into a timeline is an adaptation in nobody's reading of 4.0 §2(a)(1)(B); colour-grading a NASA/ESA plate *is* arguable. Store the call, so the next person can reverse it.

---

## Images

All rows: slot ASSETS; `licence_weights` n/a; `licence_plugin` n/a; `platform` any (HTTP); `min_vram_gb` 0; `tiers` T0,T1,T2,T3,CPX; `t0_fallback` fits.

| Name | Access | Asset licence | Price | Rate limit / constraint | Rel · Maint · Conf |
|---|---|---|---|---|---|
| **Unsplash** (site + API v1) | REST, key instant | Unsplash License: commercial OK, attribution not required, "cannot be **sold** without significant modification", no competing-service compilation | free | API requires **hotlinked** `photo.urls`, a `download_location` ping per use, and attribution of Unsplash + photographer with UTM links | hosted · yes · **VERIFIED** |
| **Pexels** (API v1) | REST, key instant | Pexels License: commercial OK, attribution not required, no selling unaltered, no implying endorsement | free | **200 req/hour, 20,000/month** (headers `X-Ratelimit-*`) | hosted · yes · **VERIFIED** |
| **Pixabay** (API) | REST, key | Content License: commercial OK, no attribution, no standalone resale, no trademark use | free | **100 req/60 s**; responses must be cached **24 h**; **no permanent hotlinking**; "systematic mass downloads are not allowed" | hosted · yes · **VERIFIED** |
| **Openverse** | REST, no key for search | Aggregator: every result carries its own `license` + `license_version`; CC only | free | Anonymous tier throttled hard; OAuth app for real throughput — exact anonymous quota **UNVERIFIED** | hosted · yes · **VERIFIED** (licence fields), UNVERIFIED (quota) |
| **Wikimedia Commons** | MediaWiki Action API | **Per file.** CC0/CC BY/CC BY-SA/PD, plus fair-use files that fail | free | No hard read limit; **serial requests**, descriptive `User-Agent` or IP-block; `maxlag` for bulk | hosted · yes · **VERIFIED** |
| **Smithsonian Open Access** | REST via api.data.gov, **key required** | **CC0** for designated items; "usage conditions apply" items are **non-commercial only** | free | Key via api.data.gov; weekly data refresh | hosted · yes · **VERIFIED** |
| **Met Museum Collection API** | REST, **no key** | **CC0** dataset + PD images; `isPublicDomain` flag per object | free | **80 req/s**; `/v1/search` retires **2026-10-01**, migrate to `/v1.1/search` | 2026-09-04 · yes · **VERIFIED** |
| **Rijksmuseum** (data.rijksmuseum.nl) | API + bulk download | Open data; majority of 600k object photos in **public domain** | free | API key required — registration flow **UNVERIFIED** | hosted · yes · **VERIFIED** (data), UNVERIFIED (key flow) |
| **NASA Image & Video Library** | REST `images-api.nasa.gov`, no key | US federal works generally **not copyrighted**; but NASA **insignia/logotype are not PD**, third-party images are marked, identifiable persons need care | free | No published hard limit; be polite | hosted · yes · **VERIFIED** |
| **Library of Congress** | loc.gov JSON API + IIIF | **Per item**; many PD, some restricted | free | No key; documented rate guidance not read on this run — **UNVERIFIED** | hosted · yes · **VERIFIED** (API exists) |
| **Rawpixel** | Site; mixed PD + premium + AI | **Per item** ("View license"); PD subset is genuine PD, premium is subscription | free tier + paid | No public bulk API confirmed — **UNVERIFIED** | hosted · yes · **PROBABLE** |

Note where a cell cannot carry it: **Unsplash is the wrong API for this pipeline.** Its licence is excellent, but its *API terms* require hotlinked URLs and a download ping per use — that is an app-display contract, not a "download 400 plates into a Resolve bin" contract. Take Unsplash assets by hand from the site (the licence permits it) and keep them out of the automated fetcher. Pexels and Pixabay have no such conflict and are the two automated image rails.

**Pixabay's "no systematic mass downloads"** is the sharpest constraint in this table and it is easy to miss: the API is for human-paced search. A nightly job that walks 200 queries × 20 pages is a terms breach even at 100 req/60 s. Design the fetcher as *query-on-demand with a 24 h cache*, not as a crawler.

---

## Video and b-roll

| Name | Access | Asset licence | Price | Constraint | Conf |
|---|---|---|---|---|---|
| **Pexels Video** | `api.pexels.com/v1/videos/search` (the `/videos/` path is deprecated) | Pexels License, commercial OK, no attribution | free | Same 200/h budget as photos — **shared quota** | **VERIFIED** |
| **Pixabay Video** | `/api/videos/` | Content License | free | Same 100/60 s; videos may be embedded but storing locally is recommended | **VERIFIED** |
| **Coverr** | REST API, free Demo tier | Coverr licence: commercial OK including ads and products; **no** resale/redistribution of files; **no AI training**; no credit needed on any plan | free tier + paid | **Free/Demo API tier must credit Coverr + creator**; Pro+ need not; sponsored Shutterstock/iStock clips on the site are **not** covered | **VERIFIED** |
| **Mixkit** | Site | **A separate licence per item type** (stock video free / restricted, music free, SFX free, templates free) | free | Which sub-licence text applies was not retrievable — **UNVERIFIED**; treat as "check per download" | **VERIFIED** (that licences differ), UNVERIFIED (terms) |
| **Videvo** | — | — | — | `videvo.net/terms` returns **404** and the domain now serves **Magnific (Freepik)**; treat as **at-risk/abandoned**, verify before any use | **VERIFIED** (observation) |
| **Mazwai** | Site | Claimed CC BY 3.0 historically | free | Page did not load on this run — **UNVERIFIED**, do not rely | UNVERIFIED |
| **Internet Archive** (incl. Prelinger) | `archive.org/advancedsearch.php`, `internetarchive` py package, `ia` CLI | **Per item.** IA "does not assert any new copyright"; Prelinger items range PD → CC → restricted | free | Must read `licenseurl`/`rights` per item; some items are lending-restricted | **VERIFIED** |
| **NASA** video | images-api + mission galleries | As above | free | Do not use crew faces/insignia in promotional framing | **VERIFIED** |
| **ESA** | ESA Multimedia / Video Archive | **Copyright ESA by default**; **CC BY-SA 3.0 IGO only where expressly stated**, with credit + licence link + "changes were made" note, and adaptations under the same licence | free | Blanket "ESA is free" is **false** — this is the most commonly mis-stated licence in the list | **VERIFIED** |

The b-roll verdict: **Pexels + Pixabay are the automated rails; Coverr is the licence-clean supplement; Internet Archive is the only route to archival/textural footage and must be item-by-item; ESA needs a per-clip licence check before it enters a timeline at all.**

---

## Audio SFX

| Name | Access | Licence | Price | Constraint | Conf |
|---|---|---|---|---|---|
| **Freesound** | API v2, token; **OAuth2 required for original files** | **Per sound**: CC0, CC BY, or **CC BY-NC** | free | **60 req/min, 2,000/day**; previews need no OAuth2, originals do; filter `license:"Creative Commons 0"` in the query | **VERIFIED** |
| **BBC Sound Effects** | Site (16,000 clips) | **BBC copyright. RemArc licence: personal, educational or research only.** Commercial use needs a **separate paid licence** | free (non-comm) | **Fails the brief's §7 test for monetised video.** Keep as a *reference* library, not a source | **VERIFIED** |
| **Pixabay audio** | Same API surface as images | Content License (covers "audio" explicitly) | free | 100/60 s shared | **VERIFIED** |
| **Mixkit SFX** | Site | Separate "Sound Effects Free License" | free | Terms text not retrieved — **UNVERIFIED** | UNVERIFIED |
| **ZapSplat** | Site + account | Free Basic: **commercial/broadcast OK, attribution to ZapSplat required, MP3 only, download caps**; Premium: no attribution, WAV | free tier + paid | **"Automated access (bots, scrapers, scripts) is prohibited"** — no API path, ever; also bans AI-training use | **VERIFIED** |
| **Wikimedia audio** | Commons API | Per file, CC/PD | free | Same etiquette as Commons | **VERIFIED** |
| **Internet Archive** audio | As above | Per item | free | — | **VERIFIED** |

BBC is the row to read twice. It is the best sound-effects library in existence for teaching audio, and it is **unusable in a monetised video without a paid licence**. Because the tutorials are *about* audio, the temptation to reach for it is high; the pipeline should reject `bbc.co.uk` URLs at import with a message naming the paid-licence route, rather than leaving it to memory.

ZapSplat's anti-automation clause is architectural: it means **no ZapSplat adapter**. If its sounds are wanted, a human downloads them and drops them in `assets/sfx/manual/`, and the provenance record is written by the drop-in tool with `source:"zapsplat"`, `attribution:"ZapSplat"`, `tier:"basic"`.

---

## Music beds

The MUSIC slot is owned by `03-daw.md` and `04-local-models.md`. This section covers only the **library fallback**, which is what ASSETS owes.

| Name | Access | Licence | Commercial? | Conf |
|---|---|---|---|---|
| **Incompetech** (Kevin MacLeod) | Site, per-track | **CC BY — credit required**; a paid "Standard License" exists for when attribution is impossible | **Yes**, with credit | **VERIFIED** (credit obligation and paid option), UNVERIFIED (which CC version per track) |
| **Free Music Archive** | Site; **no supported API** | **CC per track** (BY, BY-SA, BY-NC, NC-SA all present) | Sometimes — must filter NC out | **VERIFIED** (CC model, Tribe of Noise ownership), UNVERIFIED (API status) |
| **ccMixter** | Site + dig.ccMixter | Tracks individually CC; **site text and images are CC BY-NC 4.0** | Sometimes; site text is **not** | **VERIFIED** |
| **Jamendo** | API v3.0 | **Public API tier is "Non-Commercial Apps", ≤35,000 req/month**; commercial use needs a separate deal | **No** on the free tier | **VERIFIED** (table heading), PROBABLE (commercial upgrade path) |
| **Pixabay music** | API | Content License | Yes | **VERIFIED** |
| **Uppbeat** | Site; licence per download | Covers **open distribution platforms** (YouTube, TikTok, Instagram) only; live/physical needs another licence; **each download issues a Credit that must accompany every use** | Yes on-platform | **VERIFIED** |
| **YouTube Audio Library** | YouTube Studio only | "Copyright-safe" **on YouTube**; YPP monetisation allowed; **YouTube "can't give legal guidance… issues off the platform"** | **YouTube only** | **VERIFIED** |
| **Uppbeat free-tier limits / pricing** | — | — | — | **UNVERIFIED** (site behind bot-check; tier limits not read) |

Three of these are traps in the same shape: **YouTube Audio Library and Jamendo-free are platform- or purpose-locked**, and **Uppbeat's free tier is a credit-per-use regime**. For a channel that derives 3–5 vertical cuts per video, the safe default is: **Incompetech (CC BY, credit) or the channel's own FL/Ableton beds**, with Uppbeat used only when its Credit flow is wired into DELIVER's description template.

---

## Fonts, icons, 3D, textures, HDRIs

| Name | Type | Licence | Price | Constraint | Conf |
|---|---|---|---|---|---|
| **Google Fonts** | Fonts | Predominantly **OFL-1.1**; a minority **Apache-2.0** | free | Per-family check; OFL obligations below | **VERIFIED** (OFL text), PROBABLE (the OFL/Apache split per family) |
| **Fontshare** (ITF) | Fonts | "Free Font License" — commercial claimed | free | Terms page did not load — **UNVERIFIED**; do not ship until read | UNVERIFIED |
| **Lucide** | Icons | **ISC**; Feather-derived subset **MIT** (named list on the licence page) | free | Keep the notice file; the MIT subset needs Feather's notice | **VERIFIED** |
| **Tabler** | Icons | **MIT**, 6,545 icons, 24×24 / 2 px grid | free | — | **VERIFIED** |
| **Phosphor** | Icons | MIT | free | Not re-read this run | **PROBABLE** |
| **Poly Haven** | HDRI, PBR, models | **CC0** — explicit: commercial, no credit, redistribution allowed | free | Assets CC0 **but the public API has separate API Terms** — read them before scripting | **VERIFIED** |
| **ambientCG** | PBR, HDRI, models | **CC0**, no attribution, "even in commercial circumstances" | free | — | **VERIFIED** |
| **Kenney** | Game/UI assets | **CC0**; don't use the Kenney logo separately | free | — | **VERIFIED** |
| **Quaternius** | Low-poly 3D, rigged | CC0 (widely stated) | free | Homepage did not state the licence — **UNVERIFIED**, confirm per pack | UNVERIFIED |
| **Sketchfab** | 3D | **Per model**: CC0/CC BY filter, or store licences; **editorial licences forbid commercial/promotional use** | free filter + paid store | Download requires an account; a Sketchfab division of Epic Games; store licences are single-seat | **VERIFIED** (licence classes), UNVERIFIED (CC0 filter mechanics) |

**OFL obligations, quoted from the licence itself** ([openfontlicense.org](https://openfontlicense.org/open-font-license-official-text/), read 2026-12-05): fonts "may not be sold by itself"; modified versions "may not use the Reserved Font Name(s)"; and — the clause that matters most for this channel — *"The requirement for fonts to remain under this license does not apply to any document created using the Font Software."* So a video rendered with an OFL font is **not** a derivative of the font. The obligations that survive are: don't redistribute the font files as a product, and don't rename a modified font into its Reserved Font Name.

**LUTs and motion templates.** I found no LUT or template pack whose licence I could verify on this run, so I am not recommending one. Two honest options: (a) Resolve's own bundled LUTs and Fusion templates — covered by the owned Resolve licence, safe for monetised output; (b) LUTs generated in-pipeline as `.cube` files from a fixed colour transform, which carry no third-party licence at all. Third-party "free LUT packs" overwhelmingly state no licence, which the brief's §7 treats as default copyright. **Mixkit's template licence exists as a distinct sub-licence but its text was not retrievable — UNVERIFIED.**

---

## The engineering half

### 1. The provenance sidecar (the stage's actual contract)

One JSON per asset, written in the same transaction as the file, immutable thereafter. `sha256` is of the **bytes as downloaded**, before any transcode, so a re-download dedupes even if the filename changes.

```json
{
  "schema_version": "1.0.0",
  "generated_by": "assets.fetch/0.1.0",
  "asset_id": "pexels:photo:3573351",
  "file": "assets/images/pexels/3573351.jpg",
  "sha256": "9f2c…",
  "phash": "e8c1a3b47d2f0e19",
  "bytes": 4213882,
  "media": {"kind": "image", "w": 3066, "h": 3968, "mime": "image/jpeg"},
  "source": {
    "site": "pexels",
    "api": "v1/photos/3573351",
    "page_url": "https://www.pexels.com/photo/3573351/",
    "author": "Lukas Rodriguez",
    "author_url": "https://www.pexels.com/@lukas-rodriguez-1845331",
    "retrieved_at": "2026-12-05T11:02:13Z"
  },
  "licence": {
    "class": "RF-TOS",
    "spdx": null,
    "name": "Pexels License",
    "url": "https://www.pexels.com/license/",
    "terms_snapshot_sha256": "4b7e…",
    "attribution_required": false,
    "sharealike": false,
    "commercial_ok": true,
    "platform_scope": ["all"],
    "adaptation": "none"
  },
  "attribution": {
    "required": false,
    "tasl": null,
    "on_screen": false
  },
  "verdict": "pass",
  "reject_reason": null
}
```

`tasl` is the exact string that goes into the description: `"Photo by Lukas Rodriguez on Pexels"`, or for CC BY `"\"Title\" by Author, via Source, licensed CC BY 4.0"`. It is generated at import, not at publish, because at publish the author name is usually gone.

### 2. Attribution automation

- **Import-time generation.** Every fetcher writes `tasl` for `attribution_required:true` items. A null TASL on such an item is a schema violation, not a warning.
- **Project roll-up.** `credits.json` is a deterministic fold over every `provenance.json` referenced by `edit/timeline.otio`: dedupe by `asset_id`, sort by site then author, emit `## Credits` markdown + a `credits.srt` for an end-card. Deterministic ordering matters — a credits block that reshuffles per render is a diff you cannot review.
- **The gate.** DELIVER refuses to encode if any asset in the timeline has `verdict != "pass"`, or `attribution_required && !tasl`, or `platform_scope` that excludes the target (this is what stops a YouTube-Audio-Library bed landing in a TikTok cut). Fail closed; a named override writes `override_reason` and a human name into the manifest.
- **Terms snapshots.** Store `terms_snapshot_sha256` of the licence page at download. Licences change (Videvo's disappearance this run is the proof); the snapshot is what lets you argue what you agreed to.

### 3. Keys and quotas

| Source | Key | Quota (verified) | Storage |
|---|---|---|---|
| Pexels | instant, `Authorization` header | 200/h, 20,000/mo | `.env` → `PEXELS_API_KEY` |
| Pixabay | account | 100/60 s, 24 h cache | `.env` → `PIXABAY_API_KEY` |
| Unsplash | app registration; approval for rate rise | not read | `.env` → `UNSPLASH_ACCESS_KEY` |
| Freesound | token + OAuth2 for originals | 60/min, 2,000/day | OAuth2 token cache, refreshed |
| Smithsonian | api.data.gov key | not read | `.env` → `SI_API_KEY` |
| Met | none | 80 req/s | — |
| Wikimedia | none; **User-Agent required** | serial requests | `User-Agent: channel-assets/0.1 (contact)` |
| Openverse | none / OAuth2 | anonymous quota UNVERIFIED | `.env` → `OPENVERSE_CLIENT_ID` |

Keys live in the OS credential store or `.env` excluded from git; a `keys check` subcommand reports which sources are usable before a run rather than failing mid-fetch. Persist remaining quota per source (`quota.json`) so a monthly Pexels budget is not discovered on the 30th.

### 4. Local catalogue and dedup

SQLite, one table `assets`, one `FTS5` table over `title/tags/author`. Dedup is two-stage:

1. **Exact**: `sha256` unique index — catches re-downloads across runs and the same file from two sites.
2. **Near**: 64-bit `phash` (images) / sampled-frame `phash` (video), Hamming distance ≤ 6 → candidate duplicate, surfaced for a human call, never auto-deleted. The same Pexels clip legitimately appears on Coverr and Pixabay; the catalogue should know that before three copies enter three timelines.

Store `phash` at import (CPU, ~10 ms/image) rather than in a nightly job — otherwise the index is always one run behind the timeline.

### 5. Fetch policy, by source

| Policy | Sources | Implementation |
|---|---|---|
| **Automated** | Pexels, Pixabay (human-paced), Met, Smithsonian, Wikimedia, Freesound (CC0/BY only), Poly Haven, ambientCG, Coverr | key → query → filter → download → provenance |
| **Semi-automated** (human picks, tool writes record) | Unsplash, Internet Archive/Prelinger, NASA, ESA, LOC, Rijksmuseum, Sketchfab, Rawpixel | URL/ID drop-in → metadata fetch → provenance |
| **Manual only** (never script) | ZapSplat, BBC (non-comm), Uppbeat, Mixkit (unclear terms) | `assets/manual/` drop-in with a required licence dropdown |
| **Blocked** | Jamendo free tier, YouTube Audio Library for non-YouTube targets, CC BY-NC anything | rejected at import with the reason |

---

## Avoiding the default-AI look

The channel's credibility rests on looking *captured*, not *generated*. ASSETS is where that is won or lost, because it is the stage that decides which pixels exist at all.

1. **Real footage over generated, by default.** Every tutorial already contains the best b-roll available: the software itself, captured at 1440p or better, with real UI motion. The ASSETS budget should be spent on *texture and context* — surfaces, rooms, hands, hardware, tape, vinyl, cable — not on synthetic scenes.
2. **A locked lookbook, not ad-hoc searching.** 12–20 reference stills in `assets/lookbook/`, each with a provenance record, defining palette, grain, contrast and lens character. Every search query is derived from the lookbook's vocabulary, so the library converges instead of drifting.
3. **Grain and halation as a fixed, versioned recipe.** A single Resolve/Fusion grain plate + halation node chain, applied identically, is what separates "graded footage" from "AI render". Bake it into the FX chain (`07-fx.md`), not per-project.
4. **Curated palettes, sampled not invented.** Sample 5-colour palettes from the lookbook stills and store them as `palette.json`; grade to the palette. Generated palettes default to the same cyan-orange midpoint everyone else's do.
5. **Style references, and a LoRA only if it earns its place.** If a consistent illustrative look is needed, a LoRA trained on the lookbook beats prompt adjectives — but that is `04-local-models.md`'s decision, and the weights licence governs it, not the asset licence.
6. **Keep a human in the frame.** Every video contains at least one shot that could not have been generated: the actual desk, the actual controller, the actual mistake being fixed. This is also the honest thing to do in a teaching channel.

---

## What I would actually install first on an 8 GB 3070

Nothing here needs the GPU, so "install" means *wire up*, and the order is by licence-risk removed per hour spent:

1. **Pexels + Pixabay adapters** (instant keys, one shared quota model). These two cover stills and b-roll for ~80% of an episode and have the cleanest commercial terms in the list.
2. **Wikimedia Commons + Openverse** as the licence-labelled long tail, with per-item licence parsing. This is where the attribution machinery gets exercised on real CC BY/SA data before it matters.
3. **Freesound**, filtered to `license:"Creative Commons 0"` at query time so NC never enters the catalogue.
4. **Poly Haven + ambientCG** by bulk download (both CC0, both bulk-friendly) — a one-off 20–40 GB texture/HDRI shelf that makes every 3D and title-card shot stop looking default.
5. **Google Fonts + Lucide/Tabler** vendored into the repo with their notice files.
6. **Smithsonian + Met + NASA** for the archive/teaching layer — CC0/PD material that gives music-history and acoustics episodes real imagery.
7. **Incompetech** as the licensed music fallback, with credit auto-insertion.

**What I would not install first:** the Unsplash API (hotlink/attribution contract fights the pipeline — use the site by hand), ZapSplat (no automation permitted), and any LUT pack (no verifiable licence found).

**On 8 GB specifically:** all of the above is network + disk + SQLite. The only VRAM-adjacent step is `phash`/embedding for dedup, which runs fine on 8 GB and fine on a CPU. The 3070 is not a constraint here at any point; 20–40 GB of textures is a *disk* constraint, not a VRAM one.

---

## What only becomes possible at 24–32 GB

At T2/T3 the ASSETS stage stops being a library and becomes a *generator of missing plates*: 24 GB is where a local image model runs untiled at 1024–1536 px, and 32 GB is where short video b-roll generation becomes comfortable — so the gap between "the lookbook has a reference for this beat" and "the shot exists" closes without a stock search. That is `04-local-models.md`'s call and licence, and the commercial-use question there is harder than anything in this file. What changes *within* ASSETS is quieter: the catalogue can carry CLIP embeddings for every asset, so "find me something that feels like this lookbook frame" becomes a vector query over 100k items instead of a keyword guess; batch 4K upscaling of archive footage (Prelinger, NASA, ESA) becomes a background job rather than an overnight one; and a second concurrent pipeline (Blender render + Resolve + OBS) stops competing with the embedding job for VRAM. On T0 the honest substitute is keyword + palette + manual curation, which is slower but not worse — and on CPX nothing in this stage changes at all, which is the point.

---

## Sources

Read during this run on 2026-12-05 unless stated.

**VERIFIED**
- https://unsplash.com/license — licence text: commercial use, no permission needed, no selling unmodified, no competing compilation.
- https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines — hotlinking, `download_location` ping, attribution + UTM, "non-automated" clause. Page dated July 27, 2026.
- https://www.pexels.com/license/ — permitted/prohibited list.
- https://www.pexels.com/api/documentation/ — 200 req/hour, 20,000/month, `X-Ratelimit-*`, `/v1/videos/` migration note.
- https://pixabay.com/service/license-summary/ — Content License permissions and Prohibited Uses.
- https://pixabay.com/api/docs/ — 100 req/60 s, 24 h cache, hotlinking and mass-download restrictions.
- https://docs.openverse.org/api/reference/authentication_and_throttling.html — throttle tiers exist; numeric quotas not stated in the retrieved text.
- https://www.mediawiki.org/wiki/API:Etiquette — serial requests, User-Agent requirement, `maxlag`.
- https://metmuseum.github.io/ — CC0 dataset, no key, 80 req/s, `/v1.1/search` and the 2026-10-01 retirement. Page updated September 4, 2026.
- https://www.si.edu/openaccess/faq — CC0 designation, commercial use permitted, "usage conditions apply" = non-commercial, api.data.gov key.
- https://www.nasa.gov/nasa-brand-center/images-and-media/ — no US copyright generally; insignia not PD; commercial use must not imply endorsement; identifiable persons.
- https://www.loc.gov/apis/ — JSON API, IIIF, A/V streaming services exist.
- https://data.rijksmuseum.nl/ — 800k object records, 600k images, open data, public-domain majority.
- https://archive.org/developers/ — APIs, `internetarchive` package, "does not assert any new copyright".
- https://www.esa.int/ESA_Multimedia/Terms_and_Conditions — copyright ESA; CC BY-SA 3.0 IGO only "where expressly so stated"; adaptation conditions.
- https://freesound.org/docs/api/overview.html — 60/min, 2,000/day, OAuth2 for original downloads, previews unauthenticated.
- https://www.bbc.co.uk/contact/questions/using-bbc-content/use-sound-effects — 16,000 effects, BBC copyright, personal/educational/research, commercial licensing separately.
- https://www.zapsplat.com/license/ — Basic tier commercial + attribution + MP3, no bots/scrapers, no AI training. Last updated 8 May 2026.
- https://coverr.co/license — commercial use, no credit on any plan, Demo API tier must credit, no AI training, sponsored partner clips excluded.
- https://mixkit.co/license/ — a distinct licence per item type (stock video free/restricted, music, SFX, templates).
- https://incompetech.com/music/royalty-free/licenses/ — CC free with credit; paid Standard License for no attribution.
- https://freemusicarchive.org/about/ — CC-licensed catalogue, Tribe of Noise since 2019.
- https://ccmixter.org/ — site text/images CC BY-NC 4.0; tracks individually licensed; credit required.
- https://developer.jamendo.com/v3.0 — API plan table headed "Non-Commercial Apps", 35,000 requests/month.
- https://uppbeat.io/blog/royalty-free-and-copyright-free-music/uppbeats-music-licenses — open-distribution platforms only; a Credit per track per video; Channel Safelist.
- https://support.google.com/youtube/answer/3376882 — copyright-safe on YouTube, YPP monetisation, no guidance off-platform.
- https://openfontlicense.org/open-font-license-official-text/ — full OFL 1.1 text; documents made with the font are not covered. Page updated 9 November 2026.
- https://lucide.dev/license — ISC, plus the MIT subset derived from Feather.
- https://github.com/tabler/tabler-icons — MIT, 6,545 icons.
- https://polyhaven.com/license — CC0, explicit commercial and redistribution grant; API governed by separate terms.
- https://ambientcg.com/ — CC0, no attribution, commercial included.
- https://kenney.nl/support — CC0, no attribution, logo exclusion.
- https://sketchfab.com/licenses — editorial vs standard licence terms; editorial forbids commercial/promotional use.
- https://www.videvo.net/terms/ — returns 404; domain serves Magnific (Freepik).

**PROBABLE**
- Google Fonts is predominantly OFL-1.1 with a minority of Apache-2.0 families — follows from the OFL text and Google Fonts' own metadata, not re-read per family here.
- Phosphor Icons is MIT — widely stated; not re-read this run.
- Jamendo commercial use requires a separate agreement — follows from the public table being explicitly non-commercial.

---

## Verdict

Per slot this file owns: **ASSETS — Pexels + Pixabay as the automated stock rails, Wikimedia Commons + Openverse as the licence-labelled long tail, Smithsonian + Met + NASA + Internet Archive as the archive layer, Freesound (CC0-filtered) for SFX, Poly Haven + ambientCG for the CC0 texture/HDRI shelf, Google Fonts (OFL) + Lucide/Tabler (ISC/MIT) for type and icons, Incompetech for licensed music.** The one thing I would drop is the **Unsplash API** — its hotlinking and per-use download-ping contract is built for apps that display images, not for a pipeline that bins them, and the licence does not require going through the API at all. The biggest risk is not a missing library; it is **licence drift plus platform-locked assets**: Uppbeat, Jamendo-free and the YouTube Audio Library all look "free" and all fail the moment a cut leaves the platform it was licensed for, and Videvo's disappearance during this run shows how fast a source can change under you. That is why `platform_scope` and `terms_snapshot_sha256` are in the schema rather than in a README. Everything in this stage runs identically on CPX, T0 and T3; the 8 GB 3070 constrains none of it.

Unverified: 12 claims — Mixkit sub-licence texts; Fontshare/ITF terms; Quaternius CC0; Mazwai licence; Uppbeat free-tier limits and pricing; Incompetech's CC version per track; BBC commercial-licence pricing; Rijksmuseum API-key registration; Openverse anonymous quota; Library of Congress rate guidance; Rawpixel API availability; Sketchfab CC0-filter download mechanics.

## Unverified

1. **Mixkit** — the licence *index* page confirms separate licences per item type, but each sub-licence page failed to load, so the actual grant for free stock video, SFX and templates is unread.
2. **Fontshare (ITF Free Font License)** — licence page returned no content; commercial-use claim is the vendor's marketing, not a read licence.
3. **Quaternius** — homepage lists packs but states no licence; CC0 is widely repeated, unconfirmed here.
4. **Mazwai** — fetch failed; historical CC BY 3.0 claim unconfirmed.
5. **Uppbeat free-tier limits and pricing** — site sits behind a bot check; only the licensing *blog* was readable, so download caps and plan prices are unknown.
6. **Incompetech CC version per track** — the licence page confirms "Creative Commons … requires that you credit the music" but not whether it is BY 3.0 or 4.0.
7. **BBC commercial-licence pricing** — the existence of a paid route is verified; the price is not published on the pages read.
8. **Rijksmuseum API key registration** — open-data policy and dataset sizes are verified; the key flow was not.
9. **Openverse anonymous rate limit** — the throttling page documents tiers but not the numeric quota.
10. **Library of Congress request-rate guidance** — API existence verified, the published "be polite" number not read.
11. **Rawpixel API** — the site is a mixed PD/premium marketplace; whether a public API exists for the free subset is unconfirmed.
12. **Sketchfab CC0-filter download mechanics** — licence classes verified, the exact filter/account requirements not.
