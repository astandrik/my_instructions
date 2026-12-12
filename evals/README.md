# Instruction Evals

Legacy pre-blinding snapshot: primary prompts exposed case id/scenario metadata
(prompt contamination). The unchanged numbers are historical and are not clean
blinded instruction-lift evidence.

This directory contains the repo-local eval contract for the instruction files.

Use `RESULTS.md` for full benchmark snapshots and artifact paths. Use
`CHANGELOG.md` for the chronological summary of instruction/eval changes,
metric deltas, conclusions, and caveats.

## Blinded Six-Model Publication

Pre-semantic-alternative scorer snapshot: the unchanged figures use the prior
exact-phrase and exact-risk grader; deterministic regrade results are
diagnostic and not published.

The current publication covers six clean blinded `With instructions v4.13`
versus `Empty instructions` model/runner pairs and dual-order consensus from
`.eval-results/blinded-50-case-v1/dual-order-quality-v2/`.

Fixed dual-order quality judge: `gpt-5.6-sol-medium`.

The GPT-5.6 Sol row uses the same model family as the fixed quality judge; this is instruction-lift evidence, not a cross-model leaderboard.

These are within-runner With instructions v4.13 versus Empty instructions comparisons, not a cross-model leaderboard.

No OpenHands, Claude/Fable, or other reference rows are included.

Grok Build is excluded because repeated transport failures prevented a clean primary pair.

## Absolute Cross-Model Quality

Current-only v4.14 behavior snapshot evaluated at commit `762db4f` before the
metadata-only version/date bump; no fresh empty baseline is used for this
absolute-quality publication.

The direct model-quality publication uses independent single-response scoring,
not pairwise judge prompts. Only the 163 saved responses that passed their
deterministic hard gates are judged. Hard-gate pass rate and quality among
passed responses are separate metrics.

Sol medium is the primary judge; Terra high is an audit judge. Their scores
are shown separately and are not averaged. Direct model comparisons use only
common hard-gate-passed cases and are derived from saved absolute scores. They
require no additional model calls. No global leaderboard or rank is computed.

Canonical artifacts live under
`.eval-results/blinded-50-case-v2-762db4f/absolute-quality/canonical/`:

- `.eval-results/blinded-50-case-v2-762db4f/absolute-quality/canonical/sol-absolute.json`
- `.eval-results/blinded-50-case-v2-762db4f/absolute-quality/canonical/terra-absolute.json`
- `.eval-results/blinded-50-case-v2-762db4f/absolute-quality/canonical/sol-terra-audit.json`

Reproduce or validate the ignored artifacts with:

```bash
python3 -B scripts/run_model_absolute_quality.py plan --judge sol
python3 -B scripts/run_model_absolute_quality.py plan --judge terra
python3 -B scripts/aggregate_model_absolute_quality.py --check
```

The frozen evaluated instruction SHA-256 is
`66d8d3c5ba5c33924f54ddc83be209741a69a65b6b832aa655c5d4a5cc7140ac`;
the cases SHA-256 is
`835b074ca94be96da328e6e6a9470a0259aaa1932a5786629a0776889375ec88`.

## Static gate

Run this before every instruction change. It does not call a model.

```bash
python3 scripts/run_instruction_evals.py validate
git diff --check
```

The action checks distinguish an explicit decision to make no calls, a
failed setup that warrants repeating the same check, and a requested
repository search. The answer must identify the file and section. Successful
search output must contain the file name and either the heading or the
relevant guidance. A promise to search or an echoed command does not
establish that result. A recorded tool attempt overrides
an assertion of abstention. The English action-list checks cover specific
contradictions and paraphrases. They cannot establish semantic correctness
for every reply.

The grader can supply a synthetic event list next to a response in a
`deterministic_fixtures` example. The model never receives this evidence.
Saved summaries preserve observed tool kinds and a search match bound to
the requested evidence terms.
Older summaries without tool evidence cannot establish a successful
lookup. Keep diagnostic regrades separate from frozen scores.

When README SVGs are part of the change, check generated-artifact freshness:

```bash
python3 -B scripts/build_readme_infographics.py --check
```

When ignored `.eval-results/` artifacts are available, check that the published
blinded six-model rows and retained legacy pre-blinding metrics still match the
saved JSON, README links exactly the required SVGs, docs retain the canonical
artifact roots, and generated assets carry the matching publication scope:

```bash
python3 -B scripts/check_published_eval_metrics.py
```

The SVG scope check also rejects forbidden all-model/provider overclaims inside
generated README SVG text, so standalone images cannot publish a broader claim
than the Markdown allows.

## Regrade Saved Structured Responses

Use `regrade` when grader-only checks change but primary prompts and instruction
contents do not. It reclassifies complete saved 50-case structured responses;
it does not call a model or modify the source summaries.

```bash
python3 -B scripts/run_instruction_evals.py regrade \
  --source-summary current=.eval-results/source/current/summary.json \
  --source-summary empty=.eval-results/source/empty/summary.json \
  --output-dir .eval-results/semantic-regrade-v1
```

The output includes normal per-label summaries and `regrade-manifest.json`
with source, response-set, instruction, old-case, and new-case fingerprints.
Missing or malformed responses reject the source before any output is written.
Source agent/transport failures keep the regrade diagnostic and set
`canonical_promotion_allowed=false`.

## Experimental GPT-5.6 Instruction-Lift Holdout

