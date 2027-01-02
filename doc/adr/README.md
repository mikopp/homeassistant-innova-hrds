# Architecture decision records

Why the integration is built the way it is, one decision per file. The table
below links every accepted ADR; [ADR-0046](../../.claude/rules/adr/0046-rules-load-by-path-their-background-on-demand.md)
describes the format and how agents use it. In short:

* An ADR starts with its rules (`## Decision`, MUST / MUST NOT / SHOULD) and a
  short `## Why`, then context, options, consequences and how the decision is
  checked (`## Confirmation`).
* The folder follows the status. An **accepted** ADR is two files of the same
  name. Its rules and their why are in
  [`.claude/rules/adr/`](../../.claude/rules/adr/): Claude Code loads them when
  it reads a file matching the ADR's `paths`, and not otherwise. Its background,
  all the rest, is in [`accepted/`](accepted/) and is read only when needed:
  before changing or contradicting a rule, or when one is unclear.
  **Proposed** ADRs are one file in
  [`proposed/`](proposed/) (its list is generated while there are any);
  **superseded**, rejected and deprecated
  ones in [`superseded/`](superseded/README.md). Nothing loads those two
  folders, and agents open them only when recording an ADR (ADR-0029).
* `topics` says what a decision is about; it binds that logic in any file.
  `paths` only make it load by itself where it most likely matters.
  [`.claude/rules/adr-topics.md`](../../.claude/rules/adr-topics.md) lists the
  ADRs per topic and loads with any code, script, test or CI file, so a decision also
  reaches logic in files its `paths` do not name. `paths` have to cover the
  code a decision names; the check fails on a gap.
* A changed decision gets a new ADR that supersedes the old one, which moves
  to `superseded/` and stops loading. A decision that brings back a retired
  one needs new evidence and says so (`revives`).
* `python3 tests/adr_check.py` checks all of this (lint workflow); `--fix`
  rewrites the generated files, divides an accepted ADR and joins one that is
  retired;
  `--for FILE...` and `--topic TOPIC...` list the accepted ADRs that load for a
  file or are about a topic;
  `--history` digests the proposed and retired ones.
* New or changed decision: ask an agent to use the `/adr` skill, or start from
  its [template](../../.claude/skills/adr/template.md).

