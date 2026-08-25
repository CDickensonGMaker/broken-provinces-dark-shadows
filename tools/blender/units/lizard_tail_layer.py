"""THE LIZARDMAN PERSONALITY LAYER, as numbers.  Plain CPython -- no `bpy`, so
the wave can be unit-tested and read without opening Blender.

Caleb, 2026-08-24: *"tails wiggle when they do things"*.

WHAT THIS IS
------------
An ADDITIVE travelling wave on `tail_01..tail_04`, written into a RACE-PREFIXED
DERIVED COPY of each human clip the lizard roster plays.  The human clips are
immutable truth: nothing here ever opens `human_empire_units.blend` for write,
and every derived clip's non-tail channels are the source's, copied bit for bit
(`action.copy()`, then tail curves ADDED -- the sources key `mixamorig:*` only,
so "additive" and "assigned" are the same thing on these four bones).

THE FOOTAGE, AND WHAT EACH NUMBER CAME OUT OF IT
------------------------------------------------
Watched before authoring, per the charter's footage-first rule:

* `youtube.com/watch?v=28FzV5OHqMU` -- Komodo dragon walking, BBC.  Sampled at
  8 fps into a 6x6 sheet.  What it shows, and what each observation bought:

  1. The tail PARKS out to one side for 4-6 sampled frames, then sweeps across
     in 2.  It is not a sine; it dwells at the extremes.  -> `H3 = 0.18`, a
     third-harmonic term (`sin x + 0.18 sin 3x`).  Third and not second: an odd
     harmonic keeps `f(-x) = -f(x)`, so the wave stays symmetric side to side.
     A second harmonic would flatten one side and sharpen the other and the tail
     would read as permanently biased to the left.
  2. The base leads and the tip trails -- at the extremes the tail is a C, and
     while the base is already sweeping back the tip is still out, so it becomes
     an S.  -> a per-segment phase LAG (`LAG_DEG`), not a rigid pendulum.
  3. The tail LIFTS as it reaches each extreme and drops as it crosses the
     centre -- twice per lateral cycle.  -> the pitch term at DOUBLE frequency,
     `-cos(2x)`, at `PITCH_RATIO` of the lateral amplitude.
  4. Excursion grows from root to tip; the base of the tail is thick and barely
     bends.  -> `SHAPE`, and the smallest number in it is at the ROOT, which is
     also what the open `lz_spearman_fiber_belt` defect needs (see BELT below).

* `youtube.com/watch?v=Hf9tTZS8xYc` -- lateral undulation, top-down.  Confirms
  the wave TRAVELS caudally along the body rather than the whole axis swinging
  as one, and that a bit less than one wavelength spans the visible length.
  `LAG_DEG = 50` puts 150 deg across the four bones -- 0.42 of a wavelength over
  the tail, i.e. one travelling C, which is what both clips show.

* `youtube.com/watch?v=tNt-EG4rTVY` -- savannah monitor at rest.  A resting
  lizard's tail is STILL.  This is why the idle amplitude is the floor of the
  band and not the middle of it: the shipping idle is the one place a metronome
  would be most obvious.

Documented reptile locomotion (the relation the gait lock encodes): axial
lateral undulation in walking lizards runs at ONE complete cycle per STRIDE,
with amplitude increasing caudally.  So on any clip whose feet show a clean
stride signal, the tail's period is the stride period -- never a free-running
frequency that would beat against the legs.

`LAG_DEG = 50` is also the project's own precedent: the shipped
`CLIP_tail_sway` in `lizardmen_units.blend` measures 52 deg of lag from
`tail_01` to `tail_02` (dominant quaternion channel, zero-crossing offset).
This layer keeps that and extends it down the chain.

AMPLITUDE IS SOLVED, NOT TYPED
------------------------------
Per-bone degrees are NOT hand-set.  The authored quantity is the tail TIP's
peak-to-peak LATERAL EXCURSION IN WORLD MILLIMETRES, because that -- not a bone
angle -- is what survives to 44 px.  `SHAPE` fixes the relative distribution
down the chain; a single scalar `S` is solved per clip so the measured tip
excursion hits the clip's target.  Targets come from the clip's own measured
ENERGY, so the layer is "subtle on idle, stronger on walk/attack" by
construction rather than by assertion.

    target_mm(E) = T_IDLE + (T_MAX - T_IDLE) * clamp(E / E_REF, 0, 1) ** 0.6

The band: 1.55 m figure at 44 px is 35.2 mm/px, and the RTS camera (azim 40,
elev 20) projects a lateral world offset at about 0.7 of full, so 50 mm of
world excursion is about 1 px.  T_IDLE = 75 mm is therefore ~1.5 px -- the
smallest excursion that can still move an outline pixel, which is all that is
needed against a shipping idle that is a STATIC POSE (measured: HE_shoulder_idle
has energy exactly 0.0).  T_MAX = 200 mm is ~4 px; past that a 44 px figure
reads as a wagging dog, which is not what "wiggle when they do things" asks for.

BELT
----
`lz_spearman_fiber_belt` already cuts `lz_spearman_tail` at the root (4 triangle
pairs, recorded open item 2026-08-24, awaiting Caleb's nod on a 20 mm edge
raise).  This layer does NOT fix it and must not worsen it.  Two things protect
it: `SHAPE[0] = 0.32` keeps the root segment the quietest in the chain, and the
belt is bone-parented to `mixamorig:Spine` (measured), so it does not track the
tail at all -- the verifier measures overlapping triangle PAIRS on every frame
of every derived clip against the rest-pose baseline.
"""
from math import cos, pi, radians, sin

