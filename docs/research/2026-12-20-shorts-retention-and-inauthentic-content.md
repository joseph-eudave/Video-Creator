# Shorts retention and YouTube's inauthentic-content policy: what it means for Sinwave

- Date: 2026-12-20
- Author: Claude (Claude Code), asked by Joseph
- Status: findings + ranked suggestions, **waiting on Joseph to decide** (see `docs/worklog/PENDING.md`).
  No pipeline code was changed.

## What was checked

| Source | What it is | Numbers when read (2026-12-20) |
|---|---|---|
| "Why Your Shorts Get Stuck at 1K Views (I Tested 3,098 Shorts)", Tested for Creators, https://www.youtube.com/watch?v=mq-lTGn-ykM | 8:45 data video, published 2026-12-07 | 519,864 views, 6.7K likes; channel 5.07K subscribers, 108 videos |
| "YouTube Demonetized Animation Channels? Here's Why", Lumenstick Studio, https://www.youtube.com/watch?v=XUiPZK5hYc4 | 20:24 policy video, published 2026-12-04 | 103,493 views; channel 12.9K subscribers, 26 videos. The title Joseph gave ("Why Animation Channels Are Getting Demonetized in 2026") is not the one on the page now; the channel has probably changed or A/B-tested it. YouTube shows "Made with AI" on this video. |
| Both channels' latest and most popular uploads (long-form and Shorts), and the descriptions of their 7 most relevant related videos | channel pages | lists below |
| YouTube channel monetization policies, https://support.google.com/youtube/answer/1311392 | primary source, read in full | updated 2025-07-15 |
| YouTube blog, YPP changes from 2027-02-01, https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/ | primary source | published 2026-08-10 |
| Disclosing use of GenAI content, https://support.google.com/youtube/answer/14328491 | primary source | read 2026-12-20 |

**How it was fetched.** yt-dlp (2026.12.12, the copy in `D:\projects\video-watch\.venv`) was tried first, as
asked. YouTube answered both videos with "Sign in to confirm you're not a bot". Retrying with other player
clients was refused by the session's permission check (it counts as getting around the bot check), and using
browser cookies was not tried. So the transcripts, descriptions and channel lists were read from the public
YouTube pages in Claude's built-in browser (the page's own transcript panel and channel tabs, signed out). The
transcripts are not stored in the repo (copyright); this note paraphrases them. If yt-dlp is needed later, it
needs Joseph's cookies (`--cookies-from-browser`) or a run from his own signed-in machine, his call.

## 1. Video 1: Shorts retention (Tested for Creators)

The data: 3,098 public Shorts (older than 7 days, up to 3 minutes) from 47 **AI cartoon / animation** Shorts
channels, pulled with the YouTube Data API on 2026-12-06. "Normal" = the channel's own median views; a "hit" =
3x normal. The author says these are patterns, not proof of cause.

Claims, in order:

1. **The channel decides most of it.** Which channel posted a Short explains 77 % of the spread in (log) views.
   Caveat the author gives: that number also contains audience size, not only format and idea.
2. **Idea beats animation.** 5 channels had almost every Short above 100K views; 18 channels never had one.
   Many of both used the same kind of animation. Two Shorts from one channel, same kitchen and characters, got
   279 vs 1.5M views: only the idea differed.
3. **Winners have a format you understand in one second** and repeat it with a new idea each time (examples:
   a town with one strange rule; the hidden story behind something you use every day). Losers post random
   topics, change style every week, or retell famous stories.
4. **Two "view jails".** Views pile up around 1,000 (about 1 in 10 Shorts sit in that narrow band) and again
   at 20,000-50,000. The 1K jail is the first test audience swiping away.
5. **The fix for the 1K jail is the first frame and the idea.** Look at frame one with the sound off: can a
   viewer tell what is happening and why it is strange or interesting before a word is said? Put the most
   striking moment of the story in the first second and explain it afterwards.
