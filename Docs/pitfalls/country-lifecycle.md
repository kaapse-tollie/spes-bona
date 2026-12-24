# Country creation, inheritance and object lifetimes

Read when: Country creation, annexation, restoration, inheritance or creation callbacks.

[Topic index](../../common_pitfalls.md) · [Repository instructions](../../AGENTS.md)

Engine-specific claims concern investigated Victoria 3 1.14.x, 1.15.0 and 1.15.2 builds. Recheck
against the target build and preserve each rule's evidence limits; see the
[version and evidence guidance](../../common_pitfalls.md#evidence-and-version-limits).

<a id="life-01"></a>

## LIFE-01 — Country creation has an incomplete phase

Inherited-law callbacks can run
before land and AI are assigned. Calling `add_journal_entry` at that point
can crash. A global post-lobby marker does not protect later country creation;
guard the actual owner and use the ready-country handoff. In the inspected
build, `is_country_alive` requires a non-zero state count. Static callback
fixtures must include the incomplete phase and cannot replace engine replay;
see the [creation-order investigation](../compatibility/zulu_contested_crown_2026_10_27.md#follow-up-rebel-country-creation-crash--guarded-replay-pending).

Trace direct database callbacks as well as on-actions: guarding
`on_law_activated` does not protect a law's separate `on_activate`. When both
enter the same helper, guard its current-country entry and retain the existing
completed-country retry. Test both actual callers, the pre-history phase and
the ready-country handoff. The [1.15 direct-law crash](../compatibility/1_15_0_crash_2026_11_07.md)
reconfirmed the creation order; the shared guard passes source fixtures but
awaits engine replay. `is_country_alive` excludes this pre-land phase, not every
possible incomplete native object elsewhere in country creation.

If no existing ready-country handoff owns the skipped JE, preserve delivery with
a bounded deferred call and recheck the current law/story eligibility and any
existing entry. Do not make scheduling depend on readiness that is known to be
false at dispatch. Take a delivery reservation at the appropriate phase so a
cancelled attempt cannot block a later valid activation. The
[wider law-callback audit](../compatibility/law_callback_readiness_2026_11_07.md)
covers these source contracts; native scheduling and save/load remain unverified.

<a id="life-02"></a>

## LIFE-02 — Startup completion and country readiness are separate prerequisites

Law-activation callbacks also run during history setup and can add a journal
entry before history adds its authored opening entry. Where history owns that
initial entry, defer dynamic reconciliation until the startup bootstrap is
complete. A per-country readiness check does not replace this ordering guard;
the startup guard does not establish a later-created country's readiness.
Check both sequences for premature activation and duplicate entries.

<a id="life-03"></a>

## LIFE-03 — References are not backups

Annexation or country removal can destroy
characters, movements and other objects despite stored references to them.
Preserve required living actors before their owning country disappears and
restore them after the receiving country is ready. Capture ruler and heir
before moving either, because succession can change the next accessor.

A reversible enforcement needs a receipt for the people actually moved. Refresh
their identities at enforcement, since succession can occur after play setup;
on reversal restore that pair rather than an unenforced, stale opening snapshot.
Source-executed annexation fixtures can verify this ownership boundary, but the
native callbacks and restored roles still require replay.

<a id="life-04"></a>

## LIFE-04 — Preserve every required identity

A live adult list or aggregate faction
projection may omit minors, exiles and unrepresented advisers. Use the required identity records for lifecycle transfers; do not
reconstruct people who actually died. Skip `transfer_character` when the
character already belongs to the receiving country.

<a id="life-05"></a>

## LIFE-05 — Inheritance is field-specific

Sharing a country definition does not prove
that an active journal entry, counter, list or completion flag was inherited.
Inspect native inheritance before adding copies. Copy retained progress before
initialisation can overwrite it, and do not regrant a completed reward.

<a id="life-06"></a>

## LIFE-06 — Check evidence before replacing native inheritance

Missing explicit
technology grants in a helper do not prove missing research. Compare completed
technologies, active research, the creation origin and the founding date.
A fixed technology floor can erase the intended inheritance behaviour.

In 1.15.2, `create_country` checks whether the new country can enact its
origin's laws before it receives land. A geographical requirement can therefore
cause the engine to select another law in the same group. For a required
founding law, test the tag's eligibility before land transfer and run the
founding effect with an alternate law already active. Replay from before
formation and check the active law's activation date.

<a id="life-07"></a>

## LIFE-07 — Create the intended territory explicitly

General release actions may
include historical land outside the proposed settlement. Verify the actual
footprint and subject relationship before marking setup complete. Do not
release and re-annex a country merely to present a direct-rule option.

<a id="life-08"></a>

## LIFE-08 — Government refresh can replace a scripted ruler later

Installing the
ruler after law changes is insufficient if a subsequent native callback selects
another. Use the native temporary retention guard only in helpers that read it,
and let it outlive the refresh. `keep_current_ruler_var` is not honoured by
every government-change helper; it is not a universal succession lock.

<a id="life-09"></a>

## LIFE-09 — Create formations before commissioning their commanders

Commissioning
first can create an unwanted default formation. Select the intended commander,
create the authored formation, then assign the commander to it. Source ordering
checks cannot prove the engine avoids extra formations; do not sweep-delete
existing armies to hide the symptom.

<a id="life-10"></a>

## LIFE-10 — Inherited markers can activate unrelated native content

Country
replacement, revolution and restoration can preserve flags with Vanilla
consumers. Inspect those readers and already-queued events before assuming a
later cleanup hook prevents the inherited behaviour.

<a id="life-11"></a>

## LIFE-11 — Native formation replaces cultures and absorbs only some subjects

In 1.15.3 the native formation path does these things in order. It changes the
tag, replaces the founder's primary cultures with the definition's roster, puts
back former primaries that pass `inherit_primary_culture`, annexes direct
puppets, vassals, personal unions and crown lands of matching culture and country
type, takes their land inside the footprint, then calls `on_country_formed`.
Tributaries, protectorates and nested subjects stay out. Variables, journals and
modifiers survive the tag change.

- Record the founder's primaries beforehand if any must survive. `possible` should
  check that the record is current, because no earlier hook runs at the founding.
- Annex or release the remaining subjects in the `on_country_formed` handler.
- Keep the footprint small when neighbours' land must not be seized, and put the
  real territorial test in `possible`. The required state count is rounded, so a
  low fraction of a one-region footprint asks for nothing.
- The formation must name at least one region, but the founder need not hold any if
  the rounded count is zero. It does need a primary culture shared with the definition
  and a strictly lower tier.
- The control count ignores land held by tributaries and protectorates. Nine regions
  at 0.11 round up to one, so use 0.05 when subjects may hold them all.
- The game skips annexable subjects whose country type differs from the founder's.
  It takes footprint land from the rest if their culture doesn't match, and removes
  any left landless. Annex the skipped ones in the handler and block formation while a
  subject you mean to spare holds footprint land.
- The formation window has no effect preview, and once every requirement is met its
  hover shows only the state count. Give each requirement one short line and put the
  detail behind a nested hover (`#tooltippable;tooltip:<key> #b text#!#!`), whose text
  gets no script scope. A journal or first requirement needs a sentence or two on the
  consequences, no more. DP found the longer versions unreadable twice.
- Show the effects in the founding event, with the game's own lines where there are
  few. Wrap those that print a line for every pop or homeland in a `custom_tooltip`
  with a body, which shows one line and still applies its effects.
- Run the effects in the event's option only if they can wait for the answer
  (KwaNguni, Sotho-Tswana). Mzansi and Azania apply theirs when the tag changes, and
  their events repeat them with `show_as_tooltip`. Mzansi cannot wait, because the
  monthly record of the founder's primaries would be overwritten while the popup is
  open and its 1% and 5% conversions depend on that record.
- Never add working effects to an event that only reports a founding. A popup opened
  before the update would apply them a second time.
- Decide whether a break-away client should hold the formation up. An uplift check
  that looks only at decentralised countries passes the moment one wins its
  independence.
- `was_formed_from` reads the whole tag history. Use it instead of a founder flag.

This order comes from read-only static inspection of the 1.15.3 macOS binary, not
from an observed formation. DP's replay of Mzansi and Azania remains pending.
