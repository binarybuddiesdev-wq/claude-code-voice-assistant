# The ring on weaker graphics: how it stays smooth

Written 28 December 2026 as a note on a fault, and rewritten on 29 December, when it was repaired.

## Goal

The 3D ring moves smoothly on every laptop, also on one with 8 GB and built-in graphics: at least 30 pictures a second while something happens. It stays a live 3D ring, strong computers keep the full look, and nobody has to choose anything.

## What was wrong

On a laptop with 16 GB and Intel UHD 620 graphics (i5-8365U, 1920x1080) one picture took about 90 ms. The ring jerked and then stood still.

| Cause | Repair |
|---|---|
| The old mechanism looked only while the ring moved at full speed, not while it waited or Claude worked | It looks at every picture, and knows how often one should come in each state |
| Its average began at a made-up 16 ms and was still rising at the second look. So it believed that lowering had not helped, went back to the full picture and gave up for good | It counts only the pictures since the last change, needs two slow looks, and goes on trying |
| It lowered only the sharpness. But the 168 blades were worked out four times for each picture, once for each strip of the smooth edges, so even the last step was too slow | The first step takes away the strips and makes the blades simpler |
| `strain()` in `friday/ui/window.js` stopped the ring after 12 slow seconds, while nothing had been lowered yet | Only when nothing is left to take away |
| Windows' "Animation effects" was off, which the app takes as "less motion" | Works as designed |
| Drawing could start before all scripts were loaded | Repaired in `bc56c72` |

## The steps

`STEPS` in `friday/ui/src/engine.js`. Measured on 29 December with the graphics chip's own clock, on an i7-13620H with Intel UHD graphics, 1894 x 940 points, in a test browser with sample data:

| Step | What is drawn | ms for a picture |
|---|---|---|
| 0 | Everything: edges four times smooth in strips, fine blades | 12.0 |
| 1 | As sharp, edges smoothed in one pass, simpler blades | 6.3 |
| 2 | 80 % as sharp | 4.0 |
| 3 | 64 % | 2.7 |
| 4 | 50 %, fewer points of dust | 1.8 |
| 5 | 40 %, without the glow | 1.1 |

Glow and frosted glass cost only 0.3 ms at step 3, so they stay. Words and buttons are drawn by the browser and are always sharp.

## How it finds the right step

- Two looks of half a second in which pictures come late, and it jumps at once to the step that fits by these numbers. It does not go down one by one.
- After 30 calm seconds it tries the next sharper step for a moment. When that is too much, it goes back within a second and waits twice as long before the next try, up to ten minutes.
- When even the lightest step changes nothing, it is not the drawing: a screen that shows only 30 pictures a second, or a busy processor. Then everything is given back.
- A chip with a known weak name (UHD Graphics 620, HD Graphics 4400), or a computer with little memory, begins with a lighter step. That is only a beginning; it rises when it can.

## What was tried

- In `tests/test_page.py` (`TheEngine`) imitated laptops that need 5 to 900 ms for the full picture run through `frame()`: they become smooth in every state, stay calm, and a strong one never changes.
- The real page with each picture drawn eight times, which takes as long as on that laptop. Before: 10 pictures a second, still after 12 seconds. Now: 30 while Claude works, about 44 while it speaks, from the third second on.
- The real window on the computer with 32 GB: it stays at step 0.

**Not tried:** the real laptops with 16 GB and 8 GB. `engine.quality.step` says in which step it is.