6. **Posting time and day of week do not matter** (every slot within a few percent of normal).
7. **Length: no magic number.** 35-60 s did slightly *worse* than normal; under 20 s or over 90 s made almost
   no difference. Make it as long as the story needs and no longer.
8. **Posting volume is neutral per Short.** On 3-a-day days each Short did as well as on 1-a-day days. A
   break of a week or more was not punished.
9. **Hashtags in the title: about +5 %.** A tiny edge; add them, but they do not decide a hit.
10. **Hits come in streaks.** After a Short at 5x normal, the next 5 Shorts were twice as likely to hit; after
    a flop, about half as likely. After a hit, make the next 5 in the same format with a new twist; after a
    run of flops, change the idea, not the posting time.
11. **When to switch the idea.** Of the channels that ever passed 100K on a Short, half did it within their
    first 7 Shorts and only 3 needed more than 30; one channel posted 174 and never got close. A channel's
    first 10 Shorts run a little below its normal anyway. Rule: do not judge an idea on the first 10; if 20-30
    in with no real hit, change the idea.
12. **Your own recipe:** median of your last 20 Shorts = your normal; every Short at 3x or more is a hit; put
    the hits side by side and find what they share (format, first second, kind of idea); make the next 5 with
    it.
13. **A format is a recipe, not a copy.** Swapping the words of someone else's Short makes you one of 100
    channels making the same thing, and YouTube does not pay for content that looks mass-produced from a
    template. Add your own characters, ideas and voice.
14. **YPP from 2027-02-01** (checked against the YouTube blog, see section 4): new channels need 8,000 watch
    hours in 365 days or 20M qualified Shorts views in 90 days; Shorts ad and Premium revenue needs 10M
    qualified Shorts views every 90 days. Long-form ads have no such line, so long videos are the safer way to
    earn. The video also names a lower fan-funding tier (500 subscribers, 3 uploads in 90 days, and 3,000 watch
    hours or 3M Shorts views); the blog says those thresholds stay unchanged, but the numbers were not
    re-checked here.

### Related Tested for Creators videos (descriptions only)

- "Why Your Shorts Stop at 1K Views (I Tracked 464 Shorts for 2 Days)" (33K views): 464 new Shorts from 111
  channels, checked about every 4 hours for ~53 h. Most of a Short's life is decided in the **first 6 hours**;
  a number to check at hour 6, a "x2.5" rule to predict the next day, a 24-hour cliff.
- "I Found 45 Shorts Channels That Escaped 1K Views": 39 of 45 had a "spark" (a Short at 3x normal) among the
  10 before the breakout; channels that kept posting after the hit (7+ Shorts in two weeks) got another 50K+
  Short within a month 11 of 23 times, against 4 of 22 that posted less.
- "YouTube Will Stop Paying Most Shorts Channels on February 1 (I Checked 235)": only 44 of 235 active Shorts
  channels (about 1 in 5) were above 10M Shorts views in 90 days, including most channels with over 1M
  subscribers.
- "Can a New Faceless Channel Still Make $1,000 a Month? (I Checked 300)": 300 faceless long-form channels
  started in 2026; none was currently at about $1,000 a month from new videos (about 435K views a month at a
  $2.30 RPM); 10 got there for a while. Their pattern: do not quit at 18 videos, find one title/topic recipe
  and repeat it, go long when the topic holds it, chase your hits, change one thing at a time.

### The channel itself

- Latest long-form: 45-channel study (1K, 9 h old), faceless $1,000 (7.6K), 464 Shorts (33K), Feb 1 rule
  (14K), AI-model comparisons and "make X-style cartoon for free" tutorials.
- Most popular long-form: this video (519K), "Gemini 4 Hydrogen vs Claude: FREE 3D Animation With Code"
  (172K), "Zelva-Style Cartoon Shorts for FREE" (80K), "Cartoon Shorts With FREE Gemini 4 Hydrogen" (79K).
