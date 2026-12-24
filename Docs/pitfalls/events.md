# Event scheduling, choices and cleanup

Read when: Delayed events, open choices, retries, receipts or cancellation.

[Topic index](../../common_pitfalls.md) · [Repository instructions](../../AGENTS.md)

Engine-specific claims concern investigated Victoria 3 1.14.x and 1.15.0–1.15.3 builds. Recheck
against the target build and preserve each rule's evidence limits; see the
[version and evidence guidance](../../common_pitfalls.md#evidence-and-version-limits).

<a id="evt-01"></a>

## EVT-01 — Dispatch, open popup, answered choice and terminal outcome are distinct

In Victoria 3 1.15.2, `trigger_event` with an event ID and a delay checks the
destination's `trigger` in the recipient's scope before queuing the event. It
checks again when the delay expires. Set each prerequisite on its owner before
calling `trigger_event`. A later write can leave the sender waiting for an
appeal the game already discarded. Regression tests should evaluate the actual
destination trigger at dispatch and again at delivery. [Klip River appeal replay](../compatibility/klip_river_secession_backers_2026_11_21.md#appeal-rejected-at-dispatch)

A dispatch timeout may permit retry before an event opens. Once open, its
reservation must last until answer, expiry or cancellation. Clearing it in
`immediate` can allow the next pulse to queue a duplicate. Model only the
states the route actually needs; containers and extra flags are not mandatory.

<a id="evt-02"></a>

## EVT-02 — Cancelling a route does not retract a queued event or open popup

Delayed
effects must check their original reservation at delivery. Where the same
actors can appear in consecutive episodes, actor identity alone cannot
distinguish an old choice from a new one. Keep the episode identity through
dismissal and prevent duplicate queued retries.

An episode may have multiple delivery attempts. If a cancelled request can be
retried under the same ID, validate the active attempt's identity or forbid reuse
of the cancelled ID. Check this at delivery and acceptance; an open reservation
for the same recipient and episode is not sufficient. Test the sequence
open → cancel → retry the same ID → accept the old popup: the old popup must be
rejected. DP's 1894 Zulu save held two copies of one confrontation, queued by two
clicks: refuse a second request while one is open, and give each offer a number
that its options and clean-up check. A passing in-memory fixture does not
establish identity persistence across save/load or engine callbacks.

An option's `trigger` decides whether the choice is offered. The game doesn't
evaluate it again when the player answers, so a window left open can still run an
option that is no longer valid. Repeat the identity check inside the option's
effect. This comes from read-only static inspection of the 1.15.3 macOS binary;
DP's 1894 replay remains pending.

<a id="evt-03"></a>

## EVT-03 — Revalidate at the point of effect

Ownership, ruler, subject relationship,
participant eligibility and the tracked conflict can change while an event is
waiting. Share the relevant target rules between selection, preview and
execution. Do not silently substitute a new person beneath an existing choice.

An ultimatum response belongs to its deciding overlord. Revalidate that recipient
while the popup is open and after refusal if native play creation is delayed.
A subject changing overlord must not drag its new overlord into a predecessor's
unexecuted decision. Source-executed fixtures cover held popups and changed
overlords; native diplomatic routing still requires engine verification.

<a id="evt-04"></a>

## EVT-04 — Choose when a consequence belongs

An event's `immediate` runs when it
opens, before the answer. An acknowledgement of an automatic settlement must
not apply that settlement again; a reward promised for a choice must wait for
the valid option. Consume the once-only receipt at the intended phase and
test repeated callbacks and repeated answers.

<a id="evt-05"></a>

## EVT-05 — Set re-entry guards before effects that can call back into the system

Reserve the once-only receipt or cooldown before invoking cleanup, ruler
changes, notifications or helpers that can re-enter the controller. Waiting
until a later acknowledgement leaves a window for immediate retriggering.
Exercise a callback during the first application, not only a second call after
the helper returns.

<a id="evt-06"></a>

## EVT-06 — Displayed offers need a consistent execution contract

Decide whether a
price or probability is frozen or recalculated. Debit the stored quote when
it is frozen; seek a fresh choice if a recalculated offer changes what was
displayed. Revalidate participants independently of price. Display and roll
the same rounded probability.

<a id="evt-07"></a>

## EVT-07 — Changing an option can invalidate its timeout default

Review the default
whenever a cost or eligibility condition changes; a formerly free, always-valid
option may no longer be suitable. Revalidate before charging, and allow an
invalidated scene to close without charging for its dismissal. Test the default
and stale-choice paths separately from an ordinary valid selection; native
timeout delivery still requires engine verification.

<a id="evt-08"></a>

## EVT-08 — Eligibility checks must admit the intended scenario

A blanket peace,
independence or no-active-play condition can block a route intended for
subjects or countries in unrelated wars. Check the relevant actors and
confrontation. Scope-validity guards do not justify new gameplay restrictions.

A journal's invalid outcome ends the running entry, and nothing brings it back unless
script reopens it, as Inboekstelsel does ([EVT-15](#evt-15)). Keep setbacks that can be
undone, such as becoming a subject, out of that outcome and in the completion trigger,
where the player sees what is missing. An active journal stays active when its
`possible` turns false, unless it sets `can_deactivate = yes`. Until 0.23.13 a spell as
somebody's subject ended the KwaNguni and Transvaal unity journals for good.

<a id="evt-09"></a>

## EVT-09 — Finalise results before dependent actions change their evidence

A later
government choice, ownership transfer or subject conversion can invalidate
the predicate that established the original victory. Record the earned result
before scheduling that choice. Keep setup helpers separate from notification
scheduling when setup is also called from an option.

<a id="evt-10"></a>

## EVT-10 — Store durable outcomes separately from temporary context

An AI hint,
popup-context flag or shared "resolved" marker does not identify a particular
winner or choice. Keep the outcome needed by later mechanics after temporary
delivery state is cleared.

An earned territorial receipt must survive its source container and delayed
reunion. Reserve the actual participants before cleanup, and distinguish the
authenticated defeated faction from a genuine third-party owner. A competing
route must not resell the same land while the first cession remains pending.
Source-executed fixtures cover these receipts; native reunion order remains an
engine check.

When a later patch splits a saved once-only flag into separate per-encounter
flags, define explicit handling for active saves carrying the old shared flag.
Because the legacy flag cannot identify which encounter already fired, handle
it conservatively (for example, suppressing repeats for that active instance
while using independent flags for fresh instances) rather than silently
re-opening eligibility on upgrade.

<a id="evt-11"></a>

## EVT-11 — A missing object is not proof of success

`has_variable` only proves that
a reference was stored, not that its target still exists. Recovery must use
authenticated result evidence and the original participants. Cancellation,
disappearance and incomplete peace terms must not become victory by default.
Aborting a pending launch is not white peace: delivery cleanup must not call a
war-result finaliser for a conflict that never started.

Replacing a subject pact can also expose brief transient independence to
relationship callbacks. Before running irreversible cleanup, distinguish a
confirmed transfer to another overlord from an ambiguous gap and recheck the
settled relationship after the transition. Source fixtures exercise both paths;
exact engine callback timing across pact replacements remains a replay check.

<a id="evt-12"></a>

## EVT-12 — Cleanup must cover every owned entry path

Clear launch-pending state as
well as active state, so retries cannot restart a finished route. Release only
locks owned by that controller. A scheduled expiry of a paid commitment must
still run after its target dies or the originating feature ends.

<a id="evt-13"></a>

## EVT-13 — AI decisions have multiple stages

Interaction weights influence whether
the AI opens an event; option weights govern its subsequent choice, and the
selected helper may have further gates. Apply continuing eligibility at
selection and payment, and test AI execution as well as human execution.
Weight identities when the preference concerns named actors; their menu
positions can change. Rank-based weighting is appropriate when the preference
concerns rank. Verify that ordering and weights implement the intended rule.

Verify `ai_chance` syntax against the target game parser before trusting
arithmetic tests. In Victoria 3 1.15.2, `error.log` rejected both named script
values and inline calculation blocks inside `ai_chance.modifier.add`, even when
custom Python harnesses evaluated them cleanly. Use supported Vanilla idioms
(such as conditional `modifier` blocks with literal `add` / `factor` values)
and confirm load acceptance in the target build; parser logs establish syntax
rejection, while actual campaign choice frequencies still require replay.

`set_strategy` installs a strategy at once, and the AI keeps it without checking
`possible` again until its next re-roll, about 9.6 years later in 1.15.3. A
strategy tied to a journal therefore needs an explicit replacement on every way
out of that journal, and a check that puts it back if a re-roll displaces it. The
retention rule comes from static inspection; observed AI behaviour is pending.

<a id="evt-14"></a>

## EVT-14 — Fix routing failures in the implementation

Missing internal references
should not become invented story content, redundant choices or recurring
notices asking the player to repair delivery.

<a id="evt-15"></a>

## EVT-15 — Country-context inactive visibility preallocates records that reject scripted addition

Declaring `is_shown_when_inactive` on a country-context journal entry causes
Victoria 3 1.15.3 to allocate an inactive country record at campaign startup
(and on country creation), even when the predicate is `{ always = no }`.
Automatic activation requires both `is_shown_when_inactive` and `possible`, so
`{ always = no }` prevents automatic activation permanently, while scripted
`add_journal_entry` checks for any existing country record and silently rejects
duplicates — including inactive records. Any subsequent bar seeding or flag
consumption therefore runs against a missing active journal entry.

Choose one activation model per country-context journal entry:

- **Scripted creation:** Omit `is_shown_when_inactive` completely, enforce all
  eligibility and terminal exclusions at the caller before calling
  `add_journal_entry`, and verify `has_journal_entry` afterwards before seeding
  bars or consuming one-shot state (rolling back provisional markers on failure).
- **Automatic activation:** Use `is_shown_when_inactive` and `possible` without
  redundant `add_journal_entry` calls. Where a conditional entry legitimately
  reopens after prior invalidation removed its record, guard `add_journal_entry`
  on the same recipient scope with both `NOT = { has_journal_entry = X }` and
  `NOT = { has_inactive_journal_entry = X }`.
- **Contextless global situations:** Global situation entries are distinct —
  `add_contextless_journal_entry` locates and activates the preallocated global
  record in place rather than rejecting duplicates, so hidden
  `is_shown_when_inactive = { always = no }` global situations remain valid.

During activation, `immediate` executes before initial native progress-bar
storage is allocated. Initialise authoritative backing state in `immediate`,
and project initial `set_bar_progress` / `add_bar_progress` values after
activation succeeds rather than relying on bar writes inside `immediate`; see
also [UI-07](presentation.md#ui-07).

*Evidence limit:* Verified by ARM64 binary inspection of Victoria 3 1.15.3 and
saved campaign state. Recheck native activation and bar-allocation order after
engine upgrades; static validation and Python harnesses cannot confirm live
delivery or first-frame rendering without an in-game replay.

<a id="evt-16"></a>

## EVT-16 — Only a country can own a delayed event or on-action

The scope that runs `trigger_event` becomes the root of the delayed script, whatever the
root around it is. 1.15.3 checks every waiting entry once a day, before it counts down,
and drops it unless that scope is a living country. Set on a character, a delay is
therefore gone the next day without a word. Set on a state region, it also logs
`Invalid owner for scope type 78`. However well the handler is written, it never runs.

- Step into a country first, as Vanilla does with `owner = { trigger_event = … }` in its
  character hooks, and save the other object as a scope.
- If no country is sure to last until then, check a date or a timed variable from a pulse.
  `on_monthly_pulse_character` visits the characters of living countries, except
  decentralised ones, and not the exile pool. `on_monthly_pulse` has no root and can search
  all characters or go through every state region. A state region can hold a timed variable,
  and `days` accepts a range such as `{ 1 360 }`.
- An event must meet its `trigger` twice, on the day the delay is set and again when it
  arrives ([EVT-01](#evt-01)). An on-action's `trigger` is read only on the first of those
  days, so put conditions that can change inside its effect.
- Never let an on-action wait long. A save records a waiting on-action by its place in the
  load order, and an effect added or removed anywhere before it shifts that place. After an
  update of the game, CMF or SB, a different script can run. An event is recorded by its ID,
  so use a hidden event for a long wait, as the Jameson Raid does. If a released version
  let an on-action wait long, keep one with that name in the same place.
- Nested `on_actions` are ignored in the delayed form.
- `delay = { … }` in an on-action's `events` or `on_actions` list follows the same rules. In
  `random_events` the game ignores it.

[The delay test](../../tests/test_delayed_triggers.py) traces every delay in the mod back to
the scope that sets it. It fails if that is not a country, if an on-action waits longer than
a week, or if one keeps conditions in `trigger` without a reason listed there. It also
refuses ways of setting a delay that it cannot trace.

*Evidence and limits:* ARM64 inspection of 1.15.3 (`CEventBackend::AddDelayedEvent`,
`UpdateDelayedEvents` and `UpdatePulses`, `CTriggerEventEffect::ExecuteDerived`,
`CJominiOnActionList::ReadMember` and `ReadList`, `CJominiScriptDuration::Read`). In DP's 25
saves all 500 waiting entries belong to a country. Gaza's two long delays were still waiting
in June 1842 and gone by November 1843, when the save still held its record, marked dead. The
save of June 1836 has none of the three character delays set at the start, and Vanilla's
`paralegal_discrimination.1` fires on its pulse day despite `delay = { days = 23 }`. Vanilla
keeps five-year timers on state regions. The scripts repaired in 0.23.14 have only been
tested offline.