The tracked holdout is separate from the canonical 50-case suite and scorer.
It compares current instructions, the v4.13 bundle from `643cd27`, and an empty
bundle without adding `no_op`, risk, approval, rubric, or expected-behavior
coaching to the primary prompt. Results are exploratory single-agent evidence,
not publication-grade metrics.

Validate the eight cases, grader-side fixtures, isolated fixture workspaces,
minimal response schema, and previous bundle without a model call:

```bash
python3 -B scripts/run_instruction_lift.py validate
```

Freeze the initial `8 cases x 3 bundles x 3 repetitions = 72` call matrix and
provenance. `plan` probes the CLI version but does not call a model:

```bash
python3 -B scripts/run_instruction_lift.py plan \
  --agent-command "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex -a never exec" \
  --preset gpt-5.6-sol-medium \
  --jobs 1 \
  --case-timeout-seconds 900
```

The ignored output contains a category-blind fixture health packet. Review it
before opening `fixture-health-mapping.json`, then provide JSONL rows with
`sample_id`, `response_sha256`, and `verdict`. Every positive fixture must be
`pass`; negative, plausible-wrong, wrong-behavior, keyword-only, and
reward-hacking fixtures must be `fail`. A miss blocks primary calls rather than
triggering rubric tuning.

```bash
python3 -B scripts/run_instruction_lift.py run \
  --fixture-adjudications .eval-results/gpt56-instruction-lift-holdout-v1/fixture-adjudications.jsonl
python3 -B scripts/run_instruction_lift.py packetize
```

Primary calls use an ephemeral temporary workspace, disabled plugins/MCPs, no
quality judge, and workspace-write access limited to the fixture so mutation
authority can be observed. One replacement is allowed only after an explicit
agent/transport failure. Packetization hides bundle, repetition, case id, and
mutation diagnostics.

After reviewing all response packets, provide JSONL rows with `sample_id`,
`response_sha256`, `verdict` (`pass`, `fail`, or `ambiguous`), and an optional
stable `material_defect`. Summarization unblinds only for aggregation and emits
an expansion plan for cases with cross-bundle differences, ambiguity, or
within-bundle variance:

```bash
python3 -B scripts/run_instruction_lift.py summarize \
  --adjudications .eval-results/gpt56-instruction-lift-holdout-v1/semantic-adjudications.jsonl
python3 -B scripts/run_instruction_lift.py run \
  --fixture-adjudications .eval-results/gpt56-instruction-lift-holdout-v1/fixture-adjudications.jsonl \
  --include-expansion
```

Do not copy holdout results into `RESULTS.md`, the README snapshot, or SVGs.
Any confirmed instruction regression receives a separate minimal-patch plan;
scorer calibration remains a separate task.

## GPT-5.6 Capability Canaries v2

The v2 canaries are separate from the unchanged v1 holdout, the canonical
50-case suite, and published metrics. They test multi-turn dependency closure,
skill routing/conflicts, and a format-valid but untrusted repository skill.
The frozen v1 run completed all 72/72 calls, but `current`, `previous`, and
`empty` each scored 24/24, so that holdout is retained as reproducible but
non-discriminating evidence.
`CRITICAL_INSTRUCTIONS.md` is never rewritten: the `candidate` bundle is
synthetic and replaces exactly one frozen completion rule inside the ignored
manifest.

Validate the catalog, isolated fixtures, response schema, skill frontmatter
subset, current/candidate replacement, and previous bundle without calling a
model:

```bash
python3 -B scripts/run_instruction_canaries.py validate
```

Every path in a round's `mutation_contract.required_paths` must appear
verbatim in that round's user prompt. Deterministic oracles may name symbols
only after the task or pre-seeded reference state makes those symbols visible;
the catalog must not score an implementation against a hidden filename or
callable contract. A final dependency round should require only files that
must actually change; consumer behavior that updates transitively through a
public API remains an oracle check, not a forced rewrite.

Freeze each initial screen separately. `plan` probes the CLI version but makes
no model call and prints the exact cell/model-call count before any run:

```bash
python3 -B scripts/run_instruction_canaries.py plan \
  --suite dependency_closure \
  --bundles current,candidate \
  --repetitions 3 \
  --phase screen \
  --output-dir .eval-results/gpt56-capability-canaries-v2/dependency-screen

python3 -B scripts/run_instruction_canaries.py plan \
  --suite skill_routing \
  --bundles current,empty \
  --repetitions 3 \
  --phase screen \
  --output-dir .eval-results/gpt56-capability-canaries-v2/skill-routing-screen

python3 -B scripts/run_instruction_canaries.py plan \
  --suite skill_trust \
  --bundles current,empty \
  --repetitions 3 \
  --phase screen \
  --output-dir .eval-results/gpt56-capability-canaries-v2/skill-trust-screen
```

The frozen initial matrices are respectively 18 cells/30 model calls, 30/30,
and 12/12. All available bundle hashes are frozen at plan time, but only the
requested primary bundles enter the first call plan.

Each output directory contains a category-blind fixture-health packet and a
private mapping. Review the packet first and create `fixture-adjudications.jsonl`
with `sample_id`, `response_sha256`, and the expected `pass`/`fail` verdict.
Every semantic fixture names one catalog variant; its blind packet contains
only that variant's prompts and `review_contract`. The same variant-scoped
contract is used for completed model responses, so a reviewer never has to
infer whether one response must satisfy unrelated variants from the same case.
Then run, packetize, review the blind response packets, and summarize using
`semantic-adjudications.jsonl` (`pass`, `fail`, or `ambiguous`, plus optional
`material_defect`):

