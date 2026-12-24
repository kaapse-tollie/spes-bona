# Victoria 3 1.15.3 fresh-campaign replay

**Status on 24 December 2026 — pending DP.** Cold-launch Steam public build `27028128` with all DLC, CMF `1.68.2 + sb-1.15.3-r2` first and SB `0.23.14` second. Use fresh 1836 campaigns and disposable branches from named saves. For each case record the playset, displayed checksum, tag, date, active laws and modifiers, observed result, and a screenshot, save or relevant new log lines. [Implementation report](1_15_3_implementation.md)

## Cases

| ID | Checkpoint and action | Expected outcome and evidence |
| --- | --- | --- |
| 01 | At a fresh Southern African start, inspect the startup log, the map and active journals. Advance six months. | **Second 12 Dec 2026 launch confirmed all seven WP2 defects and both regency duplicates clear; post-WP3 replay pending.** Remaining cleanup retired six obsolete variables, four superseded legacy events (`sb_bechuanaland_corridor.010`/`.034`, `sb_nam.014`/`.200`), and five unread flag diagnostics, and updated JE outcome headers (`#b ...#!\n`) and hoverable `#tooltippable` modifier tooltips + formatted country links across all SB JEs (`UI-15`). Cold-launch the edited playset, verify the 15 cleaned diagnostics no longer appear, verify bold outcome headers with line breaks and hoverable modifier tooltips (including `je_sb_cape_politics`), confirm initial ownership and firearms journals, and advance six months. |
| 02 | Open the army-law and pop political-strength breakdowns in a fresh ZUL or GZA campaign and a fresh BST campaign. Inspect officers, soldiers and aristocrats separately. | Amabutho grants **15 / 2 / 5** and Chiefly Levy **10 / 1 / 2.5**, in that order. Capture the law contribution and a representative pop’s breakdown, including other active modifiers. |
| 03 | From each customary law, inspect ordinary army reform before and after completing firearms modernisation. In a country with an ordinary army law, inspect an otherwise eligible reform. Include National Militia with its military-treaty power-bloc condition. | The firearms tooltip blocks the customary reform until completion. Other native conditions still apply. The ordinary-law control uses its usual eligibility. Record the disabled reason and the first eligible enactment. |
| 04 | Inspect Peasant Levies, Warrior Caste, Professional Army, National Militia and Mass Conscription under comparable conditions. | The law breakdown shows the officer, soldier and applicable aristocrat additions in the implementation table. Record displayed units and active law separately from resulting interest-group clout. [Seven-law table](1_15_3_implementation.md#spes-bona-overrides) |
| 05 | Pause a fresh campaign at day one. Inspect Kashmir and Pashtunistan homelands, then South Australia in province debug view. Cross-check the Cape, split Natal/Zululand, the Vegkop frontier and the Hereroland coast. | Both Asian regions list Kho. Province `xD67B75` belongs solely to `SAS` in South Australia. The Southern African partitions retain their authored owners and homelands. Record the region, province and owner for any discrepancy. |
| 06 | In a party-using country, follow a dominance amendment through enactment and passage. Compare a member of its party with a non-member. Cancel one enactment and start another. | An existing member receives the matching eligibility exception and +1,000 joining weight while the amendment is enacting or active. The non-member follows ordinary CMF eligibility. Record the party, amendment, membership and weight in each branch. |
| 07 | Pin a multi-bar SB entry, a single-bar entry, an international situation and an organisation. Open the Bechuanaland Corridor in its ordinary and Boer–Britain modes. Exercise pinning, hover targets and the expanded journal. | Each pinned entry appears once in its CMF group. Stacked bars have the shared six-point gap and distinct hover targets. Bechuanaland hides its influence bar in Boer–Britain mode and restores normal visibility when applicable. Capture each mode. |
| 08 | As overlord and as dominion, inspect the relationship and the proposal descriptions. In eligible native treaty negotiations inspect the new protectorate and tributary articles. | SB’s dominion descriptions agree on the 10% payment and elective ordinary-war participation. Native treaty choices and acceptance tooltips resolve the intended parties. Record each relationship and displayed obligation. |
| 09 | Follow a regional land route and a naval route on the fresh map. Include Hereroland’s building port and check the Benin and Bas Congo river cases with corresponding Vanilla controls. | Record the selected port, formation, route, arrival or failure, and any new pathfinding log lines. Compare each native control on the same build. [Naval graph check](../../tools/check_naval_network.py) |
| 10 | From a fresh Zulu start, exercise the Contested Crown movement and a Chiefdoms uprising case from their established checkpoints. | Record movement identity, law demand, eligibility, callback recipient and outcome. Check the regional gate with an unrelated owner as a control. [Chiefdoms replay cases](../zulu_thirteen_chiefs_runtime_matrix_2026_11_10.md) · [Contested Crown contracts](zulu_contested_crown_contracts_1_15_3.json) |
| 11 | In the Building Browser under CMF `1.68.2`, right-click a building’s expand button to open `1.15.3`’s `ConstructionAmountMenu`. | **Passed (DP, 12 December 2026).** Reported clear in-game under CMF `1.68.2 + sb-1.15.3-r2`; upstream CMF `00_MPM_building_browser_panel.gui` still omits `1.15.3`’s `tooltip_enabled` guard in source, so no GUI patch was added to `sb-1.15.3-r2`. |

## Patch 0.23.14 · Delayed scripts that never ran

**Pending DP replay.** The named saves are DP’s own. The game overwrites `autosave.v3`, so copy it before playing.

| Checkpoint and action | Expected result |
| --- | --- |
| Cold launch and start a campaign. Read `error.log`. | No new line names `sb_diamond_surveys.txt`, `sb_mineral_discoveries_on_actions.txt`, `sb_maritz_on_actions.txt`, `sb_jameson_raid_events.txt` or `on_monthly_pulse_character`. |
| `autosave.v3` of 1 January 1880. Play to 2 February. | Mzansi is told of diamonds in Zambezi, with room for 2 to 7 levels of Diamond Mines. No new `Invalid owner for scope type 78` appears. |
| Play on for ten years. | About seven more finds in all, spread over Zambezi, Transorangia, West Transvaal, Northern Transvaal, Drakensberg and Botswana. Any one region can miss out for the whole ten years, at odds of about one in four. |
| In a copy, hand one of these regions to another country. | Finds there go to the new owner if it has Dynamite (Transorangia), Pumpjacks (West Transvaal) or Pneumatic Tools (the others). Without it, nobody finds anything there. |
| `kwazulu_bloed-rivier-buildup-sb23-12-1838_02_01.v3`, or a new campaign. Play to 2 October 1838. | Gerrit Maritz dies, whatever his office or country. If he still governs ORA, it gets a new ruler. A save from later in 1838 loses him on the first of the next month, 1 January 1839 included. |
| `kwazulu_post-bloed-rivier-sb23-12-1838_02_01.v3`, which is really December 1839. Play two months. | Maritz lives on, as in every campaign already past 1 January 1839. |
| `kwazulu-por-doesnt-deploy-to-front-sb-23-11_1857_09_10.v3`. Play five weeks. | Marthinus Pretorius no longer has Youth. |
| New campaign in which he is not appointed first. Play to late October 1854. | He keeps Youth until his 35th birthday on 17 September 1854 and loses it within a month. |
| Have Gaza annexed before 1853 while Soshangane lives. Play to June 1858. | If he belongs to a living country that is not decentralised, he can die again. |
| Open the Jameson Raid’s rising and let 182 days pass without one. Then settle the Uitlanders’ franchise before the month ends. | The failure is recorded on day 182, once. |
| The same, with a rising that is still being fought when the 182 days end. | Nothing is recorded until the rising ends. |
| Let an AI Britain start the South African War by itself. Play one Gaza succession and one Swazi accession of Mawewe. | Each opens as before. |

## Patch 0.23.13 · Launch warnings, court recognition, levy limits, national journals and formations

**Pending DP replay.** The named saves are DP’s own.

| Checkpoint and action | Expected result |
| --- | --- |
| Cold launch. Read the variable and flag lines in `error.log`. | None of the eleven lines reported for 0.23.12 returns. |
| November 1843 save. Play to February 1844. | First Fruits is held in January, once, and the houses that join either movement are named. A save made late in January waits for the next one. |
| Recognise an heir. Recognise somebody else. Then let the heir take the throne. | The heir has Recognised Heir, worth +20 popularity. It moves to the new heir and ends at his accession. |
| Recognise a child, then let him inherit under a regent. | The child king does not keep the modifier. |
| Recognise a prince, then let him flee into exile or settle at another court. | He loses Recognised Heir at the next monthly check. |
| Recognise an heir and let him take the throne while the old king is still alive. | He does not keep Recognised Heir, and the court has no recognised heir until you choose one. |
| November 1880 save, or any with a challenged king. Let him die while you are still choosing between the two contenders. In another branch, let him die while the uprising gathers. | The window or the uprising ends, and nobody keeps its recruitment bonuses. One ordinary succession for him opens, with candidates of its own. |
| A grown Cetshwayo backs Mpande, who claims the throne. Let Mpande die while another king’s accession is still waiting to be settled. | Cetshwayo claims for himself and keeps his own supporters, and still does once that king is confirmed. |
| A chief whom the king promised the Council, or an amaKhosi house that backs him, has also promised its support to Cetshwayo later. Abolish the Council, then let Cetshwayo take up his own claim. | The house left the king over the Council and stays uncommitted. |
| The same, but with a civil war in which Mpande and that house end up on opposite sides. Let Mpande die, and let the king win. | The house is still uncommitted after the war. |
| With Chiefly Firearms Contacts active, open the amaKhosi movement and hover over its attraction. Do the same with The Southern Firearms Bargain. | Both lines show the rifle icon. |
| Any country under Chiefly Levy. Open a state’s barracks and conscription centre. | At most 10 barracks and 20 conscription levels. Barracks already above 10 stay, but none can be added. A conscription centre above 20 falls to 20 by itself. |
| Become a subject with A Nguni Nation active, then break free. | The journal stays and shows that we must not be a subject. It can be completed once we are free. |
| The same with the Sotho-Tswana Nation, the Pan-Southern Bantu Movement and both Transvaal unity journals. | As above. The Transvaal journals still end if their partner republic is gone or becomes a subject. |
| October 1884 save. Play one month. | Independent Xhosa has lost Frontier Pressure, and it does not come back. |
| Fresh 1836 campaign. Open Zambezia and compare its split states. | 55 arable land without tea, and room for 1 coal mine, 2 iron mines, 10 logging camps and 3 fishing wharves. One gold field is known. |
| Research Pneumatic Tools while holding part of Zambezia. | Room for 5 more coal mines, and one notification. |
| In other campaigns, research it first. Then gain your first land in Zambezia, once by taking a state and once by founding a colony. | The same room and notification arrive with the land. |
| Hand Zambezia to another country afterwards. | Nothing more is added. |
| January 1880 Mzansi save. Play one month. | Room for 5 coal mines in Zambezia and one notification, because Mzansi already has Pneumatic Tools. It does not happen again. |
| Observe an AI Portugal with Mutual Funds that has not yet formed the Mozambique Company. | It works towards the company with cotton in Moçambique, Zambezia or Lourenço Marques, and with tea in Moçambique only. |
| Open the KwaNguni, Sotho-Tswana, Mzansi and Azania requirements. Lock a tooltip and hover over any words that open another one. | Every requirement fits on a line or two, and the further tooltips are complete. The Sotho-Tswana list has none. |
| Form KwaNguni while sharing Lourenço Marques. Hover over the event’s choice. | Both modifiers come first, with +20% assimilation and +25 prestige. Below them are the claims, Nguni as the only primary culture, a line saying that Lourenço Marques keeps its homelands, and the 5% conversion. |
| Form KwaNguni with no homeland left to claim. | A loyalist line replaces the extra claims. |
| Form Mzansi straight from Zululand with Socialism, and leave the event open for a month before answering. | 5% of Nguni-family pops and 1% of Sotho-Tswana pops convert at the founding, and nothing changes when the event is answered. |
| Form Mzansi from KwaNguni at three distances from its founding: within 10 years, between 10 and 20, and after 20. | Within 10 years the event says that its assimilation bonus replaces the earlier one. From 10 years that line is gone. National Unifier lasts 20 years, so the event lists it only after that. |
| Form KwaNguni without land in Zambezia but with the Maseko as a vassal or puppet. | We gain a claim on Zambezia. |
| Form Azania with and without No Colonial Affairs already in force. | The event lists the law only when the founding enacted it. |
| Load a 0.23.12 save with the Mzansi or Azania event still open, and answer it. | Nothing is applied a second time. |

## Patch 0.23.12 · Zulu succession, Chiefly Council, civil-war armies and formations

**Pending DP replay.** The named saves are DP’s own, all from 0.23.10 or 0.23.11.

| Checkpoint and action | Expected result |
| --- | --- |
| Any save from before Mpande gives up his claim. Force him to renounce. | Cetshwayo claims for himself and keeps his supporters. |
| April 1843 save. Wait a month. | Cetshwayo has his own claim back. |
| January 1844 save. Wait a month. | Mbuyazi stands for himself. Mpande’s claim stays dropped, and His Father’s Son does not fire for him. |
| Any save in which Mbuyazi or Cetshwayo backs a father who has not renounced. Open the court. | The son’s own coalition and its members are listed as standing behind his father. The father’s total counts them once. |
| March 1845 save, where Mpande has already renounced. Wait a month, then open the court and the journal list. | Mbuyazi claims for himself. A house that serves somebody else but has promised him its support later is listed separately. KwaNguni and Pan-Southern Bantu appear under Potential. |
| Confront a son who backs his father. | He cannot be chosen, and the tooltip says why. |
| Present a son and let him come of age while his father rules. | He backs his father. If his father is dead or gone from court, he claims for himself. |
| October 1874 save. Wait seven months. | Prerogative moves within a month. If the uprising is still brewing after six, the succession settles without a war and a message says so. |
| The same wait, but let the new king die before the six months are up. | A fresh succession opens with its own six months. |
| Before answering a succession’s war choice, let either contender die. | The window closes by itself and the succession is judged again on the claims that remain. |
| ZUL with a rival above 25% of pledged Prominence, while another uprising is brewing. Try to have him killed. | Unavailable, with the reason shown. No Prerogative is spent. |
| Recognised heir against a rival with 31%, then 40%, of pledged Prominence. | No challenge at 31%. A challenge is possible at 40%. Without a recognised heir the threshold is still 30%. |
| November 1880 save. Wait a month without answering. Reload and answer it instead. | Left alone, the war choice closes by itself. Either way there is no war and Uthumbu is confirmed. |
| Any earlier save that leads to a civil war from two or more states. Compare barracks before the split and a week after, without disbanding anything. | The totals match, or rise to one each if there were fewer than two. No levies or conscripts on either side. `debug.log` has nine “SB court war forces” lines for each side. |
| The same war, after it ends. | Conscription is available again. The old levels do not return by themselves. |
| March 1881 save. | Both sides keep the armies they already have. |
| New ZUL game. Open movements. Later enact and repeal Chiefly Council. | amaKhosi exists from the start. The repeal event names the chiefs who leave and lists every effect. amaKhosi Activism climbs over the following months. |
| ZUL with Chiefly Council. Let a foreign power enforce Regime Change. | The law goes, but no event fires and nobody is penalised. |
| ZUL below 0 Prerogative. Wait for The Terms of Service and accept the Council. | It never appears at 0 or above. The law gives +100 Authority and the Prerogative breakdown shows +20. |
| ZUL, amaKhosi constitutional revolt. Win as the king. | The king keeps his throne, even with a more prominent royal at court. |
| The same revolt under a child king’s regent, then under a republic. | The child king keeps his throne. The republic keeps its own laws and ruler. |
| First Fruits with uSuthu or amaKhosi above 0% Support. | Houses that join a movement are named. Princes with a claim never join. |
| Before 1 March 1867, start an ordinary play against an AI Boer country. Play a country that is not Boer and has no alliance, overlord or power bloc in common with the others. | Every other free AI Boer or Afrikaner country joins its defence. One at war, in another play or under truce with the attacker stays out. Check that a country merely undecided about another play is still called. |
| Attack an AI Boer subject of another country. | The other free AI Boer countries join, even when the overlord leads the defence. They stay out if the demand is only against the overlord. |
| Great Trek, Natal and Bechuanaland scripted plays. | No Boer country is added to them. |
| October 1884 save. Wait a month, then open KwaNguni. | Blocked by independent Xhosa, which has lost Native Warbands. |
| Uplift any chiefdom, Sotho-Tswana country or Socialist Development State. | Native Warbands disappears with the uplift. |
| Mzansi and Azania in the formation window. | Mzansi lists requirements only. Azania opens with two short lines. The effects are now in the founding events (0.23.13). |
| Lourenço Marques in any running save after a month, once Gaza took up Tsonga. | Machangana is a homeland and Shangaan is not. |
| Observer run to 1860. Watch Zululand. | amaKhosi does not cause constant uprisings. |

## Patch 0.23.11 · Southern Bantu union, Zulu Court and Gaza AI

**Pending DP replay.** The named saves are DP’s own.

| Checkpoint and action | Expected result |
| --- | --- |
| New 1836 ZUL game. Open the MTB v ORA play. | Joining MTB is blocked with a reason. Joining ORA stays open. |
| 1842 save. Let a month pass, then watch Cetshwayo gain a supporter. | His coalition, including the newcomer, counts for Mpande and shows as carried through Cetshwayo. |
| ZUL, demand that a claimant renounce. Click twice before answering. | One pop-up. A refusal shows +25 Prominence and +10 Popularity. |
| 1894 save. Answer both queued pop-ups. | Only the first has any effect. |
| ZUL, let the ruler die. Repeat with a child king under a regent. | Prerogative falls to 0 at once and stays there until the succession settles. |
| ZUL with no living adult claimant. Advance through several Januaries. | Each January carries a 10% chance of the distant brother’s event. He joins the court as a claimant. |
| ZUL, change trade law. | Reach falls by 5, 10 or 15 points under Mercantilism, Protectionism or Free Trade. Progress Conditions lists every law’s effect. |
| 1885 save, before forming. Open KwaNguni. (Both chiefdoms border the founder here, so an indirect border needs another game.) | Blocked until XHO and MTB are uplifted or annexed, including one reached only through another chiefdom. A foothold in Lourenço Marques is enough. |
| 1919 save. Open Mzansi. | Blocked: all five subjects are above 25 Liberty Desire. The tooltip never shows “Never”. |
| Same campaign, with subjects at 25 or less. Mozambique owns all of Zambezia and the Cape owns part of Natal, so first take a foothold in Zambezia and the rest of Natal. Complete the movement, then form Mzansi. | Vassals and tributaries both join. Claims cover every Southern Bantu homeland outside the new borders: at least Eastern Cape, Botswana, Bechuanaland, Zambezia and Zambia, plus Griqualand West, Namaqualand and Moçambique unless already owned. State names update and `sb_formation.040` fires once. |
| Eligible socialist founder, including one outside Southern Africa. Form Azania. | Azania appears under formable nations. The founder’s cultures are kept. Bantu vassals and puppets join, whether or not they share the founder’s recognised status; all other subjects keep their land. Formation is blocked while a non-Bantu vassal holds land in West Transvaal. |
| Observer run to 1845. Watch Gaza from the first day. | Both SB strategies are in place before the first monthly update. Solvent on low taxes, the Tsonga movement suppressed, Lourenço Marques held more often and Zambezia being incorporated. Vanilla strategies return when the journal ends. |
| Observer run past Malaria Prevention. | Each eligible European power gets one event and 7,500 progress. No event follows in a save where a European great power already has it, even when that power later learns something else. |
| 1900 save with a diamond-field holder that has no Anglo-African, Boer or Afrikaner primary culture. | The labour journal closes without applying its rewards. |
| Cape, Boer and British-culture (GBR) diamond-field holders, before and after founding De Beers. | The Cape and Boer countries may found it; GBR may not. Rhodes takes the company only under an Anglo-African primary culture. |
| Before and after researching Egalitarianism. | Promote Social Mobility unlocks with it, for the Zulu Court and Gaza too. |
| ZUL court and a chiefist leader’s tooltip. | Secure Pledge and Chiefly Federalist use their new icons at every size. |

## Patch 0.23.10 · Mzansi, Borwa, Azania

0.23.11 replaces the Mzansi and Azania formation rows below. Neither uses a decision any more.

| Check | Expected result |
|---|---|
| Gaza King's Preference endorsements | Either endorsement costs 100 Authority until succession and the neutral third option grants +5 Prestige with no Authority cost. The permanent 90-point warning no longer appears, and the coup warning appears only when its conditions are met. Consolidation .090.b → 20% non-Nguni radicals and .102 shows the Tsonga proverb. |
| New Gaza wars snapshot | Either victory removes only the new defeat penalties, the result persists after reload and the older active war keeps its existing state. |
| Zulu AI multi-state preparation before .004 | Preparation runs for AI sides only and ends on the weekly check once both sides have recruits in their assigned regular and levy battalions and each participating army has a target of 100 organisation, or after 42 days at the latest. Measure supplies and compare the first battle and reserves with 0.23.9. Player control cancels both. No instant grant occurs. |
| NGN claims and JE access | NGN gains no new north or west Transvaal claims and keeps its existing independent claims. The journal entry opens only while the opening country is independent, has Pan-Nationalism and holds every living centralised Southern Bantu rival as a direct subject or through annexation. Uplift then reaches accessible decentralised neighbours through subjects. |
| Nine whole regions requirement | All nine held whole and every required direct puppet or vassal at 25 liberty desire or less passes. Retest with 26, a foreign port and an extinct tag. National Supremacy and 25 fervour in the opposing family. |
| Mzansi and Borwa formation | Mzansi shows a black hoist and Borwa shows blue. Each gains its new primary cultures, 1% of the opposite individual cultures, homelands and a ten-year 20% assimilation refresh. The Gaza-origin contest with Portuguese support carries into Mzansi and survives the month 23 reload. |
| Azania formation with 9 or 10 whole direct African states (9 ✗, 10 ✓) | Formation requires Pan-Nationalism, Socialism, Mass Propaganda, Council Republic and either Racial Segregation or Cultural Exclusion. All African primaries with at least one Bantu culture are kept, Bantu cultures from every whole homeland are added and all Bantu homelands are claimed. Herero and Damara both remain founder primaries and Nguni appears only if its homeland is held whole. No Colonial Affairs is enacted automatically on founding. |
| Azania backlash | Each foreign holder hit once, including through ports and deep subjects. 0 for African, -50 for Middle Eastern, -100 for others, mixed groups halve the largest loss |
| Union of Socialist Azanian Republics | The socialist name and star both appear under Council Republic, both remain after repealing No Colonial Affairs alone and both disappear when Council Republic ends. The Liberation Front recruits African cultures only, with Bantu weighted 3 for pops and 5 for agitators. |
| SDS uplift and AI integration at 0 liberty desire | Uplift adds no primary cultures and only successful integration adds Bantu primaries. The AI subject always accepts, and the human subject can decline and gains nothing. Losing either law converts to protectorate or tributary (recognised or unrecognised Azania respectively). Restoring the law does not reverse it. |

## Patch 0.23.9 · Southern Bantu balance and succession

**Pending DP replay.** Use a fresh campaign for the opening population, law and homeland checks. Keep separate branches for each outcome.

| Check | Expected behaviour |
| --- | --- |
| Pause on 1 January 1836, inspect individual pops, advance one day, hold the opening event and reload. | Gaza’s two regions have their territorial penalties. The 30% non-Nguni radical increase applies once. Answering .001 starts the movements and training penalty. Check .030 for 1% radicals or 1% loyalists. |
| Check Chiefly Levy before and after firearms reform. Inspect the Ndebele map before and after the retreat. | Weekly experience gain is −40% under Chiefly Levy. Reform still allows the law to be kept. Eastern Transvaal is the only starting homeland for the Ndebele. The later Zambezi grant remains. |
| Hold Gaza’s .090, then branch to each answer. Try both formations with target subjects at 25 and just over 25 liberty desire. | Only .090.b opens the Nguni route for Gaza. Independence still applies. Any subject due to be absorbed with liberty desire above 25 blocks formation. |
| Use the June 1843 save before the second annexation. Also test the reverse order, a partial transfer and a prior sale. | The unsold Eastern Transvaal claim passes from Swaziland through Zulu to Gaza or through Gaza to Zulu. Partial transfers and sales do not award an inherited claim. |
| Use the January 1858 Gaza contest. Compare recognition, an unpaid pledge, paid aid, interdiction and stopping. | Recognition adds 25 relations. A shipment costs Portugal £750 and adds 0.50 coup progress. Interdiction reduces this to 0.25, costs Gaza £100 and lowers relations by 1. Neither pays when aid stops. Verify national support in both bars. |
| Test month 24 with and without aid. Strike at 75 suppression and 70 coup progress, then just below 70. Compare both war winners. | The rival wins a tie. Below 70 the strike suppresses him. A funded rival’s coup or war victory adds 1,000 Involvement in each region once, even after funding stops. Only a civil war victor gains 25 lifetime popularity. |
| With Swaziland alive, defeat Mawewe as king and as challenger. Check both countries after reunion. | Swaziland receives the same man. Roughly 2% of each eligible Shangaan or Machangana pop from Gaza’s Lourenço Marques moves to its capital. Ordinary Tsonga stay. Only his later accession in Swaziland grants the hidden claim. |

## Patch 0.23.8 · Gaza consolidation

**Pending DP replay.** In `gaza_bound-too-quick-sb-23-7_1839_07_08.v3`, the journal had already closed on 5 July. The Lourenço Marques state total still showed 122,183 radicals while its pops had 182,694. Use the earlier saves below to check when turmoil updates.

| Checkpoint and action | Expected result |
| --- | --- |
| From `gaza_10-sb-23-7-1839_07_04.v3`, leave the seat choice open, then choose the north. Check days 29 and 30 after answering. Repeat with the south. | Only the north starts a 30-day wait. Verify that turmoil updates before success is possible. At expiry, 25% turmoil or positive obstinance still blocks completion. The south still needs to incorporate Zambezia while held. |
| From `gaza_bound-too-quick-sb-23-7_1839_07_08.v3`, try both answers and let the event expire in a third branch. | Gaza defaults to the shared court. Its Shangaan pops and characters become Machangana, and 1% of each Tsonga pop in Gaza joins them, subject to rounding. Check population totals and the red Nguni warning. The other choice retains Shangaan, assimilation and the unification route. |
| Complete an inherited Gaza journal as Nguni under Strict-Historical. Inspect the choice and let it expire. | Only the assimilation choice appears. The nation keeps its Nguni primary culture. |

## Patch 0.23.7 · Map editor replay

The editor export adds four land roads into Lourenço Marques. The exported binary and farm locator file are pinned as authored. The Natal and Eastern Transvaal farm hubs now point to the editor placements in `x7ACC38` and `xA30505`.

| Route | Spline endpoints |
|---|---|
| Eastern Transvaal to Lourenço Marques | City `121100` and wood `26404` |
| Northern Transvaal to Lourenço Marques | City `121200` and wood `26404` |
| Zululand to Lourenço Marques | Port `25703` and port `26403` |
| Zambezi to Lourenço Marques | Mine `25402` and mine `26402` |

Offline checks confirm all four roads stay in their two endpoint states. Four internal Lourenço Marques strips retain their geometry under new IDs. The 24 existing points rewritten by the editor each move by one float32 step and retain their raster pixels.

**Pending DP replay.** Cold-launch the intended map stack and reproduce the Gaza–Zoutpansberg deployment from a fresh war. Verify that a front is available and formations can deploy. Check the launch and war logs for the anchor, harbour and travel-node conditions in `SUP-05`. [Release gates](../../tools/deferred_release_gates.json)

## Patch 0.23.6 · Pending DP replay

Use fresh campaigns. The 0.23.5 saves document the faults and cannot exercise new play admission or ownership records.

| Checkpoint and action | Expected result |
|---|---|
| Before committing Gaza to the 1847 Oranje–Basotho play, remain interested, then branch to each side. Try a sway, a withdrawal and a call-in after war starts. | Interest alone changes nothing. AI-History waits for war before restoring permanent force levels. Commitment ends both the Basotho edge and Oranje disarray on the surprise roll, preserves New Tactics and cancels Transvaal retries. Check immediately, one day later and after withdrawal. The AI grants stay off for that play. |
| Join an unrelated simultaneous play involving one recipient of a frontier bonus. Compare with Player Challenge off and on. | The shared country loses its timed grant for good. The other participant retains its own. Only eligible enemies may receive Player Challenge assistance. Existing buildings, troops and completed one-off actions remain in place. |
| Intervene in Blood River, the Zulu–Swazi war, the Gun War and both Klip River plays. | Check both sides. AI grants clear. Reverse the £10,000 Swazi grant only once while its muster is active. Check resistance and Klip River escalation separately. |
| In the Contested Crown, first observe two AI factions, then take either side or join as a foreign power. | Both factions lose the AI supply discount and farm throughput. Both keep +0.75 food security. Only a scripted muster suspends native conscription. |
| Start Gaza in 1836 and follow both compacts. Delay one raid popup. | First opportunity in month 4. Later opportunities are 9–15 months apart from dispatch. The 12-month grievance refreshes without stacking. Direct rule costs 50% Authority and 100 Bureaucracy. Tributary rule costs 50% Influence. Extending exemptions gives 1% loyalists in 0.23.9. Completion still offers 20%. |
| At succession, inspect the two scores at 99.75 and the remaining months at normal and scaled UI sizes. Exercise Muster and paid choices in `101.b`, `111.c` and `112.b`. | Both labels fit. A player can borrow only below the credit limit. Default blocks payment. AI needs cash. Check the actual debit and a held option after reserves change. |
| Branch before either score reaches 100 and before month 48. | Suppression alone exiles the rival. A completed coup wins ties, seats the rival without war, exiles the incumbent and applies 5% local non-Nguni radicals and 12 months of Uneasy Succession Compromise. An unresolved contest starts mobilisation at month 48. The same journal stays open through war, with insurrection if only one state remains or mobilisation fails over 12 months. |

### 0.23.6 spline editor notes

The 0.23.6 network lacked the three direct links proposed below. The 1855 Gaza–Zoutpansberg save showed a missing front. These editor notes record the proposed routes. Coordinates are game **X, Z**, with PNG row `3615 − round(Z)`. Each crossing lists two adjacent land pixels.

| Route | Suggested anchors and crossing |
|---|---|
| Northern Transvaal (1212) to Lourenço Marques (264) | Existing city `121200` (4775.44, 944.19) → new wood `121204` (4804.74, 976.02) → existing wood `26404` (4847.52, 943.87). Cross `x9EC141` (4812, 970) into `x00BE56` (4813, 970), then curve through `x1DAC75`. This province pair shares 15 pixel edges. |
| Zululand (257) to Lourenço Marques (264) | Farm `25701` (4824.40, 846.22) → port `26403` (4838.21, 907.76). Cross `x904EBE` (4835, 881) into `x3083D0` (4835, 882). |
| Zambezi (254) to Lourenço Marques (264) | City `25400` (4807.68, 1109.34) → mine `26402` (4860.91, 1048.87). Cross `x6BA7ED` (4847, 1050) into `x89F9FC` (4848, 1050). |

Northern Transvaal has only its city anchor. Check each missing anchor in the editor before linking it to the network. The authored locators and [state hub assignments](../../map_data/state_regions/04_subsaharan_africa.txt) differ within the state.

| Missing anchor | Locator X, Z | Province at locator | State file hub province |
|---|---|---|---|
| Farm `121201` | 4815.00, 958.00 | `x775CAE` | `x5C4C78` |
| Mine `121202` | 4748.00, 977.00 | `xDABE56` | `xD9521C` |
| Wood `121204` | 4804.74, 976.02 | `x9EC141` | `xC9D165` |

The [0.23.7 map editor replay](#patch-0237--map-editor-replay) records the actual exported anchors and pending deployment check.

## Gaza and Southern Africa

**Pending DP replay · GBR–GZA.** Start fresh in 1836 under Dynamic Historical with Player Challenge off. Seed 6 is the previous comparison. The October 1839 save already contains an East African play.

1. Check that Gaza's army HQ, Lourenço Marques and Zambezia are in Southern Africa and Moçambique remains in East Africa. Follow both court choices in separate runs. The ZUL–GZA annexation play should open in Southern Africa in either case. Record Egypt's current Involvement, eligibility, any sway and eventual side separately.
2. Watch for [early British subjugation of Gaza](east_africa_strategic_regions_2026_12_15.md#british-intervention-watch). Preserve a save before the first British move. Record the date, initiator, treaty or play, outcome and whether Britain already has Malaria Prevention. Flag any British subject relationship before the Zulu campaign.
3. Check Portugal with only Moçambique in East Africa. One qualifying state cannot establish Zanj. Charter MZQ before and after acquiring the southern holdings. The charter should include holdings already owned. Record any later acquisitions left with Portugal by Zanj expansion.

**Playtest SB 0.22.5.6 · Pending DP replay.** For the timing check, load `zul-str-swz-sb-22-6_1839_01_01.v3` after a restart. The Swazi campaign is active and the Blood River victory is recorded. Keep ZUL and independent GZA under AI control in Dynamic Historical. On a Swazi victory, check for one immediate decision or one queued `sb_frontier_ai_wars.041` at 3, 6, 9, 12, 15, 18, 21 or 24 months. Save and reload during a delay. A change of ruler or Gaza becoming a subject before the draw should end the attempt. A favourable draw (80%) should wait for peace, at least 50 Prerogative and the other launch conditions. The next eligible monthly pulse schedules the play seven days later. The other 20% ends the attempt. A save that already resolved the draw gets no second chance.

Open Prerogative before, during and after the Thirteen Chiefdoms contest. Only the participating country's journal should show movement support and its activism tooltip during the contest. Check that the row closes without a blank space and that Institutional Reach and both court sections remain visible.

For the [Lourenço Marques growth investigation](../research/lm_gaza_save_diagnostics_2026_12_15.md), use a fresh 1836 start for each comparison. Record the land split, employment, famine and population flows for both owners separately.

## Levy recruitment

**Playtest SB 0.22.5.2** — Replay `blood-river-buildup-sb-22-5_1838_02_01.v3` with Dynamic Historical and both sides under AI control. Check the top lighting on the metallic red Amabutho icon and **Traditional training** on the Zululand conscription centre. The method contributes +100 training plus +20 per level and retains 99 soldiers per officer. The saved centre has 19 levels, giving +480 if all levels count.

On the 30% **Zulu War Readiness** roll, check the Zululand conscription centre for a flat +1,000 Training Rate from readiness and verify that Dingane receives no Popularity bonus from the muster. On a fresh 0.23.6 campaign, readiness lasts 15 months and clears if the play ends early or a player commits to either side. Leaving the play must not restore it.

Check that AI Dingane gains 40 Prerogative (+20 for AI ZUL and +20 for Dingane), capped at 100. Up to three eligible backers of rival claimants should join his current coalition in order of personal Prominence. The eligible neutral representative with the highest personal Prominence should also join, even if no rival backers qualify. At the checkpoint Ndlela kaSompisi is the only eligible rival backer and Mkabayi is the leading neutral (71 Prominence). Check the rankings again when the play starts. Succession pledges should survive and later changes of participant should not repeat the award. The 70% outcome and player-controlled ZUL give none of these benefits.

Record the separate +10 Prerogative for chiefdom absorption (`sb_natal_crisis.026.a`) if that option starts the play. On this route the combined gain before the cap is +50 for AI Dingane with Zulu War Readiness, or +10 for a player or an unsupported AI.

Branch a fresh save before mobilisation under Amabutho and repeat under Chiefly Levy. Include protected incorporated subsistence employment and an unprotected control. At declaration and weeks **1, 4 and 12**, record reserve levels, ordered and raised battalions, manpower, soldier and officer hires, available workers, training and supply. The scripted rates are 0.30 and 0.60 respectively. Both laws allow recruitment from protected employment and cap conscription centres at 25. Chiefly Levy also carries `country_can_only_conscript_peasants_bool` (which in Vanilla restricts conscript battalions to non-mechanised infantry unit types — verify battalion eligibility separately from soldier and officer hiring). The archived 1.15.0 manpower figures provide a dated comparison for this exercise. [Historical levy baseline](evidence/1_15_2_implementation/levy_baseline.json)

## Blood River and court errors

The 15 December review found eight ORA mobilisation rejections in four distinct error logs. The 1 November diagnostic recorded three monthly rejections. The 13 December log recorded one monthly rejection and two when Transvaal joined. Two 15 December logs recorded one monthly rejection each. Only one log attributed the invalid-country errors to the court buttons. These are selected diagnostic logs, so they cannot establish a per-campaign rate.

**Pending DP replay.** Cold-launch with the February checkpoint above for Blood River and use a fresh error log for each control.

- Open and pin the Zulu court journal. Switch to observer and return to ZUL with the overview open, with the detail panel open and with both closed. Check Back, the pinned action count and both succession buttons. The 15 December log recorded 72 invalid-country errors per button and 432 from CMF’s organisation group check between 16:36:15 and 16:36:19. The active view is unknown.
- During the Chiefdoms contest, inspect the shared journal across a civil-war reunion. Check that the departed side’s roster disappears and the surviving country’s roster and intervention lines remain available to foreign participants.
- Let AI ORA enter the war and run through Transvaal’s entry and two monthly pulses. Confirm one new commando, no `Scope formation cannot be mobilized` rejection and no duplicate orders. Check that reinforcements mobilise or merge into the existing army. Native AI may act before the next scripted pass.
- Check Transvaal with several qualifying opponents and after a player joins with Player Challenge off. The delayed deployment should make at most one pass on each scheduled date and stop when the saved play no longer qualifies. In a separate XHO war, verify that a conscript-only army can still mobilise. The 1836 start save has six zero-manpower units in formation 385 linked to conscription centre 6283.

The 16:38:23 rejection came from the monthly callback during 19–24 July 1838. The 1 September snapshot records war 16777219 starting on 18 July, ORA formation 369099373 created on 21 July and marked `is_mobilized dead`, and four mobilised battalions in formation 384. This narrows the timing but leaves the rejected formation and native reason unknown. Snapshot SHA-256 `c7e1a801a6a16cd6db0c336ded513dad0761568235f64ed0348c6e62a2c3b724`.

## Matched battle replay

Use branches of the same pre-battle save for the existing firearms, Boer laager, Swazi muster or Basotho frontier comparison. Match the formations, technology, commanders, supply, terrain and mobilisation options. Record the active army law and political-strength breakdown before mobilisation, then both sides’ starting and ending manpower, dead, wounded, duration and result. The prior matrix defines each comparison and the casualty measures. [Matched battle configurations](1_15_2_runtime_matrix.md#matched-battle-replay)

Attach observations to the relevant case and named save. The five outstanding release gates retain their own acceptance criteria and owners. [Release gates](../../tools/deferred_release_gates.json)
