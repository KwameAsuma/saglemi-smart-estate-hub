# Contributor guide

How the team works on this repository: branches, commits, pull requests, reviews and the
agile board. New to the project? Read [PROJECT-OVERVIEW.md](PROJECT-OVERVIEW.md) first,
then the [README](../README.md) to get it running.

## 1. Golden rules

1. **Never commit directly to `main`.** All work goes through a branch and a pull request
   (PR): a teammate reviews it, and the lead approves it before it can merge. `main` is
   protected on GitHub; only the lead (repository admin) can push to it directly.
2. **Do not change the schema contract** (`src/db/schema.sql`, the canonical record in
   `src/common.py`, metric names and units in `docs/schema.md`) without team agreement once
   it is agreed in Sprint 1. Until those files exist, the contract is the canonical record
   in the [README](../README.md#5-main-architecture).
   The dashboard, experiments and report all depend on it.
3. **All gateways write through `common.Store.write`.** Never write SQL for readings anywhere else.
4. **Device IDs are preserved exactly** (`ENV-001`, `WTR-001`, `PWR-001`, `GATE-001`, ...).
5. **Run it before you claim it works.** Tests must pass; for runtime changes, start the
   stack and check `scripts/summary.py`.
6. **Never commit secrets or personal data** (passwords, tokens, `.env`, the synopsis PDF
   with signatures, real people's details).
7. **Write code a teammate can explain**: short functions, comments that say *why*, no
   clever tricks. Everyone defends their part at the project defence.

## 2. One-time setup

```powershell
git clone https://github.com/KwameAsuma/saglemi-smart-estate-hub.git
```
```powershell
cd saglemi-smart-estate-hub
```
```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\activate
```
```powershell
pip install -r requirements.txt
```
```powershell
python -m pytest -q
```

Until the first code lands, `requirements.txt` and the tests do not exist yet, so only the
clone step applies; the rest works as soon as they are merged.

Install **Docker Desktop** to run the full stack (`docker compose up --build -d`) and
**Wireshark** to open the captures. Use Python 3.14 (the version the dependencies are
pinned and tested against).

Line endings: the repo forces LF (`.gitattributes`), because Windows CRLF breaks shell
scripts inside Linux containers. Git converts automatically; do not override it.

## 3. Everyday workflow

**Start every task from an up-to-date `main`:**
```powershell
git switch main
```
```powershell
git pull
```
```powershell
git switch -c feature/dashboard-overview
```

**Work in small steps**, committing as you go (see section 5). Before pushing:
```powershell
python -m pytest -q
```

**Push the branch and open a PR:**
```powershell
git push -u origin feature/dashboard-overview
```
Then on GitHub: **Compare & pull request** into `main`, fill in the PR description
(section 6), and request a reviewer.

**If `main` moved on while you worked**, bring your branch up to date before merging:
```powershell
git switch main
```
```powershell
git pull
```
```powershell
git switch feature/dashboard-overview
```
```powershell
git merge main
```
Resolve any conflicts, rerun the tests, push again.

**After merging:** delete the branch on GitHub, then locally:
```powershell
git switch main
```
```powershell
git pull
```
```powershell
git branch -d feature/dashboard-overview
```

## 4. Branch names

`<type>/<short-description>`, lowercase, words joined with hyphens.

| Type | Use for | Example |
|---|---|---|
| `feature/` | New functionality | `feature/dashboard-overview`, `feature/central-gateway` |
| `fix/` | Bug fixes | `fix/coap-reconnect` |
| `exp/` | Experiment harness, runs and analysis | `exp/latency-baseline`, `exp/scaling-sweep` |
| `docs/` | Documentation, report material, screenshots | `docs/wireshark-screenshots` |
| `test/` | Tests only | `test/modbus-decode-edge-cases` |
| `chore/` | Tooling, dependencies, Docker, CI | `chore/pin-streamlit` |

One branch = one task (one issue). Keep branches short-lived: merge within a few days.

## 5. Commit messages

- Short summary line (about 50-70 characters), imperative mood: *"Add dashboard overview
  table"*, not *"added stuff"*.
- Blank line, then a body explaining **why** and anything a reviewer should know.
- Reference the issue: `Refs #12` (or `Closes #12` in the PR).
- Small and often: each commit should leave the tests passing.

```
Add per-subsystem latest-value table to dashboard

Reads the newest seq per device from readings (read-only connection) so
operators see all four subsystems in one view. Refs #12
```

## 6. Pull requests

**Title:** same style as a commit summary.

**Description template** (copy into every PR):
```markdown
## What
One or two sentences on what changed.

## Why
The issue or deliverable it serves. Closes #<issue>

## How I tested it
- [ ] `python -m pytest -q` passes
- [ ] (runtime changes) `docker compose up --build -d` then `scripts/summary.py` shows all 4 protocols
- [ ] (dashboard) opened http://localhost:8501 and checked it
- [ ] (experiments) results CSV and plot attached or committed

## Checklist
- [ ] No change to the schema contract (or the team agreed: link the discussion)
- [ ] Docs / checklists updated (TODO-CHECKLIST, DELIVERABLES) if an item is now done
- [ ] No secrets or personal data added
```

Keep PRs small (ideally under ~300 changed lines). Big changes are hard to review well.

## 7. Reviews

- Every PR needs the **lead's approval** before it can merge (the lead is the code owner in
  `.github/CODEOWNERS`). The named reviewer (README, section 3) reviews first and comments;
  the lead's approval unlocks the merge.
- Pushing new commits after approval resets the approval, so the lead sees the final version.
- All review comments must be resolved before merging.
- Review within **one working day** of being asked.
- The reviewer checks: does it do what the issue asks; do the tests pass; does it respect
  the golden rules; could you explain this code at the defence?
- Comment kindly and specifically. Suggestions are not orders; the author can reply and discuss.
- Once approved, the author clicks **"Squash and merge"** (the only merge option) so `main`
  gets one clean commit per PR; GitHub deletes the branch automatically.

## 8. Agile board (GitHub Projects)

| Column | Meaning |
|---|---|
| **Backlog** | Agreed work not yet scheduled |
| **To do** | Planned for the current sprint, with an assignee |
| **In progress** | Someone is working on it (has a branch) |
| **Blocked** | Cannot move until something else happens; the card says what and who |
| **In review** | PR open, waiting for review |
| **Done** | PR merged and the checklist item ticked |

- **Issues:** one per task, taken from [semester-2/docs/TODO-CHECKLIST.md](../semester-2/docs/TODO-CHECKLIST.md)
  (and any remaining [Semester 1 items](../semester-1/docs/TODO-CHECKLIST.md)). Each issue has
  an assignee, a milestone, labels and a sprint.
- **Milestones** = synopsis deliverables: *Semester 1 wrap-up*, *D4 Dashboard*,
  *D5a Latency*, *D5b Scaling*, *D5c Consistency*, *D5d Central vs distributed*, *D6 Report*.
- **Labels:** `semester-1`, `semester-2`, `dashboard`, `experiment`, `docs`, `bug`, `mqtt`,
  `coap`, `modbus`, `http`.
- **Sprints:** 2 weeks. Day 1: plan (move issues to To do, assign). Twice a week: short
  check-in (done / doing / blocked). Last day: review what was finished, then a short
  retrospective (what to keep, what to change).
- **Timeline** (synopsis, Semester 2): dashboard W1-8, experiments W5-12, documentation
  and report W9-16.

## 9. Definition of done

A task is **done** only when all of these are true:

- [ ] Merged into `main` through a reviewed PR
- [ ] Tests pass; new logic has a test where practical
- [ ] Runtime behaviour verified (stack started, data checked) where relevant
- [ ] Docs updated, and the item ticked in the relevant `TODO-CHECKLIST.md` / `DELIVERABLES-SEM*.md`
- [ ] The assignee can explain it to the supervisor

## 10. Where things go

| Kind of work | Location |
|---|---|
| Shared code used by both semesters (devices, gateways, `src/common.py`, schema, tests, scripts, Docker) | repo root |
| Semester 1 deliverables, checklist, Wireshark captures and screenshots | `semester-1/` |
| Semester 2 dashboard, experiments, deliverables, checklist | `semester-2/` |
| Docs for both semesters (overview, schema, architecture, report outline, this guide) | `docs/` |
| Experiment results | `semester-2/experiments/results/<experiment>/` (CSV + settings per run) |

Semester 2 code imports the shared modules in `src/` (`from common import Store`), with
`src` on Python's import path (`$env:PYTHONPATH = "src"`).

## 11. Getting help

- Stuck for more than an hour? Say so at the next check-in or comment on the issue: being
  blocked is normal, staying blocked is not.
- Unsure whether a change touches the schema contract? Ask the team before writing code.
