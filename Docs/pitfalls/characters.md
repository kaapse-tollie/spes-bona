# Characters, templates and political roles

Read when: Templates, identity, careers, traits, succession records or character roles.

[Topic index](../../common_pitfalls.md) · [Repository instructions](../../AGENTS.md)

Engine-specific claims concern investigated Victoria 3 1.14.x builds. Recheck
against the target build and preserve each rule's evidence limits; see the
[version and evidence guidance](../../common_pitfalls.md#evidence-and-version-limits).

<a id="char-01"></a>

## CHAR-01 — Names are not identity keys

Check template, lineage, dates and existing
creation paths before adding or reusing a historical character. An absent local
character may be exiled, dead, retired or deliberately ineligible. Where an
identity must be created only once, `is_template_used` is safer than checking
only for a living local instance.

<a id="char-02"></a>

## CHAR-02 — Template dates do not schedule births

Trace eligibility → creation →
exported handle → registration. A newborn introduced at a variable date needs
age relative to creation, rather than a fixed birth date that makes late
introductions older. Reusing an existing identity must not reset its age.

<a id="char-03"></a>

## CHAR-03 — Use native adulthood for political eligibility

`is_adult` and portrait
ageing have different thresholds. Copying the portrait age into candidature
or regency rules can delay political adulthood.

<a id="char-04"></a>

## CHAR-04 — Historical status does not prevent career expiry

A long-lived authored
politician may need `set_career_length` after acquiring the role. That does
not extend life or protect against other scripted removal. Compare IDs, career
dates and death evidence before diagnosing disappearance; a template correction
does not resurrect an already-deleted save record.

<a id="char-05"></a>

## CHAR-05 — Explicit traits do not disable default generation

Even `traits = { }`
can receive random personality and skill traits through `trait_generation`.
Control generation on the affected templates where required, preserving native
experience and Child bookkeeping. Do not replace the global default to
stabilise a small cast.

<a id="char-06"></a>

## CHAR-06 — Evaluate traits in the role actually held

Universal, ruler, commander and
interest-group-leader modifiers apply in different contexts. A trait's name
does not establish its effects, and repeated or differently scoped blocks must
not be flattened into assumed engine totals. Check native office bonuses before
adding another scripted contribution.

<a id="char-07"></a>

## CHAR-07 — Native helpers can carry hidden role and scope assumptions

The inspected
`commander_coup_strength` includes an unassigned bonus outside its commander
gates and reads `root.owner`. Reusing it for civilians or from a foreign root
can therefore miscalculate or fail. Check the internal predicates and capture
the actual character before adapting a role-specific calculation.

<a id="char-08"></a>

## CHAR-08 — Keep presentation separate from political mutation

A card showing
allegiance should not repeatedly overwrite ideology. Refresh dependent
eligibility when roles or interest groups change, while preserving unrelated
commitments and claims. Capture outgoing commitments before succession clears
dead references.

<a id="char-09"></a>

## CHAR-09 — Understand dependency-owned lifecycle hooks

CMF's `no_heirs` mechanism
kills newly generated heirs in `on_heir_born`; it is not a native generation
switch. Authored appointments must coordinate with that callback, preserve
independently owned blocks and release their own block when it is no longer
needed. Callback timing requires engine verification.

<a id="char-10"></a>

## CHAR-10 — Transfer does not detach a registered political constituency

A court may intentionally count some foreign royal exiles. A refused or banished
visitor therefore needs explicit registry/home removal, not just
`transfer_character`, when the design removes their political following.
Source-executed fixtures reproduced the residual house weight; preserve the
separate intended treatment of royal exiles.

<a id="char-11"></a>

## CHAR-11 — A persistent house is not the office its head holds

Reassigning a royal household ID on every accession changes the represented
constituency and can duplicate a junior claimant's own weight. Keep authored
house identity separate from ruler/heir roles; assign explicit founders before
inheriting membership. Count living members once through the selected head.
Changing that head changes which recorded commitments represent the total,
not the members' private records. Across a split, preserve the actual home
country and place principal contenders explicitly so neither belongs to both
war rosters. Source-executed house and snapshot tests establish accounting;
native succession, character transfer and shared GUI still require replay.

<a id="char-12"></a>

## CHAR-12 — Character maintenance must follow the active story

Moving a succession-dependent story out of an institution does not update the
guards inside its shared character helpers. A live monthly caller can still do
nothing if selection requires the former institution's flag. Trace both the
caller and internal gates; retain life, adulthood, retirement and renunciation
requirements. Test an active successor story after the original institution
ends, with a dead claimant and a newly eligible heir. The
[partition follow-up](../compatibility/chiefdoms_followup_2026_11_14.md) reproduces
the failed selection in source fixtures; native return, role attachment and
mortality remain separate engine checks.

<a id="char-13"></a>

## CHAR-13 — Resolve template defaults with history overrides under dictatorial transfer

Victoria 3's startup history validator rejects a character who holds both
`ruler = yes` and `ig_leader = yes` under a Dictatorial or Hereditary transfer
of power—even when `ig_leader = yes` comes from the character template rather
than the history `create_character` block. When an approved design requires the
starting ruler to chair an interest group under dictatorial transfer (for
example, `ORA_gerrit_maritz`), override `ig_leader = no` in history, grant
`add_character_role = politician` and the intended leader ideology inside
`on_created` so lobby display and `on_game_started` see the politician role, and
assign `set_as_interest_group_leader = yes` (with an idempotent ideology check)
in `on_game_started_after_lobby`. Confirm both day-one offices and the absence
of startup history errors in-game.
