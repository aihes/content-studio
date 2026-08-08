# Why this works

Short. Read once; everything else in the skill follows from it.

## 1. A morph is a correspondence problem, not a transition

Two outlines can only interpolate if they are the *same data structure*: an
ordered ring of N points. Once they are, morphing is arithmetic — point *i*
walks to point *i*. All the difficulty is in deciding which point is which.

Three conditions must hold, and all three are necessary:

1. **Same point count.** Resample both.
2. **Same winding direction.** One clockwise and one counter-clockwise makes the
   shape turn inside-out on the way across. Detect with signed area.
3. **Corresponding start index.** Even with 1 and 2 satisfied, if point 0 of A
   sits at a tip while point 0 of B sits on a flank, the whole outline twists.
   Find the rotation offset that minimises total travel.

Miss any one and you get the same visible failure: the outline folds through
itself.

## 2. Satisfying all three is still not enough

Here is the part that is not obvious, and the reason the first version of the
花 animation was broken.

Picture both outlines as loops of beads. A long, thin, hooked stroke carries
most of its beads along two long edges. A fat petal spreads them evenly around
an oval. Even with matching counts, winding and start index, bead *i* on the
stroke may sit at the far tip while bead *i* on the petal sits on the side. It
has to cut diagonally across the shape to get there, crossing other beads'
paths — and the outline pinches.

**Uniform arc-length sampling does not produce semantically matching points
between shapes with different perimeter distributions.**

## 3. The fix is to change the question

The naive formulation quietly couples two unrelated things:

- what the thing **looks like** (intrinsic shape)
- where it **is**, which way it **faces**, how **big** it is (extrinsic placement)

Separate them.

Move each shape into its own canonical frame first — centroid to the origin,
principal axis (from the second moments) rotated to +x, scale normalised to unit
RMS radius. Now you are asking *"what does this shape look like in its own
terms?"*, and the answer is comparable across shapes: the stroke's tip lands on
the petal's tip because both are the far end of the principal axis.

Interpolate shape **there**. Interpolate position, angle and scale **separately**,
then place the result back.

The dent disappears — not because you tuned anything, but because you stopped
comparing incomparable things.

> The 180° ambiguity in the principal axis is real: an axis is a line, not a
> direction. Disambiguate by pointing it at the farthest vertex, or two shapes
> can end up canonically flipped from each other.

This idea is much older and broader than animation — it is the same move as
Procrustes analysis in shape statistics, bind-pose vs world transform in skeletal
animation, and how variable fonts interpolate weight. **Find a representation in
which two things become comparable.**

## 4. The free bonus: two clocks

Because shape and placement are now separate interpolations, they can run on
*different schedules*.

Offset the shape change ~14 frames behind the travel. The piece is already
flying outward before it visibly stops being its old self.

Geometrically this is pointless. Perceptually it is the whole difference:

- synchronised → the eye reads two pictures cross-fading
- offset → the eye reads one object opening

## 5. The two layers

- **Geometric layer** — find a coordinate system in which the two shapes are
  comparable. This decides whether it is *clean or mush*.
- **Perceptual layer** — separate what can be separated, then offset it in time.
  This decides whether it is *beautiful or merely correct*.

A build that only does the first ships something technically right that nobody
wants to watch. A build that attempts the second without the first ships
something charming and visibly broken.
