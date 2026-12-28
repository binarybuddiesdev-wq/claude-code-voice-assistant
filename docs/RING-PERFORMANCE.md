# The ring lags on weaker graphics: what we know and what to do next

Written 28 December 2026. **Not fixed yet.** This is the note to start from.

## Goal

The 3D ring moves smoothly (at least 30 frames per second, about 33 ms per frame) on the developer's 32 GB laptop, on 16 GB laptops and on 8 GB laptops. It stays a live 3D ring.

## What was seen

On a laptop with 16 GB and Intel UHD 620 graphics (i5-8365U, 1920x1080) the window lagged, and the ring looked like a still picture or was missing.

| Cause | State |
|---|---|
| Windows "Animation effects" was off: the app then treats it as "less motion" and stops drawing at rest (`calm()` in `friday/ui/scene.js`) | A Windows setting, turned on. Works as designed |
| Drawing could start before all scripts were loaded, fail once and never start again: sky without ring | Fixed in `bc56c72`. A public download has it only after a new release |
| The ring itself is too slow on this graphics chip | **Open** |

## What was measured

A test browser with sample data, not the app itself. The CPU was at 100% from other programs, and timings swung widely, so **use these to compare, not as exact numbers**. Time to draw one frame:

| Setting | ms |
|---|---|
| As now | 90 |
| Resolution about 60% of now | 56 |
| Resolution 40% of now | 36 |
| No edge smoothing and one pass, resolution as now or slightly lower | 43 |
| Resolution about 60%, and no smoothing, glow or frosted glass, one pass | 26 |

- Switching off a single effect (glow, smoothing, strips, frosted glass, dust) made no clear difference.
- The page's own work for the frosted glass is small (0.2 ms).
- Before and after `67c3d5a` ("needs less memory") the speed was about the same (10 to 13 frames per second), so **undoing that commit does not help**.
- RAM does not look like the limit; the graphics chip does. No 8 GB laptop was tried.

## Why the app does not help itself today

- `tune()` in `friday/ui/src/engine.js` can lower the resolution in steps (1, .8, .64, .5). It gives up when a step does not help enough, which noisy timings can cause.
- `strain()` in `friday/ui/window.js` freezes the ring when pictures stay slower than 45 ms for about 12 seconds. In a test it froze the ring while `tune()` had not lowered anything (`slower` was 0).

## Options

1. **Automatic quality (recommended).** Time the frames and lower resolution, then edge smoothing and the four strips, until 30 frames per second are reached. Freeze only as the last resort. Strong laptops keep the full look.
2. **A setting "Ring quality": Full, Light, Still.** Simple and predictable, but everyone has to choose. Can be added to option 1.
3. **A recorded or flat ring on weak laptops.** Cheapest, but the live 3D feel is lost.

## Next steps

1. Decide: is a slightly softer ring on weaker laptops acceptable, as long as it moves?
2. Measure again with other programs closed, in the app itself.
3. Build option 1: write the test first (`tests/test_page.py`, class `TheEngine`), change `friday/ui/src/engine.js`, build `engine.js` again (see [HOW-IT-WORKS.md](HOW-IT-WORKS.md)), and check `strain()` against it.
4. Try it on the 32 GB laptop, a 16 GB one and an 8 GB one with built-in graphics.
