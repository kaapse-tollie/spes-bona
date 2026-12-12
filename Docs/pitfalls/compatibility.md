# Overrides, rebases and performance

Read when: Overrides, dependency updates, copied definitions or performance.

[Topic index](../../common_pitfalls.md) · [Repository instructions](../../AGENTS.md)

Engine-specific claims concern investigated Victoria 3 1.14.x builds. Recheck
against the target build and preserve each rule's evidence limits; see the
[version and evidence guidance](../../common_pitfalls.md#evidence-and-version-limits).

<a id="upstream-01"></a>

## UPSTREAM-01 — Inspect the effective definition, including dependencies

A Vanilla body
may already be replaced by CMF, and a copied DLC mechanic may depend on external
journal, scoring or maintenance code. Trace nested calls and every caller of
a shared helper before changing it. Copying a modifier does not copy the
surrounding mechanic.

<a id="upstream-02"></a>

## UPSTREAM-02 — Review semantics before refreshing hashes

Exact-path shadows, keyed
replacements, GUI types and localisation overrides have different load
behaviour. Compare the complete affected body, preserving dependency hooks and
untouched branches. A matching filename inventory or new hash is not a
semantic compatibility check.

<a id="upstream-03"></a>

## UPSTREAM-03 — Override mechanisms are not interchangeable

Customisable-localisation
functions do not accept `REPLACE:` prefixes in the inspected build. A partial
`INJECT` cannot overwrite an already-read trigger section. Likewise, `on_actions`
in 1.15.x load by their literal bare keys (for example, `on_empty_battle_won = {
on_actions = { ... } }`); `INJECT:<on_action>` silently fails to attach, and
tests that invoke only the child handler miss the broken registration. Use the
supported mechanism, assert the bare registration block directly in tests, and
inventory any required full shadow rather than assuming a familiar prefix works
everywhere.

<a id="upstream-04"></a>

## UPSTREAM-04 — Rebase every effective layer

Updating a dependency does not update the
mod's own copy of the same definition. Keep compatibility patches reproducible
and distinguish patched dependencies from immutable upstream releases so
normal synchronisation cannot erase the patch.

<a id="upstream-05"></a>

## UPSTREAM-05 — A source delta covers only its exact endpoints

Missing historical inputs
can prevent reproducing an old comparison without implying current corruption.
Keep historical reproduction separate from mandatory current-build, manifest
and payload checks. Verify every pinned override against its actual baseline.

For version upgrades, consult the [local Modding Digests index](../../../References/modding_digests.md)
and check the digest's comparison versions and included file types. A release
summary may include work already ported from a beta; a documentation change may
only add an annotation. Verify the effective target source before treating either
as a new defect. Write findings, their dispositions, evidence links and unresolved
decisions into the dated compatibility investigation; do not leave them only in
chat. A digest does not replace missing historical sources or engine checks.

Check official removals across authored definitions as well as copied Vanilla
objects. In 1.15.2 the removed subject-protection field appeared in seven custom
subject types and one keyed override. Only the override appeared as upstream
object drift. [Subject compatibility review](../compatibility/1_15_2_implementation.md#subjects-and-diplomacy)

<a id="upstream-06"></a>

## UPSTREAM-06 — Profiler attribution is not implementation ownership

A replacement's
time includes inherited code, and a router includes its children. Separate
total time, call count and individual spikes before identifying a bottleneck.
Source operation counts are not engine benchmarks.

<a id="upstream-07"></a>

## UPSTREAM-07 — Prefer equivalent cheap guards before cadence changes or caches

A country-level `has_state_in_state_region` check can reject non-owners before
a state scan; retain the original filter for split ownership. Preserve effect order, RNG calls, scope paths, optional references,
arithmetic and tooltip breakdowns. Compare old and new results rather than
asserting only that faster-looking syntax exists.

<a id="upstream-08"></a>

## UPSTREAM-08 — Recalculation is not automatically idempotent

Role changes, native caps
and callbacks can alter later projections even when one visible variable
changed. Cache only values whose invalidation is understood; do not remove a
refresh because a simplified test model omits those side effects. Measure
runtime gains from comparable checkpoints.

<a id="upstream-09"></a>

## UPSTREAM-09 — Intersect dependency overrides by symbol and GUI type, not filename alone

A dependency often redefines Vanilla GUI types or script objects inside
prefixed filenames (for example, CMF `1.68.0`–`1.68.2` overrides Vanilla's
`building_browser_building_item` from `gui/building_browser_panel.gui` inside
`gui/00_MPM_building_browser_panel.gui`). Comparing only identical filenames
against a Vanilla patch delta misses upstream additions in those overridden
types, such as `1.15.3`'s `tooltip_enabled` guard for `ConstructionAmountMenu`.
During any Vanilla or dependency rebase, scan changed Vanilla files for GUI
`type` names and keyed symbols redefined by dependencies, not just matching
paths. Source inspection establishes the missing guard; visual overlap remains
an in-engine replay check.