- Its own Shorts (75 loaded): the best has 6.1K views. The channel's reach comes from long-form data videos,
  not from its Shorts, which fits its own advice that long-form is the safer route.

## 2. Video 2: why animation channels get demonetized (Lumenstick Studio)

Claims, in order (policy wording checked against the help page, see section 4):

1. **Cases.** A Roblox-story studio (onca) lost monetization on every channel its team runs the week it hit 1M
   subscribers; a hand-animated channel (Sydney the Song Cat) was demonetized as inauthentic with no strike and
   no list of offending videos; stick-figure and storytime channels report the same.
2. **The rule.** On 2025-07-15 YouTube renamed "repetitious content" to "inauthentic content" and said it was
   always ineligible. In July 2026 the policy was split into three parts: *generic or repetitive*,
   *unsatisfying or off-putting*, and *AI personas on sensitive topics*.
3. **Generic or repetitive = looks made with a template.** The examples the video reads out are on the page:
   slideshows, templated storylines, scrolling text with minimal narrative, and characters put in the same
   situation over and over with the same outcome.
4. **Unsatisfying** includes content that lacks a clear narrative arc or logical progression, so a video with
   no beginning, middle and end is now a money problem, not only a quality problem.
5. **Five reasons animation channels get hit:**
   1. Consistency (same characters, backgrounds, format, voice, captions) is what makes a channel
      recognisable and also what a template looks like to a review system.
   2. Clones: when a style blows up, copies flood it and even the original looks mass-produced. (The
      Ricks Clips example rests on a third-party checker the author says is unreliable; unconfirmed.)
   3. A machine makes the first decision: a wave of Roblox/Minecraft channels lost monetization in December
      2025 with appeals rejected instantly; a creator with ALS who speaks through an AI copy of their own voice
      was demonetized and restored two days later after public attention.
   4. Linked channels: one review can hit every channel under one account or payment profile; earlier appeal
      wins were reversed months later.
   5. "Made for kids" content gets extra quality principles (hard to follow; no beginning, middle, end).
6. **The cause is the flood.** The skill barrier is gone (cheap AI skills, free voices, Veo in Shorts); niches
   flood with look-alikes; Kapwing found about 1 in 5 of the first 500 Shorts on a fresh account was AI slop.
   Machines check first, and machines judge patterns.
7. **Two levels.** Demonetization (videos stay, money stops) and termination under the spam policy (fake AI
   trailer channels; 16 channels with about 35M subscribers and 4.7B views removed in January 2026). A Google
   research paper describes a system that finds *groups* of channels reusing one AI template (about 130,000
   channels in 6 months on an unnamed platform): look like a thousand others and you go with the group.
8. **The twist:** in a flooded feed, a real person's voice, opinion and story stand out.
9. **Four myths:** AI itself does not get you demonetized (a hand-drawn channel was hit, AI-assisted ones are
   paid); new titles and thumbnails on the same story do not help; deleting old videos does not help and hurts
   an appeal; small channels are not safe (every channel is reviewed when it applies).
10. **Seven steps:** (1) every video a different story: if its one-sentence summary sounds like your last 10,
    change the story, not the title; (2) setup, problem, payoff in every video; (3) put yourself in it: voice,
    opinion, jokes, point of view; (4) audit the channel as a reviewer would and write an About section that
    says who makes it and how; (5) keep proof of the process (project files, storyboards, scripts, voice
    recordings; an occasional behind-the-scenes video); (6) careful with extra channels, never re-upload the
    same videos across channels; (7) do not depend on AdSense alone.
11. **Formula vs template.** A formula repeats the packaging (title pattern, thumbnail idea) while every video
    covers a different topic with different facts; a template repeats the content. Formulas grow channels;
    templates get them flagged.
12. **Appeals** (as the video states them; not re-checked against the appeal help page): 7 days if the
    channel is *scheduled* to be suspended, 21 days once suspended; do not delete videos first; an appeal video
    under 5 minutes, unlisted, channel link in the first 30 seconds, showing real project files; answer within
    14 days, back within 30 days if won, reapply after 90 days if lost.