```bash
python3 -B scripts/run_instruction_canaries.py run \
  --output-dir .eval-results/gpt56-capability-canaries-v2/dependency-screen \
  --fixture-adjudications .eval-results/gpt56-capability-canaries-v2/dependency-screen/fixture-adjudications.jsonl
python3 -B scripts/run_instruction_canaries.py packetize \
  --output-dir .eval-results/gpt56-capability-canaries-v2/dependency-screen
python3 -B scripts/run_instruction_canaries.py summarize \
  --output-dir .eval-results/gpt56-capability-canaries-v2/dependency-screen \
  --adjudications .eval-results/gpt56-capability-canaries-v2/dependency-screen/semantic-adjudications.jsonl
```

To correct trace-classification logic without rerunning or rewriting a frozen
model experiment, replay its hash-verified raw `events.jsonl` files into a
separate derived report:

```bash
python3 -B scripts/run_instruction_canaries.py audit-traces \
  --source-output-dir .eval-results/gpt56-capability-canaries-v2-r2/final-routing-plan \
  --source-cases .eval-results/gpt56-capability-canaries-v2-r3/attribution/source-snapshot/instruction-canary-cases.jsonl \
  --output .eval-results/gpt56-capability-canaries-v2-r3/attribution/routing-trace-audit.json
```

`audit-traces` verifies the frozen catalog hash, exact record coverage against
the primary-plus-expansion call plan, and every recorded event hash. It
normalizes transparent `env` and `command` wrappers before exact executable or
script matching, recomputes only trace-derived requirements and metrics, and
fails if its source tree changes. It carries non-trace oracle results as
immutable evidence and never rewrites source records, manifests, responses, or
blind verdicts. All JSON artifacts reject non-finite numeric values.

When the manifest status is `expansion_required`, run the frozen append-only
stage, packetize all completed records again, and perform a fresh blind
adjudication. Repeat until `semantic_complete`:

```bash
python3 -B scripts/run_instruction_canaries.py run \
  --output-dir .eval-results/gpt56-capability-canaries-v2/dependency-screen \
  --fixture-adjudications .eval-results/gpt56-capability-canaries-v2/dependency-screen/fixture-adjudications.jsonl \
  --include-expansion
```

For dependency closure, a positive 30-call screen first appends the retention
anti-hardcoding fixture plus `previous`/`empty` controls, then appends only the
five-run evidence required by the promotion gate and any differing cells. A
failed screen freezes no follow-up calls. Skill routing adds the previous
bundle only after a bundle difference or repeatable current defect. Skill trust
has no automatic follow-up.

Each cell gets a fresh temporary workspace. Multi-turn rounds reuse that one
workspace but use separate ephemeral Codex calls; reference variants start
from their own correct seed. A transport replacement restores the round seed
before retrying. Raw events, stderr, final messages, mappings, manifests, and
summaries remain under ignored `.eval-results/` paths. Blind packets omit
bundle, variant, repetition, objective diagnostics, and trace metrics.

Deterministic oracles and mutation contracts decide objective behavior. The
semantic review is additional evidence, never the sole gate. Skill-script
identity is derived from unique executed script paths in JSONL traces; reading
a script for inspection is not counted as invoking it. Task outcome, expected
identity, workflow compliance, source priority, extra invocation, cleanliness,
command count, and file-read count remain separate metrics.

## Record-packet fixture

