# YouTube Studio: the steps only Joseph can do

The pipeline cannot do these: Postiz has no setting for them and the YouTube API is not connected. Each one is
a few clicks in YouTube Studio (studio.youtube.com, signed in to the Sinwave channel). Labels are the ones
YouTube's help pages used when this was written (2026-12-21); if Studio shows a slightly different word, look
for the same section in the same place.

Source of the rules: `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md` and YouTube help
answers 14328491 (AI disclosure) and 1311392 (monetization policies).

## 1. The AI-use box ("Altered or synthetic content"), every video

`output/<topic>/READY.md` says, per video, **AI-use box: YES** (with the reason) or **no**. The same answer is in
the publish package (`topics/<topic>/out/publish/<lesson>-<lang>/package.json`, key `ai_use`).

It is YES when the narrator is the AI clone of your voice, when a realistic AI picture or video insert is in
the video, or when an AI music track is the main focus. A generated narrator over animation is "no".
Ticking YES does not reduce reach or earnings (YouTube's own help page says so); leaving it at "no" when it
should be YES can get videos labelled by YouTube itself and, if repeated, removed or the channel suspended.

New upload (or a video Postiz uploaded as private):

1. Studio > **Content** > click the video's title (or the pencil) to open **Video details**.
2. Scroll the **Details** page to **Altered content** ("Do any of the following describe your content?").
3. Pick **Yes** when READY.md says YES, **No** when it says no.
4. **Save** (top right).

A video already public: the same steps; changing the answer later is allowed.

## 2. The Spanish audio track (multi-language audio), every lesson

The Spanish version is an extra audio track on the English video, not its own upload.

1. Studio > **Content** > open the English video > left menu **Languages** (or **Subtitles** on older layouts).
2. **Add language** > Spanish > under **Audio**, **Add** and upload
   `topics/<topic>/out/publish/<lesson>-es/<lesson>-es.audio.m4a`.
3. Add the Spanish title and description from `topics/<topic>/out/publish/<lesson>-es/title.txt` and
   `description.txt` in the same Languages page. **Publish**.

## 3. The channel About section (once, then when it changes)

Reviewers read it when they decide whether a channel is "inauthentic". Text: `docs/channel/about.md`.

1. Studio > **Customization** > **Profile** tab (older layouts: **Basic info**).
2. **Description**: paste the English text from `docs/channel/about.md`.
3. **Links**: add sinwav.es. **Contact info** is optional.
4. Same page, **Add language** (or **Channel name and description translations**): Spanish, paste the Spanish
   text from `docs/channel/about.md`.
5. **Publish** (top right).

## 4. Made for kids: No (once, channel default)

Studio > **Settings** > **Channel** > **Advanced settings** > **Audience**: "No, set this channel as not made
for kids". **Save**. (Every package also says `selfDeclaredMadeForKids: false`.)