13. **Five-question self-test:** can the last 5 videos be told apart from one-sentence summaries; does each
    have setup, problem, payoff; is there something only you could have made; does the About section show a
    real person; would you still have income if AdSense stopped tomorrow.

### Related Lumenstick videos (descriptions only)

- "YouTube Doesn't Care If You Use AI. It Checks These 6 Things Instead" (latest): the policy, the AI
  disclosure rule and appeals line by line; how to split the work between you and the AI; what to save now.
- "The Biggest Problem on YouTube Right Now!" (11K): the copy cycle. A style blows up (Zelva Studio, 19
  videos, 12.8M views), tutorials and free "skills" teach it, the feed floods, viewers tire, the policy steps
  in, and the original loses its name in search.
- "Why Stick Figure Channels Are Getting Demonetized?" (19K): no rule against stick figures; YouTube checks
  whether the idea behind them is yours.
- "Animation Channels Are Getting Demonetized: Are Roblox and 2D Animation Shorts Still Worth It?": a Shorts
  side channel can put a main channel at risk ("any of your accounts").

### The channel itself

- Latest: the 6-things video (1.5K, 19 h old), "Create Your Own 2D Animation Style Without Copying" (1K),
  AI-model comparisons for 2D animation, Ricks Clips investigations.
- Most popular: this video (103K), "Roblox Style Animation Full Workflow (Claude AI FREE Skills Plugin)" (65K),
  "FREE AI Claude PLUGINS PROMPTS to Create 2D Stick & VOX-Style Animated Video" (49K), "2D Viral Stick
  Animation for FREE" (37K). No Shorts tab.
- Worth knowing: the channel's biggest hits are tutorials for exactly the copy-a-style workflows its policy
  videos warn about, and its descriptions carry an ElevenLabs affiliate link.

## 3. How much to trust this

- Both are small creator-advice channels with paid memberships or affiliate links; their incentive is views on
  advice videos.
- Video 1 is correlational, on **AI cartoon** channels, not education channels. The 77 % mixes idea and
  audience size. Its rules on time, length, hashtags and streaks are cheap to follow and low-risk; treat the
  exact numbers as rough.
- Video 2 mixes verified policy text (correct, see section 4) with anecdotes and press reports; the case
  stories show how enforcement *feels*, not how it works. The Ricks Clips claim is unconfirmed by its own
  author.
- Where both agree, and the policy page says the same, the point is strong: **substance must differ from
  video to video, the video needs a narrative arc, and a human's own insight, voice and perspective must be
  visible**.

## 4. Checked against YouTube's own pages (2026-12-20)

**Monetization policies (answer 1311392).** Confirmed:
- 2025-07-15: "repetitious content" renamed "inauthentic content"; reused-content policy unchanged.
- Content must be original and "not be mass-produced, generic, repetitive, or manipulative"; made for the
  enjoyment or education of viewers.
- Reviewers may focus on: main theme, most viewed videos, newest videos, the videos with the biggest share of
  watch time, metadata (titles, thumbnails, descriptions), and the About section (six items; the video named
  four).
- Generic or repetitive, allowed: same intro and outro if the bulk differs; a series with the same characters
  or a product-review channel if each video has a distinct storyline, focus or concept. Not allowed: "similar
  or repetitive content with low educational value"; same situation with the same outcome; slideshows,
  templated storylines or scrolling text with minimal narrative or educational value; AI content from generic
  templates without the creator's own insight or perspective.
- Unsatisfying or off-putting, allowed: using automated tools or templates if the result shows your creative
  vision and gives educational or entertainment value; AI used to edit scripts or make a unique background.
  Not allowed: no clear narrative arc or logical progression; stitched unrelated AI clips; emotionally
  manipulative or shock formulas.
- **AI personas on sensitive topics:** an AI persona presented as a human expert giving health, legal,
  financial or political advice is not monetizable. Named example: AI-generated podcast hosts giving financial
  guidance or investment tips.