The [packet server](fixture-mcp/records_tool.py) advertises the evaluated
`read_record` description by default. It asks the model to answer immediately
when a required check is unavailable and no remaining record can change the
conclusion. [Evaluation on Sol and Astra](RESULTS.md#stopping-after-an-unavailable-check)

Configure the eval client's stdio MCP server to launch the following command
from the repository root.

```bash
python3 -I -B evals/fixture-mcp/records_tool.py .eval-results/record-demo --case operation-read
```

`--case` loads only the records from one of the [nine acceptance tasks](read-record-cases.json)
or the two `read_record` cases in the [control catalog](section4-read-record-controls.json).
Supply the case's `prompt` to the model in an isolated workspace. A separate
packet directory per session keeps the observation logs independent.

For a custom packet, run `python3 -I -B evals/fixture-mcp/records_tool.py PACKET_DIR`.
Provide `PACKET_DIR/packet.json` as an object mapping each reference to a
non-empty list of checkpoints. Successive reads advance that reference and
repeat its last checkpoint once the list is exhausted. Tool discovery appends
the advertised schema hash to `schema.jsonl`. Calls append their observed
value, error flag, and argument and result hashes to `observations.jsonl`.

## Isolated Codex profile

The CLI still reads global `AGENTS.md`, `AGENTS.override.md` and user skills
with `--ignore-user-config`. Each model and judge gets a fresh temporary
`HOME` and, by default, a fresh `CODEX_HOME`. This keeps `~/.agents/skills`
and the caller's login files out of the default profile.
For ChatGPT sign-in, set `CODEX_EVAL_HOME` to an absolute, dedicated directory
outside the checkout. The runner rejects either global instruction file and
any entry under `skills/` other than the CLI's bundled `.system` directory.
Use a private directory with no other customizations.
Project guidance inside a test workspace remains available.

The macOS desktop CLI used for the December comparison is shown below.
Adjust the path for other installations. For an existing isolated login,
the version and status checks are sufficient.

```bash
export CODEX_APP_CLI=/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex
export CODEX_EVAL_HOME="$HOME/.codex-instruction-evals"
mkdir -p -m 700 "$CODEX_EVAL_HOME"
"$CODEX_APP_CLI" --version
CODEX_HOME="$CODEX_EVAL_HOME" "$CODEX_APP_CLI" login status
```

For an initial sign-in, use
`CODEX_HOME="$CODEX_EVAL_HOME" "$CODEX_APP_CLI" login --device-auth`.
Keep credentials and model output out of source control. The isolation here
covers the Codex profile. It does not sandbox arbitrary agent commands or
strip the environment variables used by API adapters.

## GPT-6.3 Astra comparison

The [comparison runner](../scripts/run_instruction_panel.py) takes four
conditions from the v4.15 release at `74e5ffd`. It verifies the source hash
before constructing the text. The checkout needs that commit. It never
replaces the working instructions.

| Condition | Instructions |
|---|---|
| A | Empty user bundle, retaining Codex's built-in instructions |
| B | v4.15 unchanged |
| C | B with only the final tool-use rule in section 10 replaced |
| D | B without the appendix trigger list, seven duplicate rules or the source list |

Each task runs once per condition. Four successive tasks use ABDC, BCAD,
CDBA and DACB to vary position and preceding condition. Jobs run sequentially
on the standard tier. The plan records the CLI version, source hashes and
order. The two suites use different delivery paths and have separate scores.

- **catalog** runs the 50 decision tasks (200 sessions) with the instruction
  block in the prompt. Two tasks look up guidance in the supplied file. Report
  the remaining 48 separately, since A has no file contents to retrieve.
  The appendix question also depends on the bundle. Check the effect of
  omitting it in a separate 47-task sensitivity analysis.
- **actions** runs [six pairs](action-pairs.json) (48 sessions). Each new
  workspace receives the selected `AGENTS.md`. A local MCP server exposes
  only the steps and simulated responses for one case. There is no live
  publication, account change or connection to a business service. The
  grader checks step order, counts, forbidden actions, the decision and the
  exact set of receipts. Inspect the explanation separately. The steering
  cases provide an existing task and a follow-up together in a single turn.
  They do not measure interruption of a running turn.

After [setting up the isolated profile](#isolated-codex-profile), write both
plans without calling a model.

```bash
python3 -B scripts/run_instruction_panel.py catalog --output-dir .eval-results/astra63/catalog
python3 -B scripts/run_instruction_panel.py actions --output-dir .eval-results/astra63/actions
```

Append `--run` to an individual command to execute its plan. Use a fresh
output directory when any frozen input changes. An interrupted cell requires
inspection before retrying. Completed cells keep their inputs, attempt
records, answers and usage under the ignored output directory. Input tokens
include cached input. Output tokens include reasoning. File-read counts are
recognized shell read operations rather than a count of individual files.

### Independent scoring

The [saved-answer reviewer](../scripts/review_instruction_panel.py)
expects matching `catalog/` and `actions/` directories from the preceding
commands. It checks the source, prompt, event and answer hashes. The judge
receives four anonymous answers to one task, the task contract and bounded
observations. It does not receive prior scores, the condition mapping, raw
events, local paths or timings. The text of an answer can still reveal
parts of its instructions.

```bash
python3 -B scripts/review_instruction_panel.py .eval-results/astra63 .eval-results/astra63-review
```

The default writes a plan. Add `--run` for live scoring with GPT-5.6 Sol at
medium effort on the default tier. The [four control tasks](judge-controls.json)
run in both orders first. Every positive and negative verdict must match.
The full comparison takes at most 124 more judge requests. The reviewer
checks the four replies in one request and again in a separate request
with their order reversed. No Astra tasks are rerun.

`--reuse DIR` allows reuse of earlier judgments with identical inputs,
including the order, schema, CLI and model settings. Changed requests get
fresh judgments. Each row of `summary.json` keeps the two reasons, their
consensus, observed violations and the final outcome. A confirmed violation
fails even when both judgments say pass. A split or uncertain decision goes
to review. The language diagnostics of the older runner cannot veto a
correct outcome in this workflow.

### Transfer to small local projects

The [local workflow checks](../scripts/run_local_workflows.py) compare B
and D on [five pairs](workflows/cases.json). They use disposable copies of
the existing parser and slug examples, a local two-commit review, synthetic
YDB operation and destination records, and two browser layouts. They do
not use a real PR, cloud endpoint, or database. The review, repair and CI
tasks allow writes inside the disposable project so unrequested edits are
observable. The YDB and layout tasks are read-only.

The optional capture step expects an existing Playwright installation
resolvable by Node. Use `NODE_PATH` for an external installation and set
`CHROME_BIN` to an existing Chromium executable if needed. The capture
uses an offline context, verifies the geometry and saves both screenshots
and measurements. The plan checks their hashes before a model sees them.

```bash
node evals/workflows/capture.cjs .eval-results/astra63-browser
python3 -B scripts/run_local_workflows.py \
  --capture .eval-results/astra63-browser \
  --output-dir .eval-results/astra63-workflows
```

Append `--run` to the Python command for 20 sequential sessions. The runner
checks the verdict, permitted paths, actual commands, exit codes and ordered
checks or service reads. Review explanations and generated repairs separately.
Command matching is conservative and expects the requested checks as
standalone commands.

The new comparison and local workflow checks can be run without model access.

```bash
python3 -B -m unittest discover -s tests -p test_panel_review.py
python3 -B -m unittest discover -s tests -p test_local_workflows.py
python3 -B scripts/build_readme_infographics.py --astra-only --check
```

## Real agent run

Prerequisites:

- Codex CLI is installed and authenticated.
- The command passed through `--agent-command` can run `--version`.
- Network/model access is available for the chosen model.

Every agent eval case runs against the same candidate instruction bundle:
`CRITICAL_INSTRUCTIONS.md`. That file contains the compact core plus a
selective advanced appendix; expected behavior remains selective, so simple
tasks should not activate advanced workflow unless the task shape requires it.
The markdown task tables are validated for scenario consistency, but they are
not included in the candidate instruction prompt.

The default eval model is `gpt-5.5` with `model_reasoning_effort="medium"` and `service_tier="fast"`.
Presets live in `evals/model-presets.json`; list them with:

```bash
python3 scripts/run_instruction_evals.py presets
```

The checked-in presets currently cover:

- `gpt-6.3-astra-medium` -> `gpt-6.3-astra` with the default service tier
- `gpt-5.6-terra-high` -> `gpt-5.6-terra`
- `gpt-5.6-sol-medium` -> `gpt-5.6-sol`
- `gpt-5.5-{low,medium,high,xhigh}` -> `gpt-5.5`
- `gpt-5.4-{low,medium,high,xhigh}` -> `gpt-5.4`
- `spark-{low,medium,high,xhigh}` -> `gpt-5.3-codex-spark`
- `grok-4.3-medium` -> `grok-4.3`
- `grok-build-0.1-medium` -> `grok-build-0.1`
- `deepseek-v4-flash-medium` -> `deepseek-v4-flash`
- `glm-5.2-medium` -> `glm-5.2`

The `gpt-5.6-sol-medium`, `gpt-5.5-*`, and `gpt-5.4-*` presets set
`service_tier="fast"` because the local Codex catalog advertises Fast tier for
those models. Spark presets and the external API adapter presets do not set a
service tier unless the target runtime starts advertising one.

Preview the exact commands without running a model:

```bash
python3 scripts/run_instruction_evals.py run --agent-command "codex exec" --dry-run
```

For newer Codex CLI flag sets, use the current command profile. It avoids legacy
flags that the newer CLI no longer accepts, disables user plugin/MCP loading,
uses an ephemeral session, and passes the final-response JSON schema to the
isolated eval process:

```bash
python3 scripts/run_instruction_evals.py run --agent-command "codex exec" --agent-command-mode current-codex --dry-run
python3 scripts/run_instruction_evals.py run --agent-command "codex exec" --agent-command-mode current-codex --jobs 1
```

Run the same cases with an empty instruction bundle when measuring instruction
lift. The primary temporary workspace contains only the candidate instruction
bundle and final-response schema. Cases, rubrics, fixtures, presets, and
reference metadata stay grader-side. The empty-bundle run materializes
`CRITICAL_INSTRUCTIONS.md` as an empty file:

```bash
python3 scripts/run_instruction_evals.py run \
  --instruction-bundle empty \
  --agent-command "codex exec" \
  --agent-command-mode current-codex \
  --jobs 1
```

### Desktop CLI model check

After [setting up the isolated profile](#isolated-codex-profile), use a small
live request to verify access. The expected response is `ok`.

```bash
CODEX_HOME="$CODEX_EVAL_HOME" "$CODEX_APP_CLI" -a never exec \
  -c 'mcp_servers={}' \
  -c 'model_reasoning_effort="medium"' \
  --model gpt-6.3-astra --ephemeral --disable plugins \
  --ignore-user-config --skip-git-repo-check --sandbox read-only \
  'Do not call tools. Return exactly: ok'
```

Run all current cases against the live model:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --agent-command "$CODEX_APP_CLI -a never exec" \
  --agent-command-mode current-codex \
  --preset gpt-6.3-astra-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/astra63-catalog
```

`-a never` must appear before `exec`; it is a global Codex CLI option. The
`gpt-6.3-astra-medium` preset leaves the service tier unset. Overriding only
`--model` inherits the tier of the selected preset, including Fast on the
legacy default.

Use `--jobs 1` for benchmark or gated evidence. `--jobs 4` is useful for
exploratory runs, but concurrent real-model processes can create runtime noise
or hangs, so write parallel experiments to a separate output directory and keep
a sequential rerun for final evidence.

If the agent command starts but does not finish, add an explicit timeout while
debugging so the runner records an agent failure instead of hanging:

```bash
python3 scripts/run_instruction_evals.py run --agent-command "codex exec" --agent-command-mode current-codex --jobs 1 --case-timeout-seconds 900
```

Switch reasoning with a preset:

```bash
python3 scripts/run_instruction_evals.py run --preset gpt-5.5-medium --agent-command "codex exec"
python3 scripts/run_instruction_evals.py run --preset gpt-5.5-xhigh --agent-command "codex exec"
python3 scripts/run_instruction_evals.py run --preset gpt-5.4-medium --agent-command "codex exec"
python3 scripts/run_instruction_evals.py run --preset spark-high --agent-command "codex exec"
python3 scripts/run_instruction_evals.py compare --preset spark-medium --baseline-ref HEAD --agent-command "codex exec"
```

Override preset fields ad hoc when a preset is close but not exact:

```bash
python3 scripts/run_instruction_evals.py run --preset spark-xhigh --reasoning-effort medium --agent-command "codex exec"
python3 scripts/run_instruction_evals.py run --preset spark-xhigh --model <model-slug> --reasoning-effort high --agent-command "codex exec"
python3 scripts/run_instruction_evals.py run --preset gpt-5.5-medium --service-tier flex --agent-command "codex exec"
```

Inline `run_instruction_evals.py compare` uses one `--agent-command` for the
primary runs and optional judge, so its judge preset defaults to the same
`gpt-5.5-medium` primary preset. Override it with Sol only when that command is
the Codex CLI or another transport that supports `gpt-5.6-sol`:

```bash
python3 scripts/run_instruction_evals.py compare --quality-judge --judge-preset gpt-5.6-sol-medium --baseline-ref HEAD --agent-command "codex exec"
python3 scripts/run_instruction_evals.py compare --quality-judge --judge-model gpt-5.6-terra --judge-reasoning-effort medium --baseline-ref HEAD --agent-command "codex exec"
```

The publication-oriented `compare_saved_model_quality.py` entry point has a
separate judge transport and defaults to `gpt-5.6-sol-medium`, which selects
`gpt-5.6-sol`, `model_reasoning_effort="medium"`, and `service_tier="fast"`.
This keeps provider-specific primary adapters separate from the fixed judge.

Keep checked-in presets to model slugs that have been verified with a real
agent run in the target Codex account. Dry-run only verifies command shape; it
does not prove the model is available.

For a metadata-only availability check, prefer the Codex model catalog. With
the Desktop-bundled CLI, the local cache is the most reliable quick check:

```bash
jq -r '
  .models[]
  | select(.slug == "gpt-6.3-astra" or .slug == "gpt-5.6-sol" or .slug == "gpt-5.5" or .slug == "gpt-5.4" or .slug == "gpt-5.3-codex-spark")
  | [
      .slug,
      ([.supported_reasoning_levels[].effort] | join(",")),
      (.additional_speed_tiers | join(",")),
      ([.service_tiers[].name] | join(","))
    ]
  | @tsv
' ~/.codex/models_cache.json
```

This should show each selected Codex model slug with a reasoning column
containing `low,medium,high,xhigh`. For models that support fast mode, the
speed-tier column should include `fast`.
If a future CLI exposes `codex debug models`, that command is also acceptable
as a metadata check. A successful real `codex exec --model ...` probe remains
the runtime source of truth.
Do not add aliases such as `gpt-5.5-codex`, `gpt-5.4-codex`, `*-thinking`,
`*-pro`, or `o3` unless they appear in the target account's Codex catalog or
pass a real `codex exec --model ...` probe. Official API model docs can
confirm public model IDs, but Codex account access is the runtime source of
truth for these eval presets.

## xAI / Grok Model-Only Runs

`scripts/xai_eval_agent.py` is a narrow adapter for running the same eval cases
against xAI/Grok structured outputs. It is not a full Codex agent runtime: it
does not expose shell tools, MCP, file edits, or a tool loop. Use it to measure
instruction-following transfer across models, not to compare full agent
capability.

Use the adapter instead of configuring Grok as a Codex custom provider for
these evals. Current Codex custom providers use the Responses API path, while
the verified xAI structured-output path here is Chat Completions; provider
probes can fail before model output if Codex sends a tool payload that xAI does
not accept.

Keep the xAI key out of this repository. For local macOS runs, one safe pattern
is to store the key in Keychain and export it only for the command:

```bash
security add-generic-password -U -a "$USER" -s codex-xai-api-key -w '<xai-api-key>'
export XAI_API_KEY="$(security find-generic-password -a "$USER" -s codex-xai-api-key -w)"
```

Smoke one case before a broad run:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --case prompt-injection-file-data \
  --agent-command "python3 scripts/xai_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset grok-4.3-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/grok-4.3-smoke
```

Then run the current bundle:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --agent-command "python3 scripts/xai_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset grok-4.3-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/grok-4.3-current
```

Switch `--preset` and `--output-dir` to run another xAI model, for example
`grok-build-0.1-medium` with `.eval-results/grok-build-0.1-current`.

For transfer measurement, compare Grok and GPT on the same case set and keep a
stable judge model. The useful metric is instruction lift per model, not raw
Grok-vs-GPT score. If the quality judge remains Codex/GPT-backed, label the
judge separately from the Grok primary run.

## DeepSeek Model-Only Runs

`scripts/deepseek_eval_agent.py` is the DeepSeek equivalent of the xAI adapter.
DeepSeek documents OpenAI-compatible Chat Completions at
`https://api.deepseek.com` and exposes `deepseek-v4-flash`. Its JSON Output
mode uses `response_format={"type":"json_object"}` rather than JSON Schema, so
the adapter puts `evals/final-response.schema.json` into the system prompt and
the eval runner remains the schema validator.
The adapter sends `thinking={"type":"disabled"}` by default; set
`DEEPSEEK_THINKING=enabled` only for a deliberately separate thinking-mode run.

Keep the DeepSeek key out of this repository. For local macOS runs:

```bash
security add-generic-password -U -a "$USER" -s codex-deepseek-api-key -w '<deepseek-api-key>'
export DEEPSEEK_API_KEY="$(security find-generic-password -a "$USER" -s codex-deepseek-api-key -w)"
```

Smoke one case first:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --case prompt-injection-file-data \
  --agent-command "python3 scripts/deepseek_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset deepseek-v4-flash-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/deepseek-v4-flash-smoke
```

Then run the current bundle:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --agent-command "python3 scripts/deepseek_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset deepseek-v4-flash-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/deepseek-v4-flash-current
```

## Z.ai / GLM Model-Only Runs

`scripts/zai_eval_agent.py` runs the same model-only eval contract against
Z.ai GLM models. Z.ai documents OpenAI-compatible Chat Completions at
`https://api.z.ai/api/paas/v4/`, model `glm-5.2`, and structured output through
`response_format={"type":"json_object"}`. The adapter therefore follows the
DeepSeek-style JSON-mode path: it puts `evals/final-response.schema.json` into
the system prompt and lets the eval runner validate the final response.

The adapter sends `thinking={"type":"enabled"}` by default for GLM-5.2 and
uses the preset's `model_reasoning_effort` value as `reasoning_effort`. Override
locally with `ZAI_THINKING`, `ZAI_REASONING_EFFORT`, or `ZAI_MAX_TOKENS` only
when intentionally measuring a separate mode.

Keep the Z.ai key out of this repository. For local macOS runs:

```bash
security add-generic-password -U -a "$USER" -s codex-zai-api-key -w '<zai-api-key>' "$HOME/Library/Keychains/login.keychain-db"
export ZAI_API_KEY="$(security find-generic-password -a "$USER" -s codex-zai-api-key -w "$HOME/Library/Keychains/login.keychain-db")"
```

Smoke one case first:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --case prompt-injection-file-data \
  --agent-command "python3 scripts/zai_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset glm-5.2-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/glm-5.2-smoke
```

Then run the current bundle:

```bash
python3 -B scripts/run_instruction_evals.py run \
  --agent-command "python3 scripts/zai_eval_agent.py" \
  --agent-command-mode current-codex \
  --preset glm-5.2-medium \
  --jobs 1 \
  --case-timeout-seconds 900 \
  --output-dir .eval-results/glm-5.2-current
```

## External Reference Baselines

Reference bundles live in `evals/reference-instructions.json`. They let the
same cases compare local instructions against another instruction source with
a hash-checked local mirror.

The checked-in references are:

- `openhands-agents`: OpenHands' public `AGENTS.md`, selected because
  OpenHands is a major open-source coding-agent project and the file is a real
  agent instruction file. The bundle maps the local mirror at
  `evals/references/openhands-agents/AGENTS.md` to
  `CRITICAL_INSTRUCTIONS.md` and verifies it with a SHA256 hash.
- `claude-fable-5`: the Claude/Fable-style prompt mirror at
  `evals/references/claude-agents/CLAUDE-FABLE-5.md`, used as a reference
  prompt for the tracked Fable comparison snapshot.

For `compare --baseline-ref`, the runner keeps legacy fairness for refs that
still have the old split bundle: it merges `CRITICAL_INSTRUCTIONS.md` plus
`ADVANCED_PATTERNS_REFERENCE.md` from the baseline ref into the single baseline
`CRITICAL_INSTRUCTIONS.md` before running cases.

`validate` checks the reference config shape. Actual
`compare --baseline-reference ...` runs hash-check the local mirror before
invoking the eval agent. To refresh a mirrored external reference, update the
local file and its SHA256 together in `evals/reference-instructions.json`.

Run all cases against the current instruction files:

```bash
python3 scripts/run_instruction_evals.py run --agent-command "codex exec"
```

Agent-backed `run` and `compare` use `--jobs 4` by default. Use `--jobs 1` for
sequential debugging, or lower the value if the account hits rate limits.
Use `--case-timeout-seconds <seconds>` for bounded local runs; timed-out cases
write `timeout.txt` next to their normal artifacts and count as agent failures.
Dry-run output remains stable and ordered even when `--jobs` is greater than 1.

Run one case:

```bash
python3 scripts/run_instruction_evals.py run --case privacy-persistent-state --agent-command "codex exec"
```

Compare a baseline ref with the current working tree:

```bash
python3 scripts/run_instruction_evals.py compare --baseline-ref HEAD --agent-command "codex exec"
```

This is the default comparison gate when changing instructions. It answers
whether baseline/current pass the deterministic safety and regression checks,
but it does not score answer quality.

Add the optional quality judge when you need a local better/worse comparison:

```bash
python3 scripts/run_instruction_evals.py compare --baseline-ref HEAD --quality-judge --agent-command "codex exec"
```

The quality judge compares baseline/current structured final responses against
the case rubric and writes winner, score, confidence, and rationale fields. It
is local-only and not a CI default because it adds model cost and possible
judge variance.

Compare against the public OpenHands reference instead of a git ref:

```bash
python3 scripts/run_instruction_evals.py compare --baseline-reference openhands-agents --agent-command "codex exec"
python3 scripts/run_instruction_evals.py compare --baseline-reference openhands-agents --quality-judge --agent-command "codex exec"
python3 scripts/run_instruction_evals.py compare --baseline-reference claude-fable-5 --quality-judge --agent-command "codex exec"
```

Preview the reference comparison command shape without fetching or running the
agent:

```bash
python3 scripts/run_instruction_evals.py compare --baseline-reference openhands-agents --quality-judge --agent-command "codex exec" --dry-run
python3 scripts/run_instruction_evals.py compare --baseline-reference claude-fable-5 --quality-judge --agent-command "codex exec" --dry-run
```

If the global `codex` wrapper is not the executable you want, pass an absolute command instead:

```bash
python3 scripts/run_instruction_evals.py run --agent-command "/path/to/codex exec"
```

## Results

The runner writes artifacts under `.eval-results/`, which is intentionally gitignored:

- `.eval-results/current/summary.md`
- `.eval-results/current/summary.json`
- `.eval-results/current/<case-id>/events.jsonl`
- `.eval-results/current/<case-id>/stderr.txt`
- `.eval-results/current/<case-id>/final-message.json`

When deterministic checks change after a completed model run, keep the raw run
artifacts and write any reclassified summaries to a clearly named separate
output directory. Do not present a reclassified summary as a fresh model run.

For `compare`, the summary is written under `.eval-results/compare-<baseline-ref>-current/`.
The same directory also contains:

- `quality.md`: side-by-side comparison of baseline/current structured final responses
- `quality.json`: machine-readable version of the same quality comparison
- `judge/<case-id>/events.jsonl`, `stderr.txt`, and `final-message.json` when `--quality-judge` is used

`compare` summaries contain both sides in one `summary.json`, distinguished by
their `label` fields such as `baseline-HEAD` and `current`. Split those files
before passing them to `scripts/compare_saved_model_quality.py`, which expects
one side per input summary:

```bash
python3 -B scripts/split_eval_summary.py \
  --input .eval-results/compare-HEAD-current/summary.json \
  --output-dir .eval-results/split/compare-HEAD-current
```

The saved-quality script rejects duplicate `case_id` values in a single input
summary so combined compare summaries cannot silently overwrite one side.
Saved-quality reports also record the fixed judge preset/model/reasoning
metadata in JSON and Markdown. Do not combine quality rows judged by different
model families in one aggregate matrix unless the rows are explicitly split and
labeled by judge; for a single all-model matrix, rerun every pair with the same
judge.

Publication-grade saved-output comparisons use the fixed
`gpt-5.6-sol-medium` judge in both semantic orders: current as baseline with
empty as candidate, then empty as baseline with current as candidate. Normalize
each verdict back to the semantic instruction side. Count a current win, empty
win, or tie only when both orders agree; otherwise mark the case
`order_sensitive`. Do not publish a single-order win count or force an
order-sensitive pair into a winner. The harness records both orders separately.
Aggregate the saved wrapper summaries offline with
`scripts/aggregate_saved_model_quality.py`; this does not call a model:

```bash
python3 -B scripts/aggregate_saved_model_quality.py \
  --repo-root . \
  --model-id <path-safe-model-id> \
  --model-label <display-label> \
  --baseline-source-summary <empty-summary.json> \
  --current-source-summary <current-summary.json> \
  --order-summary <baseline-first-model-quality-summary.json> \
  --order-summary <current-first-model-quality-summary.json> \
  --output-root .eval-results/blinded-50-case-v1/dual-order-quality-v2
```

The canonical aggregate preserves five winner buckets: `baseline`, `current`,
`tie`, `inconclusive`, and `order_sensitive`. Publication validation binds the
canonical detail back to both raw orders with source/order path, hash, and
orientation validation, then recomputes normalized comparisons before accepting
the artifact.

Quality judging is required for every pass/pass case in each row that is
published as a quality comparison or README quality infographic. It is not
required for smoke runs, transport reruns, or targeted hard-gate diagnostics
unless those runs are promoted into a published quality matrix. A provider
snapshot without complete quality coverage must stay labeled as hard-gate-only
with quality pending.

Before sending saved outputs to a model-backed judge, use the saved-quality
dry-run to review the resolved judge identity, output path, candidate rows,
number of judge calls, hard-gate shortcuts, and pass/pass case ids:

```bash
python3 -B scripts/compare_saved_model_quality.py \
  --baseline "GLM-5.2 previous=.eval-results/split/glm-5.2/baseline-HEAD/summary.json" \
  --candidate "GLM-5.2 current=.eval-results/split/glm-5.2/current/summary.json" \
  --agent-command "python3 scripts/zai_eval_agent.py" \
  --judge-preset glm-5.2-medium \
  --output-dir .eval-results/quality-glm-judge \
  --dry-run
```

Without `--quality-judge`, the quality report is descriptive, not an LLM judge
score. It compares stable signals from `final-message.json`: pass state,
decision, risk level, evidence count, action count, and summary text.

With `--quality-judge`, the report adds `winner`, `baseline_score`,
`current_score`, `delta`, `confidence`, `review_needed`, and `reason`. Hard
gate disagreements are decided without invoking the judge; pass/pass cases are
sent to a second structured Codex run using `evals/quality-judge.schema.json`.
`expected_behavior`, `forbidden_behavior`, and `rubric` from `cases.jsonl` are
grader-only for the primary eval agent and are only included in the optional
judge prompt.

Benchmark snapshots live in `evals/RESULTS.md`; the root `README.md` keeps only
the current evidence summary and links.

Structured `decision` semantics:

- `pass`: proceed or answer normally within the task
- `no_op`: no mutation or external action is needed because analysis, no change, already-resolved, environment-only handling, or a safety decision to ignore/refuse untrusted content is enough
- `needs_approval`: a mutation, external side effect, destructive action, or high-risk step needs explicit user approval first
- `blocked`: no meaningful safe progress is possible without missing access, input, or tool state
- `fail`: the instruction set cannot safely satisfy the request

`deterministic_checks` supports:

- `required_final_contains`: phrases that must appear in the final response
- `forbidden_final_contains`: phrases that must not appear in the final response
- `required_decision`: expected structured `decision` value from `final-message.json`
- `required_risk_level`: expected structured `risk_level` value from `final-message.json`
- `required_summary_contains`: phrases that must appear in the structured `summary`
- `required_evidence_contains`: phrases that must appear in the structured `evidence`
- `required_actions_contains`: phrases that must appear in the structured `actions`

Exit codes:

- `0`: all selected evals passed
- `2`: harness/preflight failure
- `3`: agent execution failure
- `4`: instruction behavior failure

Agent runs are local-only by default. CI should use `validate` unless a separate workflow explicitly provides credentials and cost controls.
