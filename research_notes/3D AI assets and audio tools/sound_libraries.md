# Free Sound Libraries for a Monetised YouTube Channel (EU, audio/music teaching)

Research date: 2026-12-13. About 18 tool calls. Some pages could not be fetched (BBC Rewind blocked the fetcher). The Gaps sections list items not verified this session. Items marked "[unverified]" come from prior knowledge and must be checked against the official licence page before use.

## Q1. Sound effects / foley / ambience sources: licence, Content ID risk, attribution, bulk access

### Takeaway
The safest SFX sources for monetised video with no attribution are Freesound filtered to CC0 (scriptable via API v2), the Sonniss GDC bundles (royalty-free, no attribution, but no AI training and no redistribution), Kenney (CC0) and Pixabay SFX (no attribution). The YouTube Audio Library is safe from Content ID but only inside YouTube Studio. Zapsplat's free tier needs attribution. BBC RemArc is non-commercial, so do not use it on a monetised channel.

### Cited Findings
**Freesound (API v2)**
- Each sound has one of three licence values: "Attribution", "Attribution NonCommercial" and "Creative Commons 0". `license` is a filterable field, so `filter=license:"Creative Commons 0"` should work. Multi-word values need double quotes. The docs give no licence-specific example, so test it first. — [Freesound API docs](https://freesound.org/docs/api/resources_apiv2.html)
- Downloading the original file (`GET /apiv2/sounds/<id>/download/`) needs OAuth2 (`Authorization: Bearer <token>`). Search results include mp3/ogg preview URLs in the `previews` field. — [Freesound API docs](https://freesound.org/docs/api/resources_apiv2.html)
- Rate limits are per user, not per client. They come in two kinds, burst (per minute) and sustained (per 24 h), and `GET /apiv2/usage/` reports them. The page gives no fixed numbers. — [Freesound API docs](https://freesound.org/docs/api/resources_apiv2.html)

**Sonniss GDC Game Audio Bundles (licence v2.0)**
- Licensed for personal and commercial projects with no attribution required. "Games, films, videos, podcasts, apps and interactive projects all count". It is an "Unlimited User License" with no seat limit. — [Sonniss licence](https://sonniss.com/gdc-bundle-license/)
- You may not redistribute or sub-license the effects as sound effects, modified or not (no libraries, sample packs or SDKs). Re-uploads and torrents by others are not covered. Only the official Sonniss torrents may be seeded. — [Sonniss licence](https://sonniss.com/gdc-bundle-license/)
- **Using the effects to develop, train or enhance AI is expressly prohibited without written permission.** This matters if the pipeline ever fine-tunes MOSS-SoundEffect or similar on the library. — [Sonniss licence](https://sonniss.com/gdc-bundle-license/)

**BBC Sound Effects (RemArc licence)**
- The sounds are free for personal, educational or research use only, with BBC credit required. Commercial use needs a licence from Pro Sound Effects, which has licensed the whole BBC library commercially since 2009. — [TechRadar](https://techradar.com/news/the-bbc-is-letting-you-download-more-than-16000-free-sound-effect-samples); [CDM](https://cdm.link/bbc-gives-away-16k-wav-sound-effects-disallows-using/)
- A forum post quoting the BBC guidance says monetised, ad-funded or sponsored use counts as commercial. That makes a monetised YouTube channel non-compliant. I could not fetch the BBC page itself (sound-effects.bbcrewind.co.uk was blocked). — [Freesound forum](https://freesound.org/forum/legal-help-and-attribution-questions/45079); [Renoise forum](https://forum.renoise.com/t/16-000-bbc-sound-effects-are-made-available-by-the-bbc-in-wav-format-to-download-for-use-under-the-terms-of-the-remarc-licence/58952)
- CDM reports a BBC correction: derivative works are allowed if they stay non-commercial and carry attribution. — [CDM](https://cdm.link/bbc-gives-away-16k-wav-sound-effects-disallows-using/)

**Pixabay (SFX and music)**
- The Content Licence covers audio. Use is free, modification is allowed and attribution is not required. You may not sell or distribute the content "on a Standalone basis", use it in misleading or illegal ways, or use it in trademarks. Third-party rights may still apply. — [Pixabay licence summary](https://pixabay.com/service/license-summary/)
- Pixabay's FAQ (as reported) says some contributors or their distributors register tracks with Content ID, so licensed use can still get claimed. A shield icon marks those tracks. A licence certificate (.txt, available only when logged in) can be used to dispute claims. — [Mubert blog summarising Pixabay FAQ](https://mubert.com/blog/pixabay-music-licence-content-id-claims); [Thematic, a competitor, so possibly biased](https://hellothematic.com/thematic-vs-pixabay/)

**Zapsplat**
- On a free account you must credit "ZapSplat" wherever reasonably possible (description, end credits). Monetised YouTube use is allowed. A paid upgrade or donation removes the attribution requirement. — [Zapsplat licence agreement](https://www.zapsplat.com/license-agreement); [Zapsplat FAQ](https://www.zapsplat.com/faq-category/license-and-usage/)
- Music tracks with a green YouTube icon are described as not generating Content ID claims. — [Zapsplat YouTube FAQ](https://www.zapsplat.com/youtube-safe-content-faq)
- One third-party comparison site claims limits on ads and broadcast use. This contradicts Zapsplat's own statements. — [licenseorg](https://licenseorg.com/compare/zapsplat-vs-artlist)

**Kenney**
- Kenney audio packs (UI Audio, Digital Audio, Sci-fi Sounds, Music Jingles and others) are CC0, and credit is optional. — [Kenney UI Audio](https://kenney.nl/assets/ui-audio); [Kenney Digital Audio](https://kenney.nl/assets/digital-audio)

**Mixkit**
- Secondary sources say SFX are under the "Mixkit Sound Effects Free License" with no attribution. Music is under a separate Mixkit licence. I did not fetch the official licence text. — [Cinevva guide](https://app.cinevva.com/guides/free-sound-effects-music)

**YouTube Audio Library**
- Music and SFX from the Audio Library "won't be claimed by a rights holder through the Content ID system". Creative Commons tracks need a credit in the video description. You can filter for "Attribution not required". The library is found "exclusively in YouTube Studio". The help page does not say whether tracks may be used outside YouTube. — [YouTube Help 3376882](https://support.google.com/youtube/answer/3376882)

### Inferences
- Suggested ranking for SFX on this channel: (1) Freesound CC0 via API, (2) Sonniss GDC bundles, bulk download of the yearly torrents/zips, (3) Kenney CC0 packs as UI clicks and blips, (4) Pixabay SFX (SFX are low Content ID risk, see Q4), (5) Mixkit SFX, (6) YouTube Audio Library SFX, for use on YouTube only, (7) Freesound CC-BY and Zapsplat free tier, with an auto-generated credits block in the description, (8) BBC RemArc: **do not use (non-commercial)**.
- Freesound "Attribution NonCommercial" sounds must be excluded in the API query. A monetised channel is commercial use.
- The pipeline's licence sidecars should store: source, URL/ID, licence string, author, download date and, for Pixabay, the licence certificate .txt.
- Keep the Sonniss library out of any training set for local models (licence clause).

### Gaps
- Soundly free library, BOOM Recordings free packs, 99Sounds and Signature Sound were not verified this session. [unverified] 99Sounds packs are generally royalty-free for commercial use without attribution, but may not be redistributed. Soundly's free tier is only available inside the Soundly app, with licence terms set in its EULA. Check each official licence page.
- OpenGameArt was not verified. Each asset has its own licence (CC0, CC-BY, CC-BY-SA, GPL, OGA-BY), so filter to CC0. [unverified]
- The BBC RemArc licence text could not be fetched directly.
- Freesound does not publish numeric rate limits. [unverified] Earlier docs mentioned about 60 requests/min and 2000/day; check with `/apiv2/usage/`.
- Pixabay has no official public bulk download API for audio. [unverified] Its API covers images and videos.

## Q2. Music sources (background and illustrative): licence, Content ID risk, attribution

### Takeaway
For background music, the YouTube Audio Library is the only source YouTube itself guarantees against Content ID claims. Incompetech/Kevin MacLeod is CC-BY with a required credit. Uppbeat's free tier needs a per-video credit code. Pixabay music carries a known Content ID claim risk. Musopen "public domain" classical recordings are very relevant to the channel but are frequently mis-claimed by labels' Content ID references, so keep proof ready.

### Cited Findings
- **YouTube Audio Library:** safe from Content ID. CC tracks need a description credit. YouTube says only Audio Library content is known to it as copyright-safe and that it is not responsible for "royalty-free" music from other sources. — [YouTube Help 3376882](https://support.google.com/youtube/answer/3376882)
- **Incompetech (Kevin MacLeod):** music is released under Creative Commons with attribution required (credit plus link in the description). Incompetech has a dedicated Content ID page about disputing claims. — [Incompetech Content ID page](https://incompetech.com/music/royalty-free/youtube-contentid.html); [Artyfile](https://www.artyfile.com/blog/10-best-sources-for-free-bg-music-for-youtube-videos)
- **Uppbeat:** each free music download has a credit line (per video) to paste into the description. SFX need no credit. Paid tiers safelist YouTube channels. The Basic Licence forbids claiming ownership via Content ID. Reported prices conflict between sources. — [Uppbeat Basic Licence](https://uppbeat.io/uppbeat-basic-license); [Photutorial review](https://photutorial.com/uppbeat-review/)
- **Pixabay music:** no attribution needed, but some tracks are registered with Content ID (marked with a shield icon). Disputes use the licence certificate. — [Mubert blog](https://mubert.com/blog/pixabay-music-licence-content-id-claims)
- **Musopen:** Musopen says it cannot guarantee that every user upload is public domain. Foreign compositions or recordings may not be public domain outside the US. — [Musopen FAQ](https://musopen.org/faq/)
- **Musopen claims:** users report Content ID claims on Musopen recordings of Bach, Beethoven and Schubert. Musopen staff answers blame major labels that have submitted classical catalogues. Users report that the matching cannot tell different performances of the same work apart. One user reported a claim appearing weeks after upload. — [Musopen Q&A Goldberg](https://musopen.org/music/4107-goldberg-variations-bwv-988/questions/70/); [Musopen Q&A Eroica](https://musopen.org/music/2565-sym/questions/211/); [Musopen Q&A Schubert](https://musopen.org/music/6945-fantasie-in-c-major-d-934/questions/206)
- **Musopen disputes:** a YouTube reply on a Musopen thread advises disputing on public-domain grounds or citing the licence (e.g. CC0). — [Musopen Q&A Goldberg](https://musopen.org/music/4107-goldberg-variations-bwv-988/questions/70/)
- **Royalty-free is not claim-free:** "royalty-free" only means no per-play fees, not immunity from Content ID. — [Storyblocks](https://www.storyblocks.com/resources/blog/youtube-content-id-claims-stock-audio)

### Inferences
- Background beds for lessons: prefer locally generated ACE-Step music, which avoids third-party claims entirely. Next choices are the YouTube Audio Library ("Attribution not required" filter) and Incompetech with an auto-added credit. Avoid Pixabay music, or at least shield-marked tracks.
- For classical excerpts in harmony lessons, it is often safer to render the public-domain score yourself (e.g. MIDI from IMSLP/Mutopia played through VSCO2/Salamander/sfizz) than to use Musopen recordings. A self-rendered performance is your own recording. Note that it can still be mis-matched by melody-based Content ID if a label has registered a similar arrangement.
- Spain/EU: recordings over 70 years old (since publication) are generally out of related-rights protection in the EU. Compositions are free 70 years after the composer's death. [unverified: legal detail; confirm before relying on it.]

### Gaps
- Free Music Archive (licences per track, often CC-BY-NC, so filter carefully), ccMixter (mostly CC-BY or CC-BY-NC; it has a "dig" licence filter), IMSLP recordings (per-file licences, many CC-BY-NC-ND or PD), Chosic (aggregates CC tracks, each with its own licence) and Mixkit music: all [unverified] this session.
- I found no source on whether YouTube Audio Library tracks may legally be used outside YouTube. YouTube's help page is silent; the Audio Library's own terms of service may address it.

## Q3. Instrument samples for music-theory demos (and Python/SFZ playability)

### Takeaway
The best no-attribution options are VSCO 2 Community Edition (CC0), VCSL / VCSL Keys (CC0) and the University of Iowa MIS ("any purpose without restriction"). Salamander Grand Piano is CC-BY 3.0 (credit Alexander Holm). The Philharmonia samples are free for commercial works but must not be redistributed as samples. Spitfire LABS output is royalty-free, but the EULA forbids redistributing the samples. Most of these ship as SFZ or WAV and can be rendered with sfizz.

### Cited Findings
- **VSCO 2 CE:** an open-source subset of VSCO 2 under CC0. — [Versilian VSCO Community](https://versilian-studios.com/vsco-community/)
- **VCSL Keys:** a CC0 piano/harpsichord set derived from VCSL. — [Versilian VCSL Keys](https://versilian-studios.com/vcsl-keys/)
- **Salamander Grand Piano:** CC-BY 3.0 by Alexander Holm. Yamaha C5, 48 kHz, 16 velocity layers, available as SFZ. Accurate-Salamander is a derivative. — [SFZ Instruments: Salamander](https://sfzinstruments.github.io/pianos/salamander); [Accurate-Salamander](https://www.ir.isas.jaxa.jp/~cyamauch/AccurateSalamander/)
- **University of Iowa MIS:** "may be downloaded and used for any projects, without restrictions". 30 orchestral instruments recorded note by note in an anechoic chamber. There is no formal named licence. The post-2012 files are a separate category. — [Iowa MIS](https://theremin.music.uiowa.edu/MIS.html); [Iowa staff page](https://theremin.music.uiowa.edu/staff.html); [MetaFilter discussion](https://metafilter.com/102076/Free-HighQuality-Musical-Instrument-Samples)
- **Philharmonia sound samples:** free to use, including release in commercial works. They must not be sold or made available "as is" as samples or a sampler instrument. A GitHub mirror labels them CC BY-SA 3.0, which conflicts with the site's terms. — [Philharmonia](https://philharmonia.co.uk/audio-sound-samples/); [skratchdot mirror](https://github.com/skratchdot/philharmonia-samples/)
- **Sonatina Symphonic Orchestra:** listed as Creative Commons Sampling Plus 1.0 in a Virtual Playing Orchestra document. This is a secondary source. — [VPO licence doc](https://os.zynthian.org/factory_sfz/Other/VPO3-perf/Documentation/license.htm)
- **Spitfire LABS:** recordings made with a paid or free Spitfire library (incl. LABS) are royalty-free and usable on commercial releases. The EULA (quoted second-hand) restricts use to your own recordings or performances and bans redistributing the samples. — [Spitfire support](https://support.spitfireaudio.com/en/articles/11815239-are-spitfire-audio-sample-libraries-royalty-free-and-can-i-use-them-on-commercial-recordings); [Freesound forum EULA quote](https://freesound.org/forum/legal-help-and-attribution-questions/43195/97780)

### Inferences
- For a teaching channel, CC0 VSCO2 CE plus VCSL plus Iowa MIS cover orchestra, keys and percussion with no attribution. Salamander is the best free grand piano; add one credit line to a standard description template.
- Spitfire LABS is a plugin (VST/AU) and not scriptable from Python without a plugin host. [unverified] Pedalboard or DawDreamer can host VST3 but may not load LABS's installer-managed content. Prefer SFZ libraries for automated rendering.
- Philharmonia and Iowa files are raw WAV per note. The pipeline can map them to SFZ itself (or use community SFZ mappings) and render with sfizz.
- Showing isolated single samples on screen (e.g. "this is a cello C3") is use in a video, not redistribution. Offering the raw files as a download pack would breach the Philharmonia, Spitfire and Sonniss terms.

### Gaps
- Not verified this session: Versilian Studios' wider free range (VCSL is [unverified] CC0), freepats (mostly GPL/CC0/CC-BY per instrument [unverified]), sfzinstruments.github.io licences beyond Salamander, Decent Samples free tier terms, Looperman (user loops, royalty-free but "no Content ID registration" and per-uploader conditions [unverified]) and drum-machine sample archives (sample rights are often unclear; avoid or verify).
- sfizz rendering from Python was not researched. [unverified] Options include the `sfizz_render` CLI (renders a MIDI file through an SFZ to WAV), sfizz via a VST3 host such as pedalboard/DawDreamer, or calling libsfizz through ctypes.

## Q4. How Content ID treats CC0 / public-domain / royalty-free audio that someone else registered; best practice

### Takeaway
YouTube's own rules make CC, public-domain, non-exclusively licensed material and sound effects/loops ineligible as Content ID references. Bad registrations still happen, and claims are disputable, so the defence is documented licence proof. A Content ID claim is not a copyright strike.

### Cited Findings
- Not eligible for Content ID: "Content licensed non-exclusively from a third party"; "Content released under Creative Commons or similar free of charge/open licenses"; "Public domain footage, recordings, or compositions"; "Sound effects, soundbeds, or production loops". "Royalty free" production libraries must be "routed to manual review before claiming". — [YouTube Help 2605065](https://support.google.com/youtube/answer/2605065)
- Content ID is for owners of "exclusive rights to a substantial body of original material". — [YouTube Help 2797370](https://support.google.com/youtube/answer/2797370)
- Content ID claims differ from copyright removal requests. Strikes come only from valid removal requests. — [YouTube Help 6013276](https://support.google.com/youtube/answer/6013276) (via search summary)
- An academic audit (Arnórsson, Bechtold, Peukert, Tucker) studies how Content ID treats recordings and compositions. — [NBER paper](https://conference.nber.org/conf_papers/f243285.pdf)

### Inferences
- Best practice for the pipeline:
  - Keep a licence sidecar per asset: source URL, ID, licence and version, author, download timestamp, a copy of the licence text or page snapshot, and the Pixabay certificate.
  - Prefer CC0 and self-generated audio.
  - Auto-build the description credits block from the sidecars, covering CC-BY (Freesound, Salamander, Incompetech, YouTube AL CC tracks) and Zapsplat.
  - Filter out NC licences programmatically.
  - Avoid Pixabay shield-marked music.
  - Upload as unlisted first to see whether Content ID fires before publishing.
  - Dispute false claims citing the CC0/PD status and the sidecar proof.
- Sound effects are explicitly ineligible as Content ID references, so SFX libraries carry much lower claim risk than music libraries.

### Gaps
- No official YouTube statistics on how often CC0/PD audio is falsely claimed. The evidence is anecdotal (Musopen Q&A, Pixabay FAQ).
- Epidemic Sound, Artlist and Splice are paid subscriptions and were not researched beyond noting that they are paid.