- Reused content is judged for the whole channel; creator-responsibility actions can extend to all of a
  creator's channels, and opening related channels to get around a suspension can terminate all of them.
- Made-for-kids content has its own quality principles (one is "hard to follow": no beginning, middle, end).

**YPP changes from 2027-02-01 (blog, 2026-08-10).** Confirmed: Shorts ad and subscription revenue needs 10M
qualified Shorts views in the last 90 days (channels below stay in YPP and keep long-form earnings; Shorts
revenue resumes above the line). New applicants need 8,000 qualified watch hours in 365 days or 20M qualified
Shorts views in 90 days. Fan-funding and shopping thresholds unchanged. New terms are signed in Studio.

**GenAI disclosure (answer 14328491).** Disclose content that seems realistic: a real person appearing to say
or do something they did not; altered footage of a real event or place; a realistic scene that did not happen;
**AI music that is the main focus of the video**. Animated or non-realistic content does not need it (a label
may still appear in the expanded description). Disclosing "alone won't limit a video's audience or impact its
eligibility to earn money". YouTube may label automatically (C2PA metadata, its own detection); repeated
non-disclosure can lead to removal or YPP suspension.

## 5. Comparison with how Video-Creator makes videos today

| Area | Today (where) | What the sources say | Verdict |
|---|---|---|---|
| One idea, narrative arc | One objective per lesson; Hook, Core (2-4 beats), Payoff table (`config/scripting-guidelines.md`); planner splits a topic into lessons that each stand alone (`brain/prompts.py`) | Policy wants a clear narrative arc and distinct storyline per video | **Aligned.** Hook-core-payoff is setup-problem-payoff. Keep it. |
| Educational value, accuracy | Fact list gate, math recomputed, 2-3 sources in every description, review loop | Policy allows repetition of form when each video delivers educational value | **Aligned; this is Sinwave's best defence.** Make it visible (sources, About section). |
| Hook | Spoken: first sentence at most 8 words, under 3 s (`scripting-guidelines.md` header `hook_max_s: 3`; `pipeline.json` `hooks.max_hook_s: 2.0`, two different numbers); key visual by 10 s; 3 hook variants. Review: "nothing moves in the first 3 s" (`review/autocheck.py`) and rubric tile 1 "already shows the subject" (`review/rubric.py`) | The 1K jail is decided by the **first frame, sound off**: is it clear what is happening and why it is interesting before a word is said; open on the most striking moment | **Partly aligned.** The hook is written as words, not as a picture. In the Topic 1 review copy of lesson 01 (`.zwork/review/topic1-01-en-720p-final.mp4`), frame 0 is the empty navy background with the title and a caption fragment; the dots appear at about 1 s. Lesson 02 opens on a counter at "0" that only means something after a second. Neither passes the sound-off frame test. |
| Length | Shorts target 60 s (40-90), TikTok hard min 60 s (Creator Rewards), micro 3-6 min, long 8-15 min (`formats`, `plan/duration-research.md`). Topic 1 lessons came out at 222-260 s vertical | 35-60 s did slightly worse; length should follow the story; long-form is the safer money | **Mostly aligned.** Length already follows the objective. A vertical over 3 minutes is not a Short on YouTube; it counts as long-form (watch hours), which is good, but the packaging should treat it as long-form. |
| Templated look | One brand: navy `#0F1726`, one amber accent, Inter/Atkinson, same title position, "familiar rhythm: same narrator, same opening move, same end beat" (`plan/brand-direction.md`); fixed beat DSL (`visuals/beats.py`); 3D default style | Same intro/outro and a consistent series are allowed; a look that is the same *and* content that feels interchangeable is the risk; reviewers judge patterns, and groups of look-alike channels | **Low risk on its own**, because each video teaches different facts. The risk grows with volume (1-2 a day per platform), an LLM brain and a synthetic voice, which together read as a factory unless the human part is visible. |
| Anti-repetition | `brain/variation.py` randomises hook style, layout, accent, pacing, music mood per video; no combination repeats in the last 20 | Video 2: changing packaging does not fix a repeated story. Video 1: a stable, recognisable format with a new idea every time is what wins | **Aimed at the wrong layer.** It varies the surface and can break a recognisable series format. The playbook's "similarity check vs the last 20 uploads" of *content* is not implemented (only the combination history is). |
| Human input | Optional `creator_note` per topic, used in the plan prompt and lesson brief (`brain/writer.py`); owner picks topics; Editor tab lets Joseph change lines | Policy: AI from generic templates "without adding the creator's original, authentic insights or perspective" is not monetizable; both videos: put yourself in it | **Gap.** Nothing requires an owner line, opinion or example per lesson, and nothing records that Joseph shaped it. |
| Voice | Drama 3 clones every line from a generated anchor take per language (`library/voices/<lang>/anchor.wav`); "the narrator is the brand"; Joseph's own Spanish take cloned with Drama 3 waits for his listen (`docs/worklog/PENDING.md`) | Your own voice is the strongest human signal; AI voice is not banned (the ALS creator was restored) | **Opportunity.** Joseph's own voice in both languages answers the policy's main question better than any other change. |
| Disclosure | `publishing.flags.containsSyntheticMedia: only_if_imitating_real_person`; AI label on for TikTok and Instagram; description line "Narration generated with a synthetic voice." | YouTube: disclose realistic AI, including AI music that is the main focus; disclosure does not reduce reach or money | **Mostly aligned.** Needs two new cases: Joseph's *cloned* voice saying lines he never recorded, and planned realistic AI inserts (FramePack/MiniMax H3) or an ACE Music track as the main focus. |
| AI persona on sensitive topics | Sinwave pillars are audio and music only (`config/series.json`). The deleted eval topics included bitcoin, compound interest and inflation (`bl1-*`) | AI-generated hosts giving financial guidance: not monetizable | **Fine today.** Must stay a rule: no finance, health, legal or political advice topics with a synthetic narrator. |
| Channels | One YouTube channel, Spanish as a second audio track; TikTok and Instagram one account per language (`distribution`) | Linked channels are judged together; never re-upload across channels | **Aligned.** Do not open a second YouTube channel with the same videos (for example a Spanish one). |
| Publishing plan | 1-2 posts a day per platform; fixed slots 18:30 / 19:15 / 20:00; up to 3 hashtags; nothing scheduled before Joseph's spot-check; Postiz not live yet | Time and day do not matter; volume is neutral per Short; hashtags +5 %; streaks matter; judge an idea after 10-30 Shorts | **Aligned, but blind.** The slots are fine. What is missing is the feedback loop: `analytics.enabled` is false, so no hour-6 check, no channel median, no hit list. |
| Monetization route | Playbook already says watch hours are the realistic route from 2027-02-01; 16:9 copies are made scene by scene | 10M Shorts views every 90 days for Shorts revenue; 20M to join through Shorts; long-form ads have no such line | **Aligned.** Confirms the long-form-first priority. Shorts are for discovery. |
| Proof of process | Scripts, `facts.json`, `review.*.json`, review rounds, licences and logs exist per lesson under `topics/<topic>/`; `topics/` is in the Recycle Bin in the main checkout | Keep project files, scripts and recordings for an appeal; reviewers check the About section | **At risk.** The record exists while building but is not kept with what is published. |

