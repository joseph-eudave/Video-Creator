# Free 2D and 3D asset libraries for rendered, monetised YouTube videos (EU)

Research date: 2026-12-13. Budget-limited pass (about 16 tool calls). Items verified against a primary or official page are in "Cited Findings". Items I could not verify this session are in "Gaps", with background knowledge clearly marked as unverified and the official page to check.

Working ranking (for a scripted Windows pipeline, CC0 preferred):
1. Poly Haven (CC0, public API): HDRIs, PBR textures, models.
2. Smithsonian Open Access 3D (CC0-marked items, glTF/OBJ, API/bulk S3 mirror): real objects, some musical instruments likely.
3. NASA 3D Resources (US public domain, GitHub mirror): space props; logos are off-limits.
4. ambientCG / Kenney / Quaternius (CC0; not verified this session, see Gaps).
5. BlenderKit free tier (Royalty Free or CC0; renders and animations explicitly OK; Blender add-on rather than an open API).
6. Sketchfab Download API, filtered to CC0 / CC-BY (per-model licence check, attribution for CC-BY, account and auth needed).
7. Fab free content and Megascans (Standard License permits use with any tool; avoid "UE-Only" and "Reference-Only" items; no public download API).
8. 2D: unDraw (free, no attribution, AI-training ban), LottieFiles Simple License (free, no attribution), Pexels / Pixabay (free, no attribution, Content ID risk from third parties).
9. Attribution-required or riskier: Noun Project free (CC BY 3.0), Freepik/Storyset free tier (credit required), Objaverse (mixed per-object licences, NC subset).

## 1. Epic / Unreal: Fab free content, Megascans, UE-only licence

### Takeaway
Fab's Standard License explicitly lets you use assets "with any compatible tools (usage is not limited to Unreal Engine)", so free Fab and Megascans items under the Standard License can be rendered in Blender for a monetised video. Content tagged "UE-Only" under the Epic Content License may only be used with Unreal Engine (or Twinmotion), but linear media rendered with Unreal itself is allowed. Avoid UE-Only, Reference-Only and legacy (pre-Fab, not re-downloaded) items in a Blender pipeline.

