# TECHNICAL DIRECTOR — count the variants before anyone promises them

## What a "unit" actually costs us today

Measured on the shipped human roster: 574-895 tris, 41 bones, one shared 0.142 MB sheet, and a
body whose vertex hash is identical across every variant (`e1409081`). A variant is a **UV
translation plus an armour object set**. That is genuinely cheap — but only along the axes the
pipeline was built for.

| axis | cost of one more | safe? |
|---|---|---|
| garment cell | one cell + a value lift, asserted unique per unit | **cheap** |
| face cell | one of 259, translation only | **cheap** |
| armour tier | library pieces, one translation each, gated | **cheap** |
| helm | vertex edit of one 124-tri donor, tri-count invariant | **cheap** |
| **new body proportions** | new vhash, new gates, breaks the shared-body law | **expensive** |
| **new rig** | retarget the whole animation library | **forbidden here** |

**The roster this council names must therefore be entirely expressible as cells + armour + helm +
prop.** Any unit that needs a different *body* (a mounted rider, a war wagon crew, a dragon) is
not a roster variant; it is a separate asset with its own schedule.

## The three that are not humans on the human rig

* **Cavalry (brdhrs, knights, keelers)** need the horse, which is REJECTED and unbuilt. The rider
  is a human-rig variant and is nearly free; **the mount is the whole cost.** Cavalry is blocked
  behind the horse rework, not behind this roster.
* **Artillery (cannon, mortar, volley gun)** are props with a crew. The crew is `siege_crew`,
  already built. **The guns are the work**, and the armory's siege inventory needs auditing before
  anyone promises three.
* **Dragon** is a monster on nobody's rig. Out of scope for this council.

## The number I can defend

18 roster entries, of which:

* **13 are foot** and share one body, one rig, one sheet -> ~44 armour configurations total.
* **3 are cavalry** -> blocked on the horse.
* **1 wagon chassis** with 4 barrel props -> replaces 5 filed ids.
* **1 general** -> t5, the tier that is already built and unused.

## The thing I want on the record

**Equipment variants must be BAKED, not runtime.** Godot cannot swap 40 men's armour per frame
cheaply, and the D1 renderer fence (sprite MultiMesh, ~300-skeleton ceiling) is deferred but not
repealed. Build each tier as a discrete exported set, pick one at spawn, never mutate mid-battle.
This also keeps the assets engine-agnostic, which is Caleb's standing ruling.

**And the animation library is indifferent to all of this.** Armour is separate objects
bone-parented to a rig that does not change. Whatever animation loop gets built next works on
every tier of every unit for free. **That is the argument for settling the roster before
animating, not after.**
