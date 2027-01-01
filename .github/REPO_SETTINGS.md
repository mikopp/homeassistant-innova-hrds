# Repository settings

GitHub settings that are not files. Check the live state with
`gh api repos/mikopp/homeassistant-innova-hrds/rulesets` before relying on
this page; it can go stale.

## About panel (discoverability)

* Description: `Home Assistant integration for the hej.luft HRDS+ dehumidifier
  and cooling module (by INNOVA) for home ventilation: local control over
  Modbus TCP, no cloud`
* Topics (20 is the GitHub maximum): `dehumidifier`, `dehumidifiers`,
  `hacs-integration`, `hacs`, `hejluft`, `home-assistant`, `homeassistant`,
  `homeassistant-custom-component`, `custom-component`, `hrds`, `hvac`, `innova`,
  `modbus`, `modbus-tcp`, `taupunktentfeuchtung`, `entfeuchter`,
  `radiant-cooling`, `vmc`, `kwl`, `vortice`.
* Optional: a social preview image (Settings -> General).

## Issue types

* `Bug`, `Feature` and `Task`, GitHub's defaults; what each is for: ADR-0044.
  Check with `gh api repos/mikopp/homeassistant-innova-hrds/issue-types`.
* The issue forms set the type by name, so a renamed type must be changed
  there too.

## Labels (Issues -> Labels)

* The issue forms set `bug`, `enhancement` and `hardware-report`; GitHub drops a label
  that does not exist, without a message.

## Pull requests (Settings -> General -> Pull Requests)

* Allow squash merging only, with the default commit message **Pull request
  title and description**, so the squash commit on `main` carries the PR
  description. Write the description for users: what changed for them.

## Ruleset on the default branch (Settings -> Rules -> Rulesets)

* Enforcement active; target the default branch.
* Require a pull request (0 approvals; the owner merges their own), squash
  merge only.
* Require the checks `ruff`, `hassfest`, `hacs`, `pytest`, `e2e (pinned)`.
  `pytest` and `e2e (pinned)` pass without testing on a PR that changes no
  code (ADR-0035), so a docs-only PR is not blocked.
* Block force pushes and deletion.
* Bypass: the Repository admin role only, in mode **pull request** (never
  "always", so no direct pushes).
* Do **not** add "Restrict updates": a merge is an update, so it forces a
  bypass on every merge.

## Ruleset on tags

* Target `refs/tags/v*`; "Restrict creations/updates/deletions" (publishing a
  release creates its tag). Bypass: Repository admin role only.
* Do not turn on "Immutable releases": `package` uploads the zip after the
  release is published.
* `release-draft.yaml` creates only **draft** releases (no tag). Publishing
  the draft creates the tag, so it stays with the admin (ADR-0020, ADR-0031).

## Who can merge or release

* Only people with write access can merge, so keep the owner the sole
  collaborator with write.
* Never add an app to any bypass list.
* Dependabot has no merge path (no auto-merge workflow, read-only token).
* A ruleset cannot stop the Claude app from merging a green PR without a
  bypass list; limit its installation to this repo.

## Actions (Settings -> Actions -> General)

* Workflow permissions "read"; approve fork PR workflows manually.
