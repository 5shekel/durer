# Burin · Dürer resistive touch plate

**[Open the interactive assembly guide](index.html)** in a browser. The page
works offline with its neighbouring JS, CSS and PNG files. Select a label or
part to zoom in. Progress is stored in the current browser when available.

**[Open the populated 3D view](index.html#3d)** · [Front close-up](populated.png) · [Rear LED close-up](emitter.png)

Use **Components** to compare parts with bare lands. In **3D view**, drag
to rotate, Shift-drag or use two fingers to pan, and scroll or pinch to zoom.
**Flip** switches sides. **Glow** simulates an active output. The offline
models show generic package shapes, illustrative markings and lead dress;
use the assembly key for orientation. They are not mechanical fit models.

[Gerbers](burin.zip) · [Individual layers](layers/) · [Detail](detail.png) · [Before / after](comparison.png) · [Plot checks](checks.txt)

![Front, ENIG with black mask](front.png)

The gold strokes are the **front copper itself**. The hatching carries the
signal across each electrode. Short curved bridges link nearby marks within
the shading. SENSE spans about 56 mm across the picture, with DRIVE farther
right and an unconnected band between them. Above y = 153 mm the plotted
SENSE area is about 225 mm² (previously 24.81 mm²), DRIVE about 45 mm².
Bridge the two regions with two fingers or a test resistor.

![Electrical islands highlighted for reference only](locator.png)

## Front assembly

![The twelve hand-solder openings highlighted by net](assembly.png)

The upper half of [the comparison](comparison.png) shows revision `e41c091`;
the lower half shows the new overlapping, tapered cuts. The pad shapes are
part of the same copper regions as the drawing. Individual mask openings
expose the centres for hand soldering. No stencil is required.

Coordinates are millimetres from the top left, increasing right and down.
The colour key and all markings in this document are off-board.

|Part|Fit|Centre x, y|Orientation looking at the art|
|---|---|---|---|
|Q1|BSS138, SOT-23|158.05, 154.60|Gate upper left, source lower left, drain right|
|R1|10 MΩ, 0603|154.60, 154.60|Vertical, gate to ground|
|R2|10 kΩ, 0603|161.45, 157.80|Horizontal, AIN to supply|
|R3|1 MΩ, 0603|170.00, 154.65|Horizontal, supply to DRIVE|

The three larger, irregular wire lands follow the wheel from left to right: **GND**
(156.5, 158.9), **AIN** (159.7, 160.4), **+3 V** (163, 161.2).
Hand-solder fine leads and strain-relieve them. Keep flux off the high-impedance input.

## Window lights · rear assembly

![Simulated amber light through the nine roof windows](windows.png)

Use **nine prewired amber 0805 LEDs** (flat emitting face, two fine leads,
no built-in resistor, rated for at least 5 mA) and **nine 470 Ω 0603**
resistors. The rear lands take the short wires, not a bare 0805 package.
There is no milled opening for a projecting reverse-mount lens.

![Rear LED and resistor placement, already mirrored for assembly](rear-key.png)

1. Flip the plate **left to right**, keeping the top edge up. D1 is now
   upper right. The Gerbers use front coordinates; only the key is mirrored.
2. Solder R4–R12 vertically, one above the right lead of each emitter.
   Fit D1/R4 first and check its light transmission before bonding the rest.
3. Centre each LED **lens against the laminate** over its clear patch.
   Attach with a small amount of clear nonconductive adhesive, keeping
   the emitting face unobstructed. Verify polarity before trimming the leads.
   Tin and solder the cathode (−) to the left irregular land, anode (+)
   to the right. Keep the leads insulated where they cross other copper.
4. Before testing, check for shorts and remove flux. A removable opaque
   backing over the LEDs can reduce light leaking toward the rear.

All nine parallel branches switch together. For each branch the path is
`+3 V → 470 Ω → LED anode → LED cathode → AIN → Q1 → GND`.
Two tented vias connect the rear rails to J1's supply and active-low output.
At a nominal 2.0 V LED drop and AIN near ground, expect about 2.1 mA per
window, 19 mA total, plus 0.3 mA through R2. Use an isolated 3 V source
capable of at least 30 mA, e.g. two AA cells. AIN is now a loaded output;
weak touches may give partial brightness and a higher low voltage.

## Bench test

The [reference circuit](https://wiki.idiot.io/_media/pasted/20201005-063537.png)
has a resistive input and active-low output. R3 adds series current limiting.
Test with an isolated 3 V battery and a high-impedance meter. AIN should be
near 3 V open (windows dark) and fall toward ground with 100 kΩ across the two
coloured regions (all windows lit). Verify recovery after removal. The glow
PNG is an illustration, not measured brightness. No bench test yet.
This exposed PCB finish is for finger or resistor
testing; direct licking needs materials qualified for oral contact.

## Fabrication

* Two-sided, **320 × 217 mm** overall, gently bowed profile, rounded corners.
  Front and rear copper and solder masks, profile and metric plated drill.
  Tent both 0.30 mm vias on both sides. Do not drill or mill the windows.
* Specify **natural translucent FR-4**, nominal 1.0 mm, ENIG, thin copper
  (½ oz target), and opaque black mask on both sides. Black-core material
  blocks the light. Support this large thin panel in a frame. Request a
  sample using the intended laminate, weave and mask: light spread, tint
  and contrast between gold strokes depend on the stackup.
* The front mask follows the engraving with nominal 0.075 mm relief before
  web cleanup. The rear mask blocks stray light. Each window has a
  copper-free and mask-free centre on both faces, with FR-4 left intact.
  Preserve floating copper as artwork and the small mask dams at terminals.
* Ask CAM to check the dense decorative strokes and slivers against the
  chosen process before etching. The artwork uses a 25 µm sampling grid and
  rounded feature filtering, **not** a guaranteed minimum width. Do not
  automatically delete isolated marks. Obtain a proof of both copper and mask.
* `proof.py` independently renders the Gerbers with gerbv. It checks the five
  live nets, their sampled isolation, twelve distinct exposed solder lands and
  continuity through five areas of hatching after simulated edge loss. It
  also checks both feed-throughs, the 36 rear lands, LED branch connectivity
  and minimum clear window centres against the four plotted layers.
  The measurements are raster estimates, not full vector fab DRC.

## Rebuild

From this directory run `python3 engrave.py` and `python3 proof.py` with NumPy,
OpenCV, SciPy, Pillow, DejaVu Sans and gerbv installed. The first script
writes the five RS-274X files, plated drill and archive directly from `../DP815897.jpg`;
the second reads the layer files to make the previews and measurements.
