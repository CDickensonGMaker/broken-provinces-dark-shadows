# UX DESIGNER — if it does not read at 44 px it did not happen

The roster is judged at the RTS camera, and this project already owns the instrument: the 44 px
squint strip on every roster render. Everything below is measured against it.

## What reads at 44 px, and what does not

**Reads:** overall silhouette, helmet shape, presence of a shield, pole length, shoulder mass,
and *value* (light vs dark).

**Does not read:** face detail, bracers (leather L92 on a bare arm at L100 is a faint band —
already logged as debt), belts, trim, and any two garment cells within ~15/channel of each other.

The 8/19 clothing pass is the proof: the archer and the siege crew measured within **8 per
channel** of each other and read as the same man, while every value gate passed. Caleb saw it
before any number did.

## Therefore an upgrade must change SILHOUETTE or VALUE, or the player cannot see it

| tier step | what changes in the outline | reads at 44 px? |
|---|---|---|
| t1 -> t2 | jerkin adds shoulder mass, helm gains a brim | yes |
| t2 -> t3 | pauldrons break the shoulder line, mail lifts value | yes |
| t3 -> t4 | cuirass + greaves; legs go hard-edged and bright | **strongest** |
| t4 -> t5 | tabard + cloak; a colour mass and a new outline | yes |

That ladder works *because* it is armour, not texture. **Do not try to show an upgrade with a
texture change alone** — two cells that both passed every value gate still read as the same man,
and the fix was a different garment *structure* (vest-plus-hose vs tabard), not a different
colour.

## Veterancy gets a non-silhouette channel

Since equipment owns the silhouette, veterancy takes:

* the **unit card** chevrons — primary, it is where the player looks to decide;
* the **regiment banner** — `regiment_banner.gd` already exists, it is a flat quad, and it costs
  nothing per man;
* at most one **plume on the front-rank leader**.

**Never a per-man change for veterancy.** 40 men x 4 levels is a combinatorial trap for a signal
the player reads off the card anyway.

## On the blue, since it lands on these same units

Caleb: *"i also dont like the look of the blue clothing textures it doesnt read well."* He is
right and the 8/19 numbers say why — `set8_cw4` post-lift sits at rel_sd 0.474 with a hue that
collapses toward the grey armour worn over it.

Medieval 2 and Shogun 2 both solve this the same way: **the faction colour is a small,
high-saturation accent on a desaturated garment** — a tabard, a sash, a shield device, a banner —
**never the whole leg**. Our sword&shield currently wears blue hose *and* carries a blue shield,
which is why he reads as a blue leotard. The fix is to pull the blue up into the tabard/shield
and let the body go to wool, leather and undyed linen. That is a separate work order, but it
should be scheduled against the roster this council names, not before it.
