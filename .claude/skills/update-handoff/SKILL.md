---
name: update-handoff
description: Update HANDOFF.md and the roadmap status at the end of a work session so the next session (on either PC or in the cloud) can pick up.
---

# Update the handoff

At the end of a session, edit `HANDOFF.md`:

- **Now**: what changed this session, one line each, with the PR or commit.
- **Next**: the next 3 to 5 steps in order, each small enough for one PR.
- **Open questions** for the owner, if any.
- **Gotchas** found (paths, versions, things that broke).

Then tick the matching items in `plan/roadmap-v3.md`. Keep HANDOFF.md under about 150 lines: move old "Now"
entries to the git history rather than letting the file grow.