#: third-harmonic content of the lateral wave -- "dwell at the extremes, sweep
#: fast across the middle".  ODD harmonic, so no side bias.  See footage note 1.
H3 = 0.18

#: per-segment phase lag, base -> tip.  Footage note 2; also the measured lag of
#: the project's own shipped CLIP_tail_sway (52 deg tail_01 -> tail_02).
LAG_DEG = 50.0

#: vertical (lift) amplitude as a fraction of the lateral, at DOUBLE frequency.
#: Footage note 3: the tail lifts at both extremes and drops through centre.
PITCH_RATIO = 0.35

#: relative lateral amplitude of tail_01..tail_04.  Footage note 4 (caudal
#: growth) and the belt defect (quietest at the root).
SHAPE = (0.32, 0.55, 0.80, 1.00)

#: target tail-TIP peak-to-peak lateral excursion, world millimetres.
T_IDLE = 75.0
T_MAX = 200.0
#: energy at which the target saturates, in the units of `clip_energy` below.
#: 2.5 x the measured energy of HE_pole_walk -- HE_pole_run (2.33) and
#: HE_death_left (2.53) are the clips that reach the top of the band.
E_REF = 2.5
E_EXP = 0.6
#: HE_pole_walk's measured energy (m/frame, mean bone-head speed, RMS over the
#: clip).  The denominator of E_rel, so the walk is 1.0 by definition.
E_WALK = 0.020806

#: free-running tail period when a clip has no stride to lock to, in frames at
#: 24 fps.  NOT invented: it is HE_pole_walk's own stride period (30 frames),
#: so an idling lizardman's tail beats at the tempo he walks at.
FREE_PERIOD = 30.0

#: how many frames the wave ramps in over, on a clip that does NOT loop.  A
#: one-shot must enter with the tail neutral or it pops against whatever idle
#: was playing.
RAMP = 4

#: a clip is treated as LOOPING when its own pose at the last frame returns to
#: the first (root translation removed) within this, in millimetres.
LOOP_TOL_MM = 5.0

BONES = ("tail_01", "tail_02", "tail_03", "tail_04")


def _shape_norm():
    """Peak of |sin x + H3 sin 3x|, numerically, so `S` means what it says."""
    return max(abs(sin(x * pi / 2048.0) + H3 * sin(3.0 * x * pi / 2048.0))
               for x in range(4096))


SHAPE_NORM = _shape_norm()


def target_mm(energy_rel):
    """Tip peak-to-peak lateral excursion asked of a clip of this energy."""
    t = min(max(energy_rel / E_REF, 0.0), 1.0) ** E_EXP
    return T_IDLE + (T_MAX - T_IDLE) * t


def cycles(period_frames, loops, gait_bin, gait_clean):
    """How many complete tail cycles the clip carries.

    A LOOPING clip must carry a whole number or the loop pops, so this is the
    only place the integer constraint lives.  Gait wins when the feet give a
    clean signal -- one lateral cycle per stride is the documented relation and
    a tail that beats against the legs is worse than no tail at all."""
    if gait_clean:
        return gait_bin
    if loops:
        return max(1, int(round(period_frames / FREE_PERIOD)))
    return period_frames / FREE_PERIOD          # non-looping: fixed 30-frame beat


def phase(f, f0, period_frames, n_cycles, i):
    """Wave phase for bone `i` at frame `f`."""
    return (2.0 * pi * n_cycles * (f - f0) / period_frames
            - i * radians(LAG_DEG))


def yaw_pitch_deg(f, f0, period_frames, n_cycles, i, scale, env):
    """(lateral, lift) in DEGREES for bone `i` at frame `f`."""
    x = phase(f, f0, period_frames, n_cycles, i)
    lat = (sin(x) + H3 * sin(3.0 * x)) / SHAPE_NORM
    lift = -cos(2.0 * x)
    a = scale * SHAPE[i] * env
    return a * lat, a * PITCH_RATIO * lift


#: race tokens that a derived clip REPLACES rather than stacks on top of.
RACE_TOKENS = ("HE_",)


def derived_name(src):
    """The race-prefixed derived name.

    RULING 2026-08-25 (coordinator, after cross-agent divergence): the derived
    clip REPLACES the source's race token rather than prepending to the whole
    name -- `HE_sword_walk` -> `LZ_sword_walk`, mirroring the undead layer's
    `UD_sword_walk`, and matching the mesh prefixes already in use
    (`lz_`/`ud_`/`or_`/`gb_`/`tg_`).  The VAT manifest is keyed on these names.
    A source with no race token (the cavalry's `CAV_BEAT_*`) simply takes the
    prefix, since there is nothing to replace."""
    for t in RACE_TOKENS:
        if src.startswith(t):
            return "LZ_" + src[len(t):]
    return "LZ_" + src
