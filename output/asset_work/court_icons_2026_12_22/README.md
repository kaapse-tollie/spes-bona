# Secure Pledge and Chiefly Federalist icons

GPT-image drew both icons on 22 December 2026 using Vanilla and SB icons as style
references. DP also supplied photographs of Nguni cattle for the pledge design.

| Original | Game file | Finish |
| --- | --- | --- |
| `chiefist.png` | `gfx/interface/icons/ideology_icons/ideology_leader/ideology_leader_sb_chiefist.dds` | Shields and their shadow lifted off the generated enamel, tinted cooler and laid over SB's native `sb_ideology_leader_background.png`. |
| `secure_pledge.png` | `gfx/interface/icons/generic_icons/sb_secure_pledge.dds` | A mottled Nguni cow above an open hand. Keep the 120 × 120 canvas intact to preserve the turquoise shadow and transparent margins. |

Three Nguni shields bound by one band stand for autonomous chiefdoms in a federation.
`build_icons.py` rebuilds both files, using `tools/dds_mipmaps.py` for complete mip chains.
In-game rendering is pending DP.
