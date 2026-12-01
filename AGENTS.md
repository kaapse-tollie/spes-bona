# Repository instructions

## Working boundaries

- **Only DP launches Victoria 3 and performs in-game checks.** Agents must never start the game for any purpose, directly or through Steam, the Paradox Launcher, a script, a test runner or another agent. This includes headless sessions, copied saves and temporary profiles, even when a tool approves the command.
- Change only what the task requires; preserve unrelated work already present.
- SB requires all Victoria 3 DLC, including DLC whose content SB does not directly use. Design against that baseline; do not add no-DLC alternatives unless DP changes this policy.
- Use British English in player-facing text and documentation. Preserve script identifiers and quoted upstream names.
- Existing `# ### REVIEWED ###` markers record DP's approval. Preserve them; changes within reviewed localisation namespaces are limited to spelling, grammar or minor necessary syntax-only compatibility fixes that preserve the approved wording, meaning, tone and intended presentation. `TO REVIEW` prose may be revised within the task's scope; retain its marker until DP approves it. Substantive changes to reviewed text still require DP's replacement or approval. Apply the complete localisation policy below.
- **Orchestrator / worker split (localisation ownership):** When delegating script, test, or rebase implementation to external coding workers (such as Codex/Astra), workers must **never** edit `localization/`, `Docs/localisation_review_queue.md`, or `../docs/current_todos.md`. Workers emit structured localisation handoffs outside the repository (`/tmp/...`), and the orchestrator authors all player-facing British English prose directly using the Victoria 3 event/JE skills and localisation policy.

## Read for the task

| Task | Required reading |
| --- | --- |
| Change or review Victoria 3 scripts; debug a regression | [Pitfall index](common_pitfalls.md), then the applicable topic and rule sections. Search selected files first; follow the index's guidance for expanding the search. |
| Change a cross-country chain or a helper called from another country's event or a diplomatic-play callback | Relevant [scope rules](Docs/pitfalls/scope.md) and [event lifecycle rules](Docs/pitfalls/events.md). Trace every handoff and verify helper routing with a foreign root. |
| Edit or review localisation, classify review markers, or write event/journal flavour prose | Read the complete [localisation review policy](Docs/policies/localisation-review.md) before acting. |
| Design, implement or review journal entries (JEs), their linked narrative chains or CMF journal presentation | Use [victoria-3-journal-entries](</Users/depro/.codex/skills/victoria-3-journal-entries/SKILL.md>) from the active skill catalogue. Follow its task index and load only the relevant references. |
| Work centred on individual events: draft or substantially rewrite prose or choices; review event presentation | Use [victoria-3-events](</Users/depro/.codex/skills/victoria-3-events/SKILL.md>) from the active skill catalogue. Apply it within the localisation policy's approval boundaries. |
| Design regression checks, inspect saves or diagnose a crash | Relevant [verification and diagnosis rules](Docs/pitfalls/verification.md). |

For JE-led prose work, use the JE skill's prose route for linked events. Add the
events skill when the task calls for specialised event-window or visual guidance.

Read supporting investigations when their evidence is needed. Historical reports
explain observations and limits; current feature specifications determine intent.

## Verification

Run the applicable repository tests, validator and Tiger checks, and inspect existing saves and logs offline. Follow the [README validation guidance](README.md).

When a plan says “replay the checkpoint” or “verify in game”, that step belongs to DP. Report the offline results and list the checkpoint, action and expected outcome under **Pending DP replay**.

## Versioning before committing or pushing

- Keep `descriptor.mod` and `.metadata/metadata.json` on the same version.
- Major: only when DP explicitly says so.
- Minor: significant thematic content or engineering work.
- Patch: tweaks and elaboration within an existing thematic content bloc, plus fixes, balance adjustments, localisation changes and maintenance.
- A batch of related commits may share one bump. For a mixed batch, use the highest applicable increment and reset lower components when incrementing a higher component.
- Complete the version update before committing or pushing, and verify the two version fields still match.

## Maintaining this hierarchy

Keep this file to repository boundaries and routing. When an investigation
establishes a lesson, update its canonical topic through the
[pitfall index](common_pitfalls.md). Preserve the cause, prevention and verification
limits; label unresolved hypotheses explicitly. Put incident-specific evidence
and reproduction steps in the supporting investigation.
