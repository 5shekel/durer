# Burin · Dürer resistive touch plate

**[Open the interactive assembly guide](index.html)** in a browser. The page
works offline with its neighbouring JS, CSS and PNG files. Select a label or
part to zoom in. Progress is stored in the current browser when available.

[Gerbers](burin.zip) · [Individual layers](layers/) · [Detail](detail.png) · [Before / after](comparison.png) · [Plot checks](checks.txt)

![Front, ENIG on black laminate](front.png)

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

The [reference circuit](https://wiki.idiot.io/_media/pasted/20201005-063537.png)
has a resistive input and active-low output. R3 adds series current limiting.
Test with an isolated 3 V battery and a high-impedance meter. AIN should be
near 3 V open and fall toward ground with 100 kΩ across the two coloured
regions. No bench test yet. This exposed PCB finish is for finger or resistor
testing; direct licking needs materials qualified for oral contact.

## Fabrication

* Single-sided, **320 × 217 mm** overall, gently bowed profile, rounded corners.
  Front copper, front mask openings and profile only. No holes,
  back circuitry or silkscreen. The outline follows the centre of the tool line.
* Specify **black-through laminate**, ENIG, thin copper (½ oz target), and
  black mask. The broad opening reveals the etched substrate between gold
  lines. Ordinary pale FR-4 with black mask alone will give a different result.
  The remaining mask covers the supply, ground and output traces and forms
  individual solder dams. Preserve floating copper as artwork.
* Ask CAM to check the dense decorative strokes and slivers against the
  chosen process before etching. The artwork uses a 25 µm sampling grid and
  rounded feature filtering, **not** a guaranteed minimum width. Do not
  automatically delete isolated marks. Obtain a proof of both copper and mask.
* `proof.py` independently renders the Gerbers with gerbv. It checks the five
  live nets, their sampled isolation, twelve distinct exposed solder lands and
  continuity through five areas of hatching after simulated edge loss.
  The measurements are raster estimates, not full vector fab DRC.

## Rebuild

From this directory run `python3 engrave.py` and `python3 proof.py` with NumPy,
OpenCV, SciPy, Pillow, DejaVu Sans and gerbv installed. The first script
writes the three RS-274X files and archive directly from `../DP815897.jpg`;
the second reads the layer files to make the previews and measurements.