### Cited Findings
- Fab Standard License, "You may" list: "Use the assets with any compatible tools (usage is not limited to Unreal Engine)" and "Commercially distribute your Projects with the Fab assets incorporated into it". No credit to the publisher is required. — [Fab EULA / licence page](https://www.fab.com/eula)
- Fab Standard License, "You may not": "Resell or redistribute the asset for free on a standalone basis or allow others to do the same". Sharing with collaborators directly, via a private repository or in the Project, is allowed. — [Fab EULA](https://www.fab.com/eula)
- Personal and Professional tiers "grant you the same scope of rights". No upgrade is needed if you cross the revenue threshold after the purchase. The Reference-Only tier grants access only "in form of a referenced asset, not its source format". — [Fab EULA](https://www.fab.com/eula)
- The Fab licence page I fetched does not mention rendered stills or videos, AI or ML training, UE-only tags, or Megascans specifically. — [Fab EULA](https://www.fab.com/eula)
- CC-BY content on Fab is governed by Creative Commons terms, not the Standard License, so attribution applies to those items. — [Fab EULA](https://www.fab.com/eula)
- Epic's Content License defines UE-Only Content as content designated for use only with Unreal Engine and UE-based products such as Twinmotion. UE-Only content may be used only in a product that needs the Engine Code to run, or in "a non-interactive linear media product (e.g., broadcast or streamed video files, cartoons, movies, or images) rendered using the Engine Code". I got this from search snippets; the page itself returned HTTP 403 to my fetch. — [Epic Content License Agreement](https://www.unrealengine.com/en-US/eula/content)
- Implication of the clause above: a UE-Only asset rendered in Blender is not covered; one rendered in Unreal into a YouTube video is. — [Epic Content License Agreement](https://www.unrealengine.com/en-US/eula/content)
- Epic's Fab launch post: Megascans were free to everyone under the Fab Standard License, "for all engines and tools", from launch until the end of 2024. Quixel content acquired on Fab, free or paid, can be used forever. — [Unreal Engine blog: Fab launches in October](https://www.unrealengine.com/blog/fab-content-marketplace-launches-in-october-publishing-portal-opens-today)
- Forum answer (role unlabelled): assets bought under the old Unreal Unlimited plan and not re-downloaded via Fab "will remain subject to the Content EULA and will be considered UE-only content". AMintKing (apparently Epic community staff, "Epically Anna"): "Megascans obtained from Fab will be associated with the new license." Another user said Fab support could not answer their licensing question. — [UE forum: Megascans License?](https://forums.unrealengine.com/t/megascans-license/2081542)
- Community reply, not from Epic: any licence other than "Reference Only" and "Quixel Legacy License" can be used in renders in other software. Epic sample and tutorial content stays Unreal-only. — [UE forum: rendered visual novel scenes](https://forums.unrealengine.com/t/clarification-on-licensing-terms-for-using-unreal-engine-marketplace-free-assets-in-rendered-visual-novel-scenes/2270528/2)

### Inferences
- Rule for the pipeline: only pull Fab items whose listing shows "Standard License" or CC0/CC-BY. Skip "UE-Only" (e.g. Epic sample packs and many former "permanently free" Marketplace packs), "Reference-Only" and "Quixel Legacy". Keep a per-asset licence record (screenshot or listing JSON) because Fab has no public download API, and claimed licences live in the user's library.
- Rendered video output is not standalone redistribution, so the "no standalone redistribution" clause is not a problem for YouTube. Never publish the source files (for example in a GitHub repo or video description download).
- Not scriptable: Fab downloads go through the website, the Fab plugin for UE, or the Fab Blender add-on/Bridge. Treat Fab as a manual, curated source.

### Gaps
- Whether Megascans claimed for free in 2025-2026 are still free, and under which tier. The launch post covered the end of 2024 only. Not verified.
- Fab's "monthly free content" programme and whether those items are Standard License or UE-Only: per-listing, not verified.
- Exact Fab EULA text on AI or ML training (for example the "NoAI" listing flag): not found on the licence summary page. Read the full EULA at fab.com/eula before using Fab assets as ComfyUI conditioning inputs.
- The Epic Content License page returned 403, so the UE-Only wording comes from search snippets, not a full read.

## 2. 3D libraries (Poly Haven, ambientCG, Kenney, Quaternius, Sketchfab, BlenderKit, Smithsonian, NASA, Objaverse, music gear)

### Takeaway
Poly Haven (CC0 assets plus a free public API), Smithsonian Open Access (CC0-marked 3D, glTF) and NASA 3D Resources (US public domain) are the safest fully scriptable sources. BlenderKit's free tier is Royalty Free or CC0 and explicitly allows commercial renders and animations. The Sketchfab Download API gives glTF for Creative Commons models but needs a per-model licence check plus attribution for CC-BY. Objaverse is a research dataset with mixed per-object licences; do not mine it for commercial assets.

### Cited Findings
- Poly Haven: assets are CC0, no attribution needed. The public API (api.polyhaven.com; asset lists, categories, per-asset info) is "Free to use for any purpose, personal or commercial, forever". Building a product on the live API asks for a "Powered by Poly Haven" credit (see the repo ToS.md). The README states no rate limits. — [Poly-Haven/Public-API on GitHub](https://github.com/Poly-Haven/Public-API)
- BlenderKit has only two licences, Royalty Free and CC0, and "everything you download is available for commercial use". Royalty Free needs no credit but forbids reselling the asset in the same form, for example as a model, an asset pack or a game level on a marketplace. — [BlenderKit Licenses docs](https://www.blenderkit.com/docs/licenses/)
- BlenderKit FAQ, "Can I sell renders and animations made with BlenderKit?": yes. — [BlenderKit Licensing FAQ](https://www.blenderkit.com/docs/licenses/licensing-faq/)
- BlenderKit asks creators not to upload CC0 models they do not own. — [BlenderKit: our position on CC0 models](https://www.blenderkit.com/articles/our-position-on-cc0-models/)
- Over 48,000 free BlenderKit assets as of September 2025, mostly models and materials, under RF and CC0. — [CG Channel, Sept 2025](https://www.cgchannel.com/2025/09/get-over-48000-free-3d-models-materials-and-hdris-from-blenderkit/)
- Note: fetching blenderkit.com/docs/licenses/ returned a 301 redirect to a different domain (blendkit.com). I did not follow it, so the BlenderKit points above come from search snippets of blenderkit.com pages.
- Sketchfab Download API: REST API that returns temporary links to a glTF archive (and USDZ when available). FBX and OBJ are not available through the API. Users must authenticate with a Sketchfab account. Signed URLs are short-lived and should not be cached. Integrations must display the model's Creative Commons licence. — [Sketchfab Download API](https://sketchfab.com/developers/download-api) and [Integration Guidelines](https://sketchfab.com/developers/download-api/guidelines)
- At the API's launch it covered more than 150,000 CC-licensed models, searchable by title, tags, categories and polygon count. — [Khronos news: Sketchfab download API](https://www.khronos.org/news/permalink/introducing-the-sketchfab-download-api-a-search-bar-for-the-3d-world-and-gl)
- Sketchfab's web search has licence filters (CC0 is among the free licences). — [Sketchfab blog: licence filters](https://sketchfab.com/blogs/community/refine-downloadable-model-searches-with-new-license-filters)
- Sketchfab has a cultural-heritage public-domain (CC0) dedication programme for museums. — [Sketchfab blog: public domain dedication](https://sketchfab.com/blogs/community/sketchfab-launches-public-domain-dedication-for-3d-cultural-heritage)
- Sketchfab added a way for creators to restrict generative-AI use of free models (by title only; I did not read the details). — [Sketchfab blog: Restricting Generative AI Use of Free Models](https://sketchfab.com/blogs/community/restricting-generative-ai-use-of-free-models)
- Smithsonian Open Access: thousands of 3D objects free to download, and models marked CC0 can be remixed. Formats are OBJ and glTF. The 2020 launch covered 2.8 million 2D and 3D items, including over 2,200 3D models. The API is hosted via api.data.gov, with a GitHub repo. — [Smithsonian Open Access](https://www.si.edu/openaccess); [CG Channel 2020](https://www.cgchannel.com/2020/03/get-2000-free-3d-models-from-the-smithsonian-collection/)
- A Source Cooperative mirror holds about 828 TB (9.1 million files) of Smithsonian Open Access, with S3 access (AWS CLI / rclone). 3D models are organised by identifier only. — [Source Cooperative: smithsonian-open-access](https://source.coop/harvard-lil/smithsonian-open-access)
- NASA 3D Resources: texture maps and polygon data "generally are not subject to copyright in the United States" and are free to download and use. Commercial uses must not imply NASA endorsement. The NASA insignia ("meatball"), logotype ("worm") and seal are not public domain and need permission. — [NASA 3D Resources on GitHub](https://github.com/nasa/NASA-3D-Resources); [NASA Images and Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- Objaverse: per-object licences vary, from CC-BY 4.0 (the large majority, about 721K in one README version) through CC-BY-NC (about 25K), CC-BY-NC-SA, CC-BY-SA and CC0. The metadata gives each object's licence. The dataset as a whole is ODC-By v1.0. — [allenai/objaverse README](https://huggingface.co/datasets/allenai/objaverse/blob/main/README.md)
- Critics say Objaverse scraped Sketchfab without proper credit or creator notice. — [FlippedNormals blog](https://blog.flippednormals.com/objaverse-raises-concerns-about-ethics-of-scraping-3d-content/)

### Inferences
- Poly Haven should be the default for HDRIs, studio lighting and floor/wall materials in Blender. The API returns per-resolution file URLs (gltf/blend/textures), which fits a Python fetcher.
- For a video (not a product built on the live API), the "Powered by Poly Haven" credit is likely not required, but a description credit costs nothing. The asset licence itself is CC0.
- Sketchfab CC-BY models are fine for monetised YouTube if credited in the description (title, author, licence, link). Filter out NC and ND. ND arguably blocks modified renders such as retexturing. Store the licence field from the API per model.
- Objaverse: use the Sketchfab API directly instead. Objaverse adds legal ambiguity and an NC subset.
- Music-gear models: likely sources are Sketchfab CC0/CC-BY search ("synthesizer", "microphone", "guitar", "grand piano", "studio monitor"), BlenderKit free, Poly Haven models, and Smithsonian (musical instrument collections). Real products such as a Moog, Shure SM58, Fender Stratocaster or Yamaha piano carry trademark and trade-dress risk (logos, distinctive headstock shapes). Prefer generic or unbranded models, or remove logos.

### Gaps
- ambientCG, Kenney and Quaternius were not verified this session (unverified background: all three publish under CC0; ambientCG has a public JSON API at ambientcg.com/api/v2/full_json; Kenney and Quaternius are low-poly, stylised packs as zip downloads, with no formal API). Check ambientcg.com/license, kenney.nl/support and quaternius.com before relying on this.
- Thingiverse: not researched (unverified background: mostly CC-BY / CC-BY-SA / CC-BY-NC, designed for printing, often STL without materials). Low value for rendering.
- I found no curated, verified CC0 collection of music-gear models; this needs a hands-on Sketchfab/BlenderKit search.
- Smithsonian api.si.edu endpoints and how 3D files are returned were not confirmed.
- BlenderKit free-tier API: the official way is the Blender add-on. A public scripted download API was not confirmed. Check the BlenderKit ToS for automation limits.

## 3. 2D: animations, illustrations, icons, emoji, stock photo/video, fonts

### Takeaway
No-attribution options that were verified: unDraw (commercial OK, no credit, but bans packs, competing services and AI training), LottieFiles free animations under the Lottie Simple License (commercial OK, no credit), Pexels and Pixabay (no credit, no standalone resale, trademark and people limits). Freepik/Storyset free tier and Noun Project free icons need attribution. Stock video from Pexels/Pixabay can trigger third-party Content ID claims even when the licence allows the use.

### Cited Findings
- Lottie Simple License (LottieFiles): grants use "including for commercial purposes". Use "without attributing the creator(s) of the Files is permitted" (attribution is encouraged). Redistributed or modified files must carry the same licence. No right to compile files "to replicate" a similar or competing service. It grants the right to "publicly display, and publicly digitally perform" the files. No AI-training clause was found. — [LottieFiles licence](https://lottiefiles.com/page/license)
- unDraw: "You can use them for noncommercial and commercial purposes". "You do not need to ask permission from or provide credit". No distributing "in packs or otherwise" and no "similar or competing service". It "explicitly prohibits the use of unDraw assets… for training" AI without written permission. — [unDraw licence](https://undraw.co/license)
- Pexels: all photos and videos are "free to use". Modifying is allowed. Credit is "not necessary". Identifiable people must not appear in a bad light. Do not sell unaltered copies. Do not use the content as part of a trademark or business name. Nothing on AI or Content ID. — [Pexels licence](https://www.pexels.com/license/)
- Pixabay Content License: free, no attribution, modification allowed. No sale or distribution "on a Standalone basis". Content showing recognisable trademarks or brands cannot go on merchandise. No immoral or illegal use, especially with recognisable people. No misleading use. No use as a trademark. Users must check third-party rights themselves. The Terms of Service is the binding text. — [Pixabay licence summary](https://pixabay.com/service/license-summary/)
- Content ID: Pixabay's FAQ (as quoted by a third party) says some contributors or their distributors register tracks with Content ID, so legal use of Pixabay music can still be claimed. A claim is not a strike. — [Mubert blog quoting Pixabay FAQ](https://mubert.com/blog/pixabay-music-licence-content-id-claims); [YouTube Help: Content ID claims](https://support.google.com/youtube/answer/6013276?hl=en)
- A stock vendor (Coverr, commercially interested) says Pexels has not historically registered its library with Content ID. Individual contributors may register clips themselves. Its own pages contradict each other on this. — [Coverr blog](https://coverr.co/blog/no-copyright-stock-video-for-youtube)
- Videvo: clips that other creators also use can draw claims that block monetisation. — [Videvo blog](https://videvo.net/blog/?p=39197)
- Freepik: resources can be used in YouTube videos, including monetised channels. Free and Essential users must credit Freepik in the video credits or in the description with a link to freepik.com. Premium, Premium+ and Pro users need no credit. — [Freepik: attribution how, when and where](https://www.freepik.com/ai/faq/attribution-how-when-and-where)
- Storyset (a Freepik property): a third-party summary says free use needs attribution and forbids standalone redistribution. I did not find Storyset's own licence page. — [licenseorg.com Storyset guide](https://licenseorg.com/guide/design-graphics/storyset)
- Noun Project: free icons are CC BY 3.0 and must credit the creator. The credit requirement falls away with a purchased royalty-free licence (Icon Pro / Creator Pro). Some icons are public domain. — [Noun Project creator terms (icons)](https://thenounproject.com/legal/creator-terms/icons); [Noun Project team page](https://thenounproject.com/team)

### Inferences
- Lottie is a strong fit for EffectCraft/Manim overlays: render .json via a Lottie renderer to PNG frames or WebM. The licence is permissive, but check each file because some LottieFiles items sit under other terms (e.g. premium or marketplace items).
- Freepik/Storyset free plus attribution is legal for monetised YouTube with a description credit. It is not "no-attribution", so rank it below unDraw.
- Pexels/Pixabay stock video and Pixabay music carry the highest Content ID risk of the listed sources. If used: keep the download page URL and licence snapshot for disputes. Prefer self-rendered visuals. Never use Pixabay music in a monetised video without accepting possible claims.
- Trademark risk: simple-icons (already in use) and any brand logo in Pexels/Pixabay content. Brand logos in an educational, nominative context are generally lower risk, but avoid implying endorsement and avoid logos in thumbnails.

### Gaps (not verified this session; background knowledge, check official pages)
- OpenMoji: unverified background, CC BY-SA 4.0 (attribution plus share-alike). Check openmoji.org.
- Twemoji graphics: unverified background, CC-BY 4.0 (attribution needed). Check github.com/jdecked/twemoji. The Noto emoji already in use are, unverified, Apache 2.0 (OFL for the font).
- Google Material Symbols: unverified background, Apache 2.0, no attribution in renders. Check github.com/google/material-design-icons.
- Open Peeps and Humaaans: unverified background, CC0 (Pablo Stanley). Check openpeeps.com and humaaans.com.
- IconScout free assets: not researched. Its free licence has historically needed attribution; verify at iconscout.com/licenses.
- OpenGameArt: not researched (unverified: per-asset licences mixing CC0, CC-BY, CC-BY-SA, GPL and OGA-BY). Filter to CC0.
- Unsplash: not researched (unverified: Unsplash License, free commercial, no credit, no compiling into a similar service, no sale of unaltered copies). Check unsplash.com/license; the API needs a key and has hotlinking and attribution rules for API apps.
- Google Fonts (OFL): not researched this session (unverified background: SIL OFL 1.1 lets you use fonts in rendered video with no attribution; OFL limits only selling the font by itself and reserved font names). Check fonts.google.com/knowledge and openfontlicense.org.
- Unreal Marketplace "permanently free" packs after the Fab migration: their licence tag (Standard vs UE-Only) was not verified per pack.
- Noun Project: whether a purchased or Pro licence covers broadcast/video use was not confirmed.
- AI-training restrictions: only unDraw (explicit ban) and Sketchfab (creator opt-out) were found. Lottie, Pexels and Pixabay summaries were silent. Treat "silent" as not permission when feeding assets into ComfyUI training or LoRA work.
