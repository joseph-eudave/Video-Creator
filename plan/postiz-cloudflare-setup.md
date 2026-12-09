# Postiz self-hosted + Cloudflare Tunnel (owner choice 2026-12-07)

Channel: **Sinwave**. Domain: **sinwav.es** (registered at Regery). Postiz: **https://postiz.sinwav.es**. Domain expires **2027-12-01**: turn on auto-renew at Regery; if it lapses, Postiz sign-ins and TikTok posting stop.

Postiz runs in Docker on this PC. Cloudflare Tunnel (`cloudflared`, open source) gives it a fixed public
HTTPS address without opening router ports. The pipeline itself still talks to Postiz locally
(`http://localhost:4007/api/public/v1`); the public address is for the platforms (sign-in redirects, and
TikTok downloading the video from Postiz).

Posts only go out while the PC is on at the posting time (18:30 / 19:15 / 20:00).

## 1. Domain on Cloudflare (once)
- Cloudflare dashboard > Add a domain > `sinwav.es` > Free plan. Cloudflare shows two nameservers.
- Do this BEFORE step 2: the .es registry may check that the new nameservers already answer for the domain.
- Regery > Domains > sinwav.es > Actions > Set nameservers > custom > paste Cloudflare's two. Turn DNSSEC off at
  Regery first if it is on. Wait until Cloudflare says the domain is Active (minutes to a day).
- Suggested addresses: `postiz.sinwav.es` (Postiz), `sinwav.es` (channel site: terms + privacy pages TikTok asks for).

## 2. Tunnel (once, in the Cloudflare dashboard)
- Zero Trust > Networks > Tunnels > Create a tunnel > Cloudflared > name `postiz`.
- Public hostname: `postiz.sinwav.es` -> Service `HTTP` `localhost:4007`.
- Keep the page open: SETUP POSTIZ.bat asks for the token shown there (Windows tab).

## 3. Run `SETUP POSTIZ.bat`
- Needs Docker Desktop running and git.
- Clones the official `gitroomhq/postiz-docker-compose`, sets the public URLs, a random JWT secret and a
  higher API limit (`tools/postiz/postiz_setup.py`), starts it, installs `cloudflared` as a Windows service.
- Open `https://postiz.sinwav.es`, create your account, Settings > Public API > copy the key,
  then `setx POSTIZ_API_KEY "<key>"` (new terminal after that).

## 4. Connect the channels (each platform needs its own developer app; Postiz docs per provider)
Redirect URI shape: `https://postiz.sinwav.es/integrations/social/<provider>`.
- **YouTube:** Google Cloud project, YouTube Data API v3, OAuth client; add yourself as a test user.
- **TikTok:** developers.tiktok.com app, Login Kit + Content Posting API (Direct Post), verify the domain
  (DNS record in Cloudflare), terms + privacy URLs. Until TikTok audits the app, posts are private (SELF_ONLY).
- **Instagram:** Meta app; Instagram must be a professional account linked to a Facebook Page (or the
  Instagram standalone option).
- Put the client ids/secrets in Postiz's environment (docker-compose.yaml), `docker compose up -d` again,
  then Add Channel in Postiz.

## 5. Hook up the pipeline
`vc publish --integrations` -> paste the ids into `config/pipeline.json` -> publishing.postiz.accounts.
`vc publish --dry-run`, then approve a video in the GUI and `vc publish`.
