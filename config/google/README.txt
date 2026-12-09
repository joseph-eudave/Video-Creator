YouTube sign-in for analytics (M9) and the comment inbox (M8)
================================================================
1. Google Cloud console, the same project as the YouTube upload app for Postiz:
   enable "YouTube Analytics API" and "YouTube Data API v3".
2. APIs & Services > Credentials > Create credentials > OAuth client ID > Application type: Desktop app.
3. Download the JSON and save it here as client_secret.json.
4. Run:  vc analytics auth   (a browser opens; sign in with the Sinwave channel account and allow).
   The token stays in data\secrets\youtube-token.json on this PC only.
Without this, analytics still work from Postiz (views, likes, shares, comments); this adds retention
(% viewed, view duration) and lets the inbox fetch comments and post the replies you approve.