<!-- adr-index:start -->
| ADR | Decision | Background | Rules load for |
|---|---|---|---|
| [0002](../../.claude/rules/adr/0002-one-register-table-drives-every-entity.md) | One register table drives every entity | [why](accepted/0002-one-register-table-drives-every-entity.md) | `const.py`, `entity_common.py`, `{sensor,binary_sensor,switch,number,select,button}.py`, `__init__.py`, `hub_readings.py` |
| [0004](../../.claude/rules/adr/0004-home-assistant-and-pymodbus-versions-follow-home-assistant.md) | Home Assistant and pymodbus versions follow Home Assistant | [why](accepted/0004-home-assistant-and-pymodbus-versions-follow-home-assistant.md) | `manifest.json`, `hacs.json`, `requirements_test.txt`, `tests/e2e/requirements.txt`, `.github/ha-versions/Dockerfile`, `.github/dependabot.yml` |
| [0005](../../.claude/rules/adr/0005-unavailable-rather-than-stale.md) | An entity is unavailable or unknown rather than stale | [why](accepted/0005-unavailable-rather-than-stale.md) | `__init__.py`, `hub.py`, `hub_{polling,readings,writes}.py`, `entity_common.py` |
| [0006](../../.claude/rules/adr/0006-a-write-takes-or-raises-and-state-is-the-read-back.md) | A write takes or raises, and state is the unit's read-back | [why](accepted/0006-a-write-takes-or-raises-and-state-is-the-read-back.md) | `hub_writes.py`, `entity_common.py`, `{switch,number,select,climate}.py` |
| [0009](../../.claude/rules/adr/0009-verify-the-device-before-writing.md) | Verify the device is an HRDS+ before writing anything | [why](accepted/0009-verify-the-device-before-writing.md) | `identity.py`, `config_flow.py`, `const.py`, `__init__.py`, `hub_{const,readings}.py`, `scripts/hrds_parameters.py` |
| [0010](../../.claude/rules/adr/0010-headless-by-default.md) | Headless by default; PH01 and HA00 are the only settings written unasked | [why](accepted/0010-headless-by-default.md) | `{const,hub}.py`, `hub_{checks,const,polling,writes}.py`, `config_flow.py` |
| [0011](../../.claude/rules/adr/0011-no-probe-means-no-reading-and-no-target.md) | No probe means no reading and no target | [why](accepted/0011-no-probe-means-no-reading-and-no-target.md) | `hub_{const,polling,readings}.py`, `climate.py` |
| [0012](../../.claude/rules/adr/0012-operational-requests-need-the-users-go-ahead.md) | Operational requests need the user's go-ahead | [why](accepted/0012-operational-requests-need-the-users-go-ahead.md) | `hub.py`, `hub_{const,guards,writes}.py`, `{switch,climate}.py` |
| [0013](../../.claude/rules/adr/0013-integration-request-summer-by-default-winter-heating-opt-in.md) | The integration request cools in summer; winter heating is opt-in and the unit's own is reported | [why](accepted/0013-integration-request-summer-by-default-winter-heating-opt-in.md) | `const.py`, `hub_{checks,const,guards,readings,state}.py`, `{climate,select,binary_sensor,config_flow}.py` |
| [0014](../../.claude/rules/adr/0014-brine-guard-gates-starts-and-brine-never-heats.md) | On brine nothing heats, and a guard gates every start | [why](accepted/0014-brine-guard-gates-starts-and-brine-never-heats.md) | `__init__.py`, `{const,hub}.py`, `hub_{checks,const,guards,polling,readings,state}.py`, `{config_flow,binary_sensor,climate}.py` |
| [0015](../../.claude/rules/adr/0015-the-unit-runs-its-water-circuit.md) | The unit runs its water circuit; the integration only watches | [why](accepted/0015-the-unit-runs-its-water-circuit.md) | `hub_{checks,state}.py`, `installer_params.py` |
| [0016](../../.claude/rules/adr/0016-setup-lives-in-the-integration-on-child-devices.md) | Setup lives in the integration, on a linked setup device | [why](accepted/0016-setup-lives-in-the-integration-on-child-devices.md) | `const.py`, `entity_common.py`, `__init__.py`, `hub_{checks,const}.py` |
| [0017](../../.claude/rules/adr/0017-installer-menu-opt-in-never-polled.md) | The installer menu is opt-in, never polled, and never dangerous | [why](accepted/0017-installer-menu-opt-in-never-polled.md) | `installer_params.py`, `button.py`, `__init__.py`, `hub.py`, `hub_{polling,readings,writes}.py`, `const.py` |
| [0018](../../.claude/rules/adr/0018-read-in-small-blocks-and-fail-fast.md) | Read in small blocks; fail the poll on a missing reply | [why](accepted/0018-read-in-small-blocks-and-fail-fast.md) | `hub.py`, `hub_{const,polling}.py`, `scripts/diagnose_hrds.py`, `tests/sim/server.py` |
| [0019](../../.claude/rules/adr/0019-tests-run-the-real-client-against-a-simulated-unit.md) | Tests run the real client against a simulated unit; e2e only for what needs a real Home Assistant | [why](accepted/0019-tests-run-the-real-client-against-a-simulated-unit.md) | `tests/**`, `.github/workflows/{tests,e2e}.yaml` |
| [0020](../../.claude/rules/adr/0020-ci-runs-once-with-least-privilege-and-only-the-owner-merges.md) | CI runs once per change with least privilege; only the owner merges or releases | [why](accepted/0020-ci-runs-once-with-least-privilege-and-only-the-owner-merges.md) | `.github/**` |
| [0022](../../.claude/rules/adr/0022-modbus-enables-are-the-users.md) | The Modbus enables are the user's | [why](accepted/0022-modbus-enables-are-the-users.md) | `hub_{checks,const,guards,state,writes}.py`, `{climate,switch}.py` |
| [0023](../../.claude/rules/adr/0023-write-only-what-changes.md) | Write only what changes (EEPROM) | [why](accepted/0023-write-only-what-changes.md) | `hub_{const,writes}.py`, `{climate,switch,number,select}.py` |
| [0024](../../.claude/rules/adr/0024-request-switches-show-the-command-until-confirmed.md) | Request switches show the command until the unit confirms it | [why](accepted/0024-request-switches-show-the-command-until-confirmed.md) | `hub.py`, `hub_{const,polling,state,writes}.py`, `switch.py` |
| [0025](../../.claude/rules/adr/0025-climate-follows-what-the-unit-can-do-and-does.md) | The climate mode says what can make the unit act; the action says what it does | [why](accepted/0025-climate-follows-what-the-unit-can-do-and-does.md) | `climate.py`, `hub_state.py` |
| [0026](../../.claude/rules/adr/0026-renamed-keys-are-migrated.md) | A renamed or re-typed key is migrated in the entity registry | [why](accepted/0026-renamed-keys-are-migrated.md) | `__init__.py`, `translations/*.json` |
| [0027](../../.claude/rules/adr/0027-one-home-per-topic-and-evidence-for-unit-facts.md) | One home per topic; every unit fact carries its evidence | [why](accepted/0027-one-home-per-topic-and-evidence-for-unit-facts.md) | `doc/references/*.md`, `doc/*.md`, `plans/*.md`, `README.md`, `README.de.md` |
| [0028](../../.claude/rules/adr/0028-the-fan-runs-when-its-status-says-so.md) | The fan runs when its status says so: On or the run-on Wait OFF | [why](accepted/0028-the-fan-runs-when-its-status-says-so.md) | `{const,climate,hub_readings}.py` |
| [0029](../../.claude/rules/adr/0029-retired-adrs-are-history-revival-needs-new-evidence.md) | Proposed and retired ADRs are history; reviving one needs new evidence | [why](accepted/0029-retired-adrs-are-history-revival-needs-new-evidence.md) | `doc/adr/proposed/**`, `doc/adr/superseded/**`, `.claude/skills/adr/**`, `.claude/settings.json` |
| [0031](../../.claude/rules/adr/0031-release-from-a-prepared-commit.md) | Release from a prepared commit: one script prepares, CI verifies, the owner publishes a draft | [why](accepted/0031-release-from-a-prepared-commit.md) | `scripts/release.py`, `.github/workflows/release.yaml`, `.github/workflows/release-draft.yaml`, `.claude/skills/release-prep/**`, `hacs.json`, `manifest.json`, `brand/**` |
| [0032](../../.claude/rules/adr/0032-prs-record-changes-under-unreleased-and-never-set-a-version.md) | PRs record changes under Unreleased in release-notes shape and never set a version | [why](accepted/0032-prs-record-changes-under-unreleased-and-never-set-a-version.md) | `CHANGELOG.md`, `.claude/rules/changelog.md`, `scripts/release.py`, `.claude/skills/release-prep/**` |
| [0033](../../.claude/rules/adr/0033-what-the-unit-cannot-report-is-derived-or-unknown.md) | What the unit cannot report is derived or unknown, never a stand-in register | [why](accepted/0033-what-the-unit-cannot-report-is-derived-or-unknown.md) | `hub_readings.py`, `const.py` |
| [0034](../../.claude/rules/adr/0034-the-fan-is-the-units-home-assistant-reads-it.md) | The fan is the unit's; Home Assistant shows it and sets only the band | [why](accepted/0034-the-fan-is-the-units-home-assistant-reads-it.md) | `climate.py`, `config_flow.py`, `__init__.py`, `hub_{const,readings}.py`, `const.py`, `tests/sim/device.py` |
| [0035](../../.claude/rules/adr/0035-pr-test-runs-skip-when-no-code-changed.md) | A pull request that changes no code skips the test runs, and the checks still pass | [why](accepted/0035-pr-test-runs-skip-when-no-code-changed.md) | `.github/workflows/{tests,e2e}.yaml`, `.github/test-paths` |
| [0037](../../.claude/rules/adr/0037-a-bug-in-a-released-version-gets-an-issue.md) | A bug in a released version gets an issue; its fix closes it and the notes link it | [why](accepted/0037-a-bug-in-a-released-version-gets-an-issue.md) | `CHANGELOG.md`, `.claude/rules/changelog.md`, `scripts/release.py` |
| [0038](../../.claude/rules/adr/0038-plans-hold-open-work-only-and-are-deleted-when-done.md) | A plan holds open work only, shrinks as it goes and is deleted when done | [why](accepted/0038-plans-hold-open-work-only-and-are-deleted-when-done.md) | `plans/*.md`, `.claude/skills/new-plan/**`, `tests/plans_check.py` |
| [0039](../../.claude/rules/adr/0039-a-service-tool-may-restore-parameters-when-the-owner-applies-it.md) | A service tool outside the integration may restore parameters, only when the owner applies it | [why](accepted/0039-a-service-tool-may-restore-parameters-when-the-owner-applies-it.md) | `scripts/{diagnose_hrds,hrds_load,hrds_parameters,hrds_registers}.py`, `identity.py` |
| [0040](../../.claude/rules/adr/0040-register-facts-have-one-home-and-copies-are-checked.md) | Register facts have one home, and every copy that remains is checked | [why](accepted/0040-register-facts-have-one-home-and-copies-are-checked.md) | `const.py`, `installer_params.py`, `registers.py`, `doc/references/MODBUS_REGISTERS*.md`, `tests/register_doc.py`, `tests/wiring_check.py`, `tests/sim/registers.py`, `scripts/{diagnose_hrds,hrds_load,hrds_parameters,hrds_registers}.py` |
| [0041](../../.claude/rules/adr/0041-a-load-program-writes-only-allowed-configuration-parameters.md) | A load program writes only allowed configuration parameters | [why](accepted/0041-a-load-program-writes-only-allowed-configuration-parameters.md) | `scripts/{hrds_load,hrds_parameters,hrds_registers}.py`, `installer_params.py` |
| [0042](../../.claude/rules/adr/0042-registers-the-hrds-does-not-use-are-documented-apart-and-are-no-entities.md) | Registers the HRDS+ does not use are documented apart and are no entities | [why](accepted/0042-registers-the-hrds-does-not-use-are-documented-apart-and-are-no-entities.md) | `const.py`, `installer_params.py`, `doc/references/MODBUS_REGISTERS*.md`, `__init__.py` |
| [0043](../../.claude/rules/adr/0043-the-behaviour-page-explains-the-unit-and-marks-what-is-not-understood.md) | The behaviour page explains the HRDS+, and what is seen but not understood stays marked | [why](accepted/0043-the-behaviour-page-explains-the-unit-and-marks-what-is-not-understood.md) | `doc/references/UNIT_*.md`, `doc/images/unit/*.svg` |
| [0044](../../.claude/rules/adr/0044-every-issue-has-exactly-one-type.md) | Every issue has exactly one type: Bug, Feature or Task | [why](accepted/0044-every-issue-has-exactly-one-type.md) | `.github/ISSUE_TEMPLATE/*.yml`, `.claude/skills/issue/**`, `.github/REPO_SETTINGS.md` |
| [0045](../../.claude/rules/adr/0045-the-evaporator-setpoint-is-written-only-with-a-request.md) | The evaporator setpoint is written only with a request, when the user turned that on | [why](accepted/0045-the-evaporator-setpoint-is-written-only-with-a-request.md) | `__init__.py`, `hub.py`, `hub_writes.py`, `const.py`, `{switch,number,climate,entity_common}.py` |
| [0046](../../.claude/rules/adr/0046-rules-load-by-path-their-background-on-demand.md) | An ADR's rules load by path, its background is read on demand | [why](accepted/0046-rules-load-by-path-their-background-on-demand.md) | `doc/adr/*.md`, `doc/adr/accepted/*.md`, `.claude/rules/adr/*.md`, `.claude/rules/adr-topics.md`, `.claude/skills/adr/**`, `tests/adr_check.py`, `tests/test_adr_check.py`, `**/CLAUDE.md` |
| [0047](../../.claude/rules/adr/0047-the-entity-reference-is-the-text-home-assistant-shows.md) | The entity reference is the text Home Assistant shows, and is checked | [why](accepted/0047-the-entity-reference-is-the-text-home-assistant-shows.md) | `const.py`, `entity_common.py`, `installer_params.py`, `translations/*.json`, `doc/entity-reference.md` |
| [0048](../../.claude/rules/adr/0048-documents-name-a-register-by-its-full-name.md) | Documents name a register by its full name, as a link | [why](accepted/0048-documents-name-a-register-by-its-full-name.md) | `doc/*.md`, `doc/references/*.md`, `plans/*.md`, `README.md`, `README.de.md`, `CHANGELOG.md`, `tests/register_doc.py`, `tests/wiring_check.py` |

Not in force and not loaded; read only when recording an ADR (ADR-0029): [superseded (7)](superseded/README.md).
<!-- adr-index:end -->