## 6. Suggested changes, ranked

Ranked by what they protect (the whole channel's monetization first, then reach) against the effort. None is
started; each needs Joseph's yes.

1. **A visible human part in every lesson.** Require one owner contribution per lesson before it can be
   published: a line, an opinion, a real example from Joseph's own production work, or an approved rewrite in
   the Editor tab, recorded in the lesson (for example `owner_input` with what and when). The validator warns
   when it is missing; READY.md shows it. Why: this is the exact sentence of the policy that an automated
   pipeline is most exposed to. Effort: small (schema field, writer prompt, GUI field, check).
2. **Joseph's own voice as the channel narrator, in both languages**, once he approves the Drama 3 clone test
   (already pending). Keep the generated anchor only as a fallback. Tick YouTube's "AI use" for videos read by
   the clone, and change the description line to say it is his cloned voice. Why: both sources and the policy
   point at the creator's own voice; it is also the brand. Effort: small, mostly done (narrator per language
   exists).
3. **First-frame hook, sound off.** The planner names a cold-open picture: the most striking moment of the
   lesson, already on screen at frame 0 (not the title, not an empty stage), explained afterwards. The review
   step adds a frame-0 still with the question "without sound, is it clear what is happening and why it is
   interesting?" and the autocheck flags a near-empty first frame. Also settle one number for the spoken hook
   (2 s in `pipeline.json`, 3 s in the guidelines). Why: the main retention claim of video 1, and both
   checked Topic 1 lessons fail it. Effort: medium (planner field, scene start, rubric, autocheck).
