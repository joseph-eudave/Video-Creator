# Analytics & Trends Toolkit — Educational Video Factory

Researched 2026-12-07. For `plan/analytics-toolkit.md` in the project. Prices change often: check before buying.

## Summary

- **Free first:** YouTube Studio (Research tab, A/B testing, Analytics), TikTok Creative Center + TikTok Studio, Instagram insights. They see more of *your* audience than any third-party tool.
- **One paid YouTube tool, chosen by bottleneck:** vidIQ (keywords, search, AI ideas; free plan, Boost about $199/yr) **or** an outlier tool (1of10 / ViewStats Pro) for idea research. Start with vidIQ Free + the Studio Research tab; upgrade only once the channel publishes weekly.
- **Multi-platform tracking:** Metricool (free plan: 1 brand, 30 days history; Starter from about $20/mo with API and MCP) or the analytics inside Postiz if we adopt it for publishing.
- **Automate the data, not the judgement:** pull our own stats with the YouTube Analytics/Reporting APIs (plus TikTok/Instagram insights) into the M9 database; let the brain propose topics from outliers and trends; the owner decides.
- **Five practices:** (1) judge Shorts by viewed-vs-swiped and retention, long-form by CTR × average view duration; (2) study outliers (videos 3–100× their channel's norm), not raw view counts; (3) A/B test packaging on every long-form video; (4) review weekly, change one variable at a time; (5) keep a topic backlog scored by demand × fit × gap.

## 1. Platform-native analytics (free)

| Tool | What it gives | How we use it |
|---|---|---|
| YouTube Studio → **Research** tab | Replaced Trends on desktop; videos doing unusually well in your niche and among your viewers, with outlier multipliers; links to Ask Studio to summarise title/thumbnail patterns | Weekly topic scouting → planner |
| YouTube Studio → **A/B testing** | Up to 3 titles and/or thumbnails; winner = most watch time, not most clicks | 2–3 packaging variants per long-form video |
| YouTube Studio → Analytics / Insights | Viewed vs swiped (Shorts), retention, traffic sources, search terms, returning viewers | M9 loop via API |
| Ask Studio | Inspiration tab being phased out from Aug 2026; Ask Studio replaces it | Ad-hoc, manual |
| **TikTok Creative Center → Trends** | Free trending hashtags, songs, creators, videos by region/industry with trend lines; only songs "Approved for business use" are royalty-free | Rising hashtags per language/region |
| TikTok Studio | Retention, traffic sources, followers | Weekly per account |
| Instagram professional dashboard | Non-follower reach, watch time, shares, saves | Weekly per account |

Metricool's 2026 TikTok study: 73% of views come from For You; hashtag traffic grew 114% year on year.

## 2. Third-party tools

| Tool | Best at | Price (2026) | Automation | Notes |
|---|---|---|---|---|
| **vidIQ** | Keyword research, SEO scores, daily AI ideas, AI Coach, competitor tracking; YouTube + Instagram | Free; Boost about $199/yr; Max about $468/yr | Public API (MCP-based, API key) | Best all-rounder for search-driven education channels; AI Coach reviews are mixed |
| **TubeBuddy** | Bulk editing, keyword explorer, packaging analysis | Cheapest entry (Pro about $43/yr per 1of10) | Extension | Less useful now that Studio has native A/B tests |
| **1of10** | Outlier discovery (videos 10–100× their channel average) and packaging research | Pro about $828/yr | Extension | Vendor content is biased: they publish the comparisons |
| **ViewStats Pro** (MrBeast-backed) | Raw stats, outliers, thumbnails | about $49/mo; Business $249/mo | — | YouTube only |
| TubeLab / OutlierKit | Cheaper outlier research | about $179–199/yr | — | Alternatives to 1of10 |
| **Metricool** | Multi-platform analytics + scheduling + competitors | Free (1 brand, 30-day history); Starter from about $20/mo | API, Zapier/Make, MCP (paid) | Good single dashboard for YT + TikTok + IG |
| Social Blade | Public channel stats over time | Free | — | Competitor growth curves |

Caution: most "best tool" comparisons are written by the vendors themselves (vidIQ and 1of10 both publish them).

## 3. Trend and topic discovery

- **Google Trends** (web): free; relative interest, related queries, regional split. Official **Trends API** is an application-gated alpha (since July 2025; 5 years of data, consistent scaling). **pytrends was archived in April 2025** and is only partly working. → Apply for the alpha; until then use the website manually or a paid API (SerpApi/DataForSEO) if automation is needed.
- **YouTube search suggestions + Studio Research tab**: what people type on YouTube itself; best demand signal for education.
- **TikTok Creative Center**: rising hashtags/sounds per region (EN vs ES markets differ).
- **Reddit / Q&A sites / comments on our own videos**: the questions people actually ask; the brain can mine our comments via the YouTube Data API.
- Exploding Topics / AnswerThePublic (paid): early-stage topics and question maps; optional.

## 4. Open-source and API options (reuse before build)

- **YouTube Analytics API** (targeted queries) + **YouTube Reporting API** (bulk daily reports: traffic sources, retention, reach = impressions/CTR) — official, free; the basis of M9.
- **µ-tube** (PyPI `mutube`): open-source 1of10/ViewStats alternative that scores whether a video is a relative outlier.
- **YouTube Niche Finder**: self-hosted niche/outlier research (alternative to NexLev, vidIQ, ViewStats).
- Pattern seen in the community: daily pull → Postgres → **Grafana** dashboard (Airflow optional). We can do the same lighter: SQLite + our GUI.
- **Postiz** (if chosen for publishing) includes per-post analytics.
- Paid scrapers (Apify outlier finders, about $2.40–5.60 per 1,000 results) only if the APIs don't cover a need.

## 5. Practices

1. **Metrics by format.** Shorts/Reels/TikTok: viewed-vs-swiped, average % viewed, rewatches, shares. Long-form: impressions CTR × average view duration, returning viewers. Ignore raw views on their own.
2. **Outliers over averages.** A video at 5× its channel's norm is the signal; copy the *idea and packaging logic*, never the content.
3. **Test packaging.** Every long-form video: 2–3 titles/thumbnails in YouTube A/B testing (scored on watch time).
4. **Weekly review, one change at a time.** Hook style, length, topic family, posting time: change one, keep the rest.
5. **Topic backlog score** = search demand (Trends/YouTube suggest) × fit with series × gap (few good answers exist) × our retention history on similar topics.
6. **Separate languages.** EN and ES audiences trend differently; review per account and per audio track.
7. **Accuracy beats trends.** Trend-driven topics still pass the mandatory fact-check; no trend justifies a weak source.

## 6. How it plugs into the pipeline

- **M9 collector** (daily): YouTube Analytics/Reporting API + TikTok/Instagram insights (or Metricool/Postiz API) → `data/analytics.sqlite`.
- **Scout** (weekly): Studio Research outliers (manual export or vidIQ API), Google Trends (alpha API when granted), TikTok Creative Center hashtags → `data/trends.json`.
- **Brain planner** reads both: proposes next topics with a score and the evidence (outlier links, trend lines); the owner approves in the GUI.
- **Writer** gets per-format lessons learned (best hook styles, lengths) as extra guidance; variation weights shift toward what works.
- **GUI**: an Analytics tab with per-video cards (retention, swipe rate, CTR) and a "next topics" board.

## Sources

- YouTube Help: A/B test titles & thumbnails — https://support.google.com/youtube/answer/16391400
- YouTube Help: Inspiration tab — https://support.google.com/youtube/answer/15575509
- Uppbeat: Studio Insights and Research tabs — https://uppbeat.io/blog/creator-news/youtube-studios-new-insights-and-research-tabs-explain-your-analytics-and-help-you-find-your-next-video-idea
- Tubefilter: Research tab outlier multipliers — https://www.tubefilter.com/2026/08/05/youtube-research-tab-outlier-multipliers-viewer-comparison-data/
- TikTok: How to use Trends — https://ads.tiktok.com/help/article/how-to-use-trends
- Metricool TikTok study 2026 — https://metricool.com/tiktok-trends/
- Metricool free vs premium — https://help.metricool.com/en/article/main-differences-between-free-and-premium-plans-1udj06m/
- vidIQ pricing (1of10, competitor) — https://1of10.com/blog/vidiq-pricing/
- vidIQ alternatives (vidIQ, competitor) — https://vidiq.com/compare/tubebuddy-alternatives/
- Google Trends API alpha — https://developers.google.com/search/apis/trends
- pytrends archived — https://scrapfly.io/blog/posts/google-trends-api-alternatives
- YouTube Analytics & Reporting APIs — https://developers.google.com/youtube/analytics/api
- µ-tube — https://pypi.org/project/mutube/
