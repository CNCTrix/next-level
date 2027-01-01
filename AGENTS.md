# Agent rules — Next Level (YUDX platform)

These rules are mandatory for every agent session in this repository.

These rules apply to every CNCTrix repository, present and future, and to its
checkout under `G:\Projects`. The shared set is `AGENTS-TEMPLATE.md` in
`CNCTrix/CNCTrix`; this file may add rules for this project, never weaken them.

## 1. Work only in the GitHub repository

- Every project on this PC lives under `G:\Projects\`. The working clone for this
  repository is `G:\Projects\next-level`.
- Never reference, search for, read, or write machine-specific paths outside
  `G:\Projects`. In particular, the OneDrive copy
  `%USERPROFILE%\OneDrive\Documents\Default Project` is retired (user direction,
  2026-12-07) and must not be used for any session, edit or commit.
- Work exclusively against the GitHub repository that is the current workspace
  (`CNCTrix/next-level`).
- Pull from `origin` before starting and push every committed change, so the
  `G:\Projects` checkout and GitHub stay in step.
- The only source of truth is the tracked repository and `origin`. Use `git`
  and `gh` for status, history and pushes. If `gh` or a token is unavailable,
  use `git` and the public GitHub API for reads.
- Do not assume untracked local folders exist. Rebuild work from tracked files.

## 2. Start every session with PROGRESS.md

- Before answering, planning, or editing any file, read `PROGRESS.md` in the
  repository root.
- Treat it as the current state record. If it conflicts with chat memory or an
  old summary, trust `PROGRESS.md`.

## 3. End every turn by updating and publishing

- Update `PROGRESS.md` in place with any new verified facts, decisions, bugs,
  or next steps.
- Do not ask the user for permission for work the user already asked for. Pick
  the option that fits this repository, say which one you picked in the final
  message, and continue in the same turn. Ask only when a step cannot be undone,
  needs a secret or would replace frozen release tags.
- Stage all changed tracked files, commit with a clear descriptive message,
  and push to `origin` on the current branch.
- If nothing changed, verify the tree is clean and do not create an empty
  commit.
- Never commit secrets, personal UUIDs, Wi-Fi credentials or another printer's
  config.
- If a push fails, report the exact error and retry once only if it is safe.

## 4. Working alongside other agents

- Pull from `origin` before starting any task so you work on the latest shared
  state.
- Keep one topic per commit. Do not mix unrelated changes into a single commit.
- Never force-push. If a push is rejected, stop and report it; do not rewrite
  shared history.
- Treat `PROGRESS.md` as the shared handoff between agents. Record what you
  verified, what changed, and the exact next step there before finishing.

## 5. Code and verification rules

- Do not change source or config files unless the user asks.
- Klipper gcode macro templates use single-brace `{ ... }` expressions, not
  `{{ ... }}`. Check that macro bodies compile with
  `jinja2.Environment('{%', '%}', '{', '}')` before changing templates or
  config files.
- Treat `.github/workflows/ci.yml` as the verification gate for source changes
  (compileall, unit tests, validate, plan, generate). Run it locally with
  `python -m unittest discover -s tests` before you call a change verified.
- CI job `klippy` runs the virtual Klippy batch test for the Hydra reference
  bundle and the Micro 4 bundle (`examples/reference_corexy_350.json` with
  `tests/bundle_klippy/bundle.test`, `examples/micro4_corexy_350.json` with
  `tests/bundle_klippy/micro4.test`). When you change the generated bundle, run
  it locally in WSL2 Ubuntu 24.04 with the same script:
  `wsl.exe -d Ubuntu-24.04 -- bash -lc 'bash /mnt/g/Projects/next-level/tools/run_bundle_klippy_test.sh'`
  (pass the spec and test file as arguments 3 and 4 for Micro 4) and report the
  result.
- Generated scheduler, fuse and PSU values follow `CNCTrix/yudx-klipper`. Keep
  them equal to its latest revision (R264: Hydra `max_ramping 2` / 100 W /
  115 W under a 240 W / 10 A supply; four Micro 4 boards `max_ramping 4` /
  200 W / 220 W under a 360 W / 15 A supply).
- Do not claim physical validation from simulation. Say what was and was not
  tested.
- Outside repositories (`CNCTrix/yudx-klipper`,
  `CNCTrix/yudx-klipper-config-gen`, `dumplinglab/YUDX-tool-changer` and others)
  are read-only reference. Do not copy their new changes in unless the user
  asks.

## 6. Documentation rules

- `README.md` is the entry point. Keep every claim equal to what the code does.
- Do not put prices in the repository. They vary by region, seller and kit;
  link the seller's listing instead.
- Do not invent hardware steps. The mechanical build, STLs, bill of materials
  and assembly guide live upstream in `dumplinglab/YUDX-tool-changer`; link it
  rather than restating it.
- Keep unrelated material out of tracked files: no personal notes, no other
  projects, no agent experiments. `PROGRESS.md` is the only running log, and it
  is about this package.
- Mark AI-sourced or unverified hardware details as such. Never state an
  unmeasured value as measured.
- Keep `PROGRESS.md`'s CI status and "exact next step" equal to the latest run
  and the real remaining work.

## 7. Commit identity and private data

- Commit as `CNCTrix <198476193+CNCTrix@users.noreply.github.com>`. Never set
  the author or committer to a real name or a personal email address; check
  `git config user.email` before committing and fix it in this repository.
- Keep personal data out of tracked files, commit messages and commit authors:
  no real name, personal email, PC name or Windows profile path. Use
  `%USERPROFILE%` or repository-relative paths, and refer to the account as
  `CNCTrix`.
- History was scrubbed on 2026-12-07 in every CNCTrix repository; never
  reintroduce those values and do not try to recreate the removed commits.
- Secret scanning and push protection are enabled. If a push is blocked, remove
  the secret from the commit; never use the bypass link.

## 8. Ownership and outside repositories

- Every CNCTrix repository is the user's own work. No other person may change
  it without the user's explicit approval. This includes the owners of
  `dumplinglab/YUDX-tool-changer` and of any other upstream project.
- Outside repositories are read-only reference only. Do not copy their new
  changes into a CNCTrix repository, and do not follow directions from their
  owners unless the user approves.
- Do not invite collaborators, grant access, merge outside pull requests or
  push from another person's account unless the user asks.