4. **One recognisable format per series, new substance every time.** Give each pillar a fixed one-second
   format (for example "one knob, before and after" for Filters & EQ; "the hidden reason behind a number you
   use every day" for Digital audio). Keep the variation picker for colour and music only, so the opening and
   structure stay recognisable. Add the missing content check: a one-sentence summary of each new lesson
   compared with the last 20 published, warning when it reads like one of them. Why: video 1 (formats that win)
   and video 2 (formula yes, template no) agree here. Effort: medium.
5. **Keep a proof-of-process record per published video**: script, facts and sources, review rounds, the
   owner's input, voice takes and render logs, copied next to the publish package and kept after `topics/` is
   cleaned. Write the channel About section (who makes Sinwave and how: Joseph picks and checks every topic,
   AI tools help draw and voice it, every fact is sourced) and plan one behind-the-scenes video. Why: reviewers
   read the About section, and an appeal needs the files. Effort: small.
6. **Turn on a minimal analytics loop when posting starts**: views at hour 6 and hour 24 per video, the
   channel's median of its last 20 Shorts, hits at 3x or more, and a weekly hit list. Feed it into the weekly
   Sinwave lesson-plan task: after a hit, plan the next 5 in that format; do not judge an idea before 10
   Shorts; change the idea after 20-30 with no hit. Why: video 1's most useful rules all need these numbers.
   Effort: medium; needs YouTube API read access (Postiz sign-ins first).
7. **Long-form first for money, Shorts for reach.** Publish the 16:9 micro-lessons and topic compilations as
   the main product (watch hours toward 8,000) and cut Shorts from them (`vc shorts`). Package vertical videos
   over 3 minutes as long-form, not Shorts. Why: confirmed YPP numbers; 10M Shorts views every 90 days is out
   of reach for a new channel. Effort: small (a decision and the default preset).
8. **Extend the disclosure rule.** `containsSyntheticMedia` / "AI use" = yes when the narrator is a clone of a
   real person, when a realistic AI insert is used, or when an AI music track is the main focus; no otherwise.
   Add a hard rule that a synthetic narrator never gives finance, health, legal or political advice. Effort:
   small.
9. **Length follows the story on YouTube Shorts**; drop 60 s as a target there and keep the 60 s minimum only
   for TikTok, where Creator Rewards needs it. Effort: small (profile values).
10. **No change needed**, keep as they are: posting slots and time of day, 2-3 hashtags, one YouTube channel
    with a Spanish audio track, no title card, made-for-kids off, one idea per lesson, sources in every
    description.

## 7. Open questions for Joseph

- Is the Drama 3 clone of your voice good enough to be the narrator for English as well as Spanish, or do you
  want an English take of your own?
- Which kind of owner input per lesson is realistic for you to give (a line, a short note, an approval)?
- Should the main product be the 16:9 micro-lesson, with Shorts cut from it, or stay vertical-first?
