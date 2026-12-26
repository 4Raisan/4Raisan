# Maintaining this profile

Edit the profile in [README.md](README.md). Keep one `activity-summary` comment
pair and one `activity-date` pair; the publisher owns the text between them.
The banner is [forest-sunrise.svg](assets/forest-sunrise.svg). Keep its alt text
in sync. The account and fixed time offset are in [profile.json](profile.json).

## Refresh on GitHub

Run [Refresh profile activity](https://github.com/4Raisan/4Raisan/actions/workflows/profile-assets.yml)
on **main**. The [workflow](.github/workflows/profile-assets.yml) also runs every six hours
(scheduled for 05:47, 11:47, 17:47 and 23:47 Sri Lanka time) and on pushes to
`main` that touch the workflow, `scripts/`, `tests/` or `profile.json`.
README-only edits do not trigger a refresh. Manual runs on other refs are skipped.

After tests, GitHub's built-in token fetches the public activity data and the
pinned Platane action generates the snake. The publisher validates both before
the bot commits changes to `README.md`, `assets/calendar.svg` and `assets/snake.svg`
directly on `main` (requires `contents: write`). There is no output branch.
If only the fetch time changed, nothing is written or committed. **Updated** is
the fetch time of the last changed snapshot, not a workflow heartbeat.

## Calendar and historical changes

Each refresh reads GitHub’s entire default rolling calendar, not just today.
GitHub uses the **author date** and commit timezone for qualifying commits.
An older commit can change a past day once GitHub credits it, provided the day
is still in the window. See [contribution criteria](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
and [processing delays](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/troubleshooting-missing-contributions).
Allow up to 24 hours for GitHub, then a successful refresh and any image caching.
Compare with the [live calendar](https://github.com/users/4Raisan/contributions).

The static SVG stores each date and exact count. The green snake uses the
**level** of each cell, so a change in count need not change its shade.
Collected cells glow uniformly until the loop restarts. Both SVGs support
light and dark themes. Reduced-motion readers get the static SVG. Statistics
are ordinary Markdown that wraps on narrow screens.

## Test or refresh locally

Run `python3 -m unittest discover -s tests -v` from the repository root with
Python 3.10+. Tests use temporary folders and synthetic responses, not a token.

For a complete local refresh, use Bash, Git, Node.js 24 and Python. Set
`GITHUB_TOKEN` in the environment with access to GitHub's GraphQL API. Never
commit it. The following uses the same [SVG action](https://github.com/Platane/snk/blob/d8f6715049803e982ee5ff501b6b9b7d5deeb09b/svg-only/action.yml)
as the workflow. Keep the revision in sync when updating the workflow.

```bash
(
  set -eu
  : "${GITHUB_TOKEN:?Set GITHUB_TOKEN first}"
  export GITHUB_TOKEN
  mkdir -p .generated
  snk=.generated/snk
  if [ ! -d "$snk/.git" ]; then
    git clone --no-checkout https://github.com/Platane/snk.git "$snk"
  fi
  git -C "$snk" checkout --detach d8f6715049803e982ee5ff501b6b9b7d5deeb09b
  python3 scripts/generate_stats.py
  export INPUT_GITHUB_USER_NAME
  INPUT_GITHUB_USER_NAME=$(python3 -c 'import json; print(json.load(open("profile.json"))["username"])')
  export INPUT_GITHUB_TOKEN="$GITHUB_TOKEN"
  export INPUT_OUTPUTS=.generated/snake.svg
  node "$snk/svg-only/dist/index.js"
  python3 scripts/publish_activity.py
  git diff -- README.md assets/calendar.svg assets/snake.svg
)
```

The first script stages `calendar.json` and `calendar.svg` under `.generated/`.
The Node step must supply a fresh **raw** `snake.svg` there, not the already
framed version from `assets/`. Publishing updates local files only.

If levels differ between the two fetches, rerun the complete refresh. Do not
edit counts manually. Do not run publishers concurrently or remove
`.generated/publish-backup.json` during recovery. Each replacement is atomic;
after an interruption the next publish restores the previous snapshot first.
