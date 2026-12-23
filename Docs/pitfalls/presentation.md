# Tooltips, localisation and GUI

Read when: Tooltip evaluation, localisation context, journal widgets, portraits or GUI layout.

[Topic index](../../common_pitfalls.md) · [Repository instructions](../../AGENTS.md)

Engine-specific claims concern investigated Victoria 3 1.14.x and 1.15.0–1.15.2 builds. Recheck
against the target build and preserve each rule's evidence limits; see the
[version and evidence guidance](../../common_pitfalls.md#evidence-and-version-limits).

<a id="ui-01"></a>

## UI-01 — Preview does not execute prior mutations

Tooltip traversal can inspect
hidden effects, `after` blocks, variable increments and dependent comparisons
without first creating their counters or containers. Guard every dependent
read and scope write behind an existence check. Hiding an effect removes its
presentation; it does not make invalid references safe. An interaction preview of
the heir recognition logged 672 errors this way, reading two counters that only
execution sets.

<a id="ui-02"></a>

## UI-02 — Test preview separately from execution

Run preview checks without
mutations and include missing counters, exhausted lists, stale actors and
foreign roots. A test that initialises state or forwards callback scopes for
convenience can conceal the real failure.

<a id="ui-03"></a>

## UI-03 — Localisation contexts do not automatically survive nested calls

`JournalEntryType.GetName` supplies no script root; promoting a missing
`ROOT` can fail before a validity test. `SelectLocalization` can create a
fresh data container without temporary `ROOT`, `SCOPE` or `THIS` bindings.
`IsInGame` distinguishes the lobby from a campaign; it does not prove that a
`JournalEntry` object exists. An in-game type or progress preview can still lack
that instance. Keep type-only titles safe without it, and use the actual widget
context, such as `JournalEntry.GetCountry`, only where supplied. Scoped text can
remain in the outer row. `GetPlayer` is not a substitute for the displayed
object's owner. Test in-game previews without an instance as well as lobby and
live-instance rendering; the [reported hover failure](../compatibility/1_15_0_playtest_1850_2026_11_07.md#prerogative-preview-hover--play115-04)
exposes that distinction, with its correction and engine replay still pending.

Inside `customizable_localization`, Victoria 3 binds the subject of `GetCustom`
as `ROOT` (`ROOT.GetCharacter` / `ROOT.GetCountry`), not a GUI-only `Character`
datacontext. A fallback using `[Character.GetFullName]` can work inside a GUI
character row yet fail when invoked from a country event via
`[SCOPE.sCharacter('...').GetCustom('...')]`; use `ROOT` so both callers
resolve. Conversely, in shared international situations, `JournalEntry.GetCountry`
can identify the host rather than the viewing player: use the viewing player's
context when colouring faction-relative rows (such as ally/opponent versus
neutral-observer palettes) and keep the hover tooltip consistent with those rows.
Source checks cover both bindings; rendered text across every observer still
requires in-game inspection.

In 1.15.2, Victoria 3 also provides no `JournalEntry` datacontext inside
`scripted_progress_bar` `monthly_progress` breakdown `desc` strings, and supplies
a `Container` (not `JournalEntry`) context to journal-entry `outcome` `header`
and `effect_header` strings. Calling `JournalEntry.MakeScope.Var(...)` in bar
breakdown tooltips renders blank names, and calling `JournalEntry.GetCustom(...)`
in outcome headers fails with a wrong-context error (`pdx_data_callstack.cpp`).
For dynamic names inside periodic progress breakdowns, use role-based labels or
context-free `GetGlobalVariable('...').GetCountry.GetName` bindings refreshed
together with the bar's cached conditions and guarded on existence in the bar
script. For conditional outcome headers, use a `type = country`
`customizable_localization` invoked via `[GetPlayer.GetCustom('...')]` reading
shared container or global state, and keep `$EFFECT$` in the outer `effect_header`
key. Failure modes are confirmed in 1.15.2 `error.log`; rendered hovers and
outcome headers across live state changes still require in-game verification.

<a id="ui-04"></a>

## UI-04 — Tooltip-only loops must use their available context

Do not rely on
`save_scope_as` inside a preview loop to supply later names. Prefer direct
localisation against the current `THIS`, and select a branch in script if
nested localisation would lose the required actors.

<a id="ui-05"></a>

## UI-05 — Custom tooltips must cover the requirement they describe

Use a named
`custom_tooltip` when raw variables or other implementation checks need a
player-facing explanation. Vanilla literally renders unguarded variable checks as
"the variable in question" (including inside `common/country_formation/*.txt`
`possible` blocks, journal `outcome.trigger` blocks, and multi-option event
triggers): inspect every player-facing trigger recursively through nested
scripted triggers (including negated calls such as `NOT = { helper = yes }`),
hide internal bookkeeping and pagination flags in `hidden_trigger`, and wrap
every player-actionable variable predicate in a single named `custom_tooltip`
covering the full condition. A static scan catches exposed variable checks, but
cannot certify rendered hover text without in-game inspection. Likewise, replace opaque automatic effect lines such as
"Random: becomes subject of…" with an explicit description naming the settled
subject, overlord and pact type—or describing the eligible outcomes and fallback
when selection is still conditional or the pact can fail. If one compound
requirement contains an `OR`, wrap the full relevant predicate; covering only
its numeric branch can still expose internal conditions. Preserve readable native
condition tooltips where they already explain the rule. Hide bookkeeping, random
scheduling and remove/reapply maintenance while showing the real costs,
consequences and failure reasons.

`show_as_unavailable = { always = yes }` keeps a restricted option visible.
In the German maps replay the disabled button showed the price and rewards,
but omitted the reserve requirement from its trigger. Check which explanation
the hover actually renders. When a borrowing limit is AI policy, check that a
player can select and pay for the same offer even above the limit. [Vanilla Baltic conversions](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/events/russia_events/russia_misc_events.txt#L55>) · [German maps replay](../bechuanaland_warren_and_swa_policy_design_2026_11_24.md#when-germany-can-buy-the-maps)

<a id="ui-06"></a>

## UI-06 — Preview the effect actually applied

A scaled or decaying timed modifier
differs from its static definition. Use supported live UI accessors, such as
`Country.GetTimedModifier` and `TimedModifier.GetDesc`, in their proper
context. These GUI methods are not event-script APIs. Avoid empty zero-strength
modifier rows and verify their icons exist.

A dynamic cost readout computed from live variables can also diverge from a
modifier whose multiplier was evaluated when applied (for example, after a
monthly cohort updates cached population without reapplying scaled cost
modifiers). Use the same formula for display and application, refresh modifiers
immediately after updating their input cache or programme mode (active,
intensified, suspended), and verify combined totals across every mode. Source
execution confirms refresh order; live ledger parity still requires an in-game
check.

<a id="ui-07"></a>

## UI-07 — Journal presentation has separate mechanisms

`event_outcome_completed_desc`
can describe alternative outcomes; `show_as_tooltip` can preview a shared
effect without executing it. Neither should duplicate the reward. A progress
bar's `desc` labels the bar, while ordinary hover breakdowns use declared
periodic progress. A `set_bar_progress` projection may need a widget tooltip;
adding fake periodic progress changes the simulation. Whenever an event option
or button mutates a bar's backing counter directly, refresh the projected bar
immediately rather than leaving it stale until the next pulse. Because native
progress-bar storage is allocated after `immediate` executes, project initial
bar values after activation succeeds rather than relying on bar writes inside
`immediate`; see [EVT-15](events.md#evt-15).

When a journal entry's body already explains that running costs end on
completion or suspension (especially alongside a summed live-cost readout),
hiding raw running-cost modifier removals in the completion `effect` avoids
redundant clutter. Do not hide an entire cleanup helper blindly if it also
performs a distinct legal or material change—such as removing an acceptance
amendment, issuing a refund or altering status; disclose each distinct
consequence once while keeping eligibility visible. Source inspection verifies
visibility boundaries; rendered completion hovers remain an in-game check.

A bespoke bar does not consume CMF target-container settings automatically.
Reuse the installed marker templates with an explicit normalised value when
adding a fixed threshold to such a bar; retain the moving value indicator.
A visual threshold is only one entry condition, so its explanation must name
the relevant backing pool and preserve eligibility/cooldown qualifications.
Native marker overlap and tooltip hit areas still need rendering verification.

A journal in a themed group is drawn in that group's own box and never reaches the
plain Potential list. Use an unthemed group, such as `je_group_foreign_affairs`,
for a journal the player should find there.

Check the full journal and the outliner separately. CMF's compact renderer reads
the native bar definition, not SB's full-journal widget, and omits its labels.
When replacing a two-sided balance with a 0–100 progress measure, update both
the native style and the custom widget's style selector. An obsolete coloured
background and moving marker can misrepresent progress even when the saved
value is correct. See the [Chiefdoms presentation check](../compatibility/chiefdoms_presentation_2026_11_12.md).

<a id="ui-08"></a>

## UI-08 — Use supported journal fields and renderers

The default pin field is
`should_be_pinned_by_default_uninvolved_or_context`. Include
`activation_description = { always = yes }` even on script-added journal entries
(`add_journal_entry`), because the journal-entry type loader requires the field
regardless of whether `possible` or `is_shown_when_inactive` is set. A custom `complete`
trigger can make automatic `_goal` text redundant. Adding CMF's scripted-button
widget does not replace the default button grid. Inspect the existing renderer
before adding a second one.

Trace the instantiated type through inheritance. A declared CMF helper is not
necessarily used by the current outliner. In 1.15.1 / CMF 1.67.3, international
situation rows inherit Vanilla's `journal_entry_scripted_progress_bars`; the
separate `com_journal_outliner_progress_bars` helper is not invoked there.
Frame margins can paint beyond the row's nominal height. Retain enough spacing
between rows; an empty `blockoverride` can remove the base type's safe spacing.
The [Confederation overlap correction](../compatibility/diplomatic_joining_and_outliner_2026_11_13.md)
changes only that spacing and still requires a rendering check.

<a id="ui-09"></a>

## UI-09 — An invented event window can crash

Resolve `gui_window` against actual
installed GUI definitions. Native character windows include
`event_window_1char_tabloid` and `event_window_2char`; supply their expected
saved portrait subjects, including `left_icon` for the single-character window.
An event icon alone does not provide that portrait.
Script parsing and effect tests do not validate the window contract. Validate every
reachable follow-up window too: a valid arrival popup can crash when its option
immediately opens a delivery event with an absent template.

<a id="ui-10"></a>

## UI-10 — Do not make an expired optional handle the GUI root

A character-scoped
scripted GUI can fail its type check before its predicates reject a stale
character. Anchor the operation on a stable owner and pass the optional actor
as a guarded saved scope. Treat handle validity (`Scope.GetCharacter.IsValid`)
and liveness separately: Victoria 3's GUI `Character` type does not expose
`IsAlive` (even where commented in Vanilla GUI files), so deferred-refresh
rosters must gate row visibility through a country-rooted scripted GUI checking
`is_character_alive = yes` on the saved character scope.

An untyped trigger error at a button’s `visible` block can indicate an
invalid country supplied by the UI. A single transition can produce many
log entries as widgets refresh. Compare timestamps and callers before
counting incidents or changing button eligibility.

Guard the parent of the query. The CMF journal overview and detail panel
both query groups through `AccessPlayer`, and the pinned action count can
evaluate button visibility even with the panel closed. A country journal
widget can check `JournalEntry.GetCountry.IsValid` as in Vanilla’s
`rlit_widgets.gui`. Shared situations can lack a journal country. Instead,
check the country in the live data context and each list item before using
it as a scripted GUI root. Test country changes, observer transitions and
the disappearance of a rebel country with the journal open and pinned.

<a id="ui-11"></a>

## UI-11 — Give each button one interaction target

Formatted character links inside
button labels can compete with the button's own click action. Use passive
labels and the live item's Character context for navigation. This is a
plausible prevention pattern, not proof of the cause of every missed click;
repeated clicks and nested lists still need engine testing.

<a id="ui-12"></a>

## UI-12 — Layout and quoted text need rendering checks

A window inside a flow can
still occupy space despite `layer = popups`. Constrain widths, use native
scroll widgets and allow multiline content to resize. Text inserted into a
quoted GUI expression can break that expression: an ASCII apostrophe in a
substituted name can terminate a single-quoted tooltip argument. Test the
actual renderer and use a compatible escape or typographic form.

Victoria 3 / CMF event option lists do not scroll; presenting many dynamic
options at once (such as a full roster of candidates) can push lower choices off
short viewports or larger UI scales. Bound visible choices via pagination
(keeping total visible buttons modest) when the candidate set can grow. In
journal widgets, avoid nesting collapsible sub-sections inside an outer
fixed-height `scrollbox` super-tab, which reserves empty vertical space while
collapsed, and avoid concatenating optional `GetScriptValueDesc` lines with
`\n`, which inserts blank lines whenever an entry is inactive—stack individually
visibility-gated rows inside a `flowcontainer` with `ignoreinvisible = yes`
instead. Layout bounds and spacing still require in-game rendering checks.

<a id="ui-13"></a>

## UI-13 — Write about the player's decision

Name the actors, distinguish promises
from immediate changes, and explain values and available actions. Keep internal
variable names and implementation commentary out of ordinary prose. Follow
comparable DLC presentation and the review-marker rules in [localisation review policy](../policies/localisation-review.md);
moving a marker must never manufacture approval.

<a id="ui-14"></a>

## UI-14 — A reusable GUI type needs a named type group

Use the installed declaration grammar, `types group_name { type widget_name =
flowcontainer { … } }`, rather than a script-style `types = { … }`. A balanced
brace check does not validate GUI grammar. Reused roster widgets also need an
explicit Country context; a JournalEntry or player context can silently show
foreign observers' records. Check the shared declaration against Vanilla/CMF,
triage real parser diagnostics separately from an outdated validator schema,
and verify both embedding contexts and character links in-game.

<a id="ui-15"></a>

## UI-15 — Format JE outcome headers with bolding and `\n`, and wrap outcome modifiers in hoverable tooltips

Victoria 3 renders a journal entry `outcome`'s `header` inline immediately before
the trigger checkbox list without adding bolding or a line break. Never point
`header = ...` directly at an unformatted event `.t` title (and never add `\n` or
bolding onto an event `.t` key, which would corrupt event popups). Give every
custom outcome a dedicated header localisation key formatted with `#b ...#!\n`
(or `#title ...#!\n`, matching native `je_standard_completion_header`).

Inside `event_outcome_desc` (`event_effects_*_tt` and outcome tooltips), do not
render country names with `GetNameNoFormatting`/`GetNameNoFlag` or static
modifiers with bare `[GetStaticModifier('...').GetName]` or plain text. Follow
Vanilla `1.15.3`'s `event_effects_l_english.yml` contract: use
`[ROOT.GetCountry.GetName]` (or `[ROOT.GetCountry.GetAdjective]`) for interactive
country links, and wrap every static modifier in
`#tooltippable;tooltip:[GetPlayer.GetTooltipTag],<mod_id>_tt $<mod_id>$#!` paired
with `<mod_id>_tt:0 "[GetStaticModifier('<mod_id>').GetName|v]\n[GetStaticModifier('<mod_id>').GetDesc]"`
so hovering the modifier displays its actual effects. Both rules are enforced
across all SB journal entries by `tests/test_1_15_journal_entries.py`.
