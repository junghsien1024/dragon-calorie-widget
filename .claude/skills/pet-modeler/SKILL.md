---
name: pet-modeler
description: Models a person's own 3D pet in Blender for the calorie widget in this repo and renders its 70 images (5 body types x 14 poses). Use when they want their own pet, character or animal instead of the dragon, in any words ("我想要一隻企鵝", "換成我家的狗", "make mine a robot"), send a picture of a character to model, want to change how their pet looks, or have images from another tool to fit to the widget.
---

# Pet modeler

The widget shows a pet whose body follows the person's BMI and whose pose follows yesterday's food and exercise. Your job: their pet, in 70 images that pass the check, and then the widget files for it.

The engine `scripts/petkit.py` already does the 5 bodies, 14 poses, face, arms, legs, props, light and crop. You write only `pets/<pet>.py`: colours, head parts, tail, wings, markings. Read the 3 complete examples first: `pets/dragon.py` (horns, wings), `pets/shiba.py` (ears, markings, cape) and `pets/penguin.py` (beak, coloured feet, bib, crown).

## 1. Settle the pet

Fill this card from what they already said, and choose the rest yourself. Show it in one message and go on. Ask only if you do not know what kind of pet they want.

| Field | Example: shiba |
| --- | --- |
| File name (a-z, 0-9) and the name shown | `shiba`, 柴柴 |
| 3 colours: body, light belly, accent | orange, cream, red |
| What makes the outline known at 80 px | pointed ears, curled tail |
| What droops when hungry and lifts when happy | ears, tail |
| The reward for being fit | a red cape |

Heavy must look cute, never ugly or shamed. Fit must look cool. If they want a character owned by someone else (a film, a game, a brand's mascot), make an original of the same kind of animal and say so. If the pet is a real animal of theirs, take its colours and markings from their photo.

If you can make or get a picture of the design, use it as the reference for front, side and back. It is optional.

## 2. Write the pet file

All helpers of `petkit.py`, `math`, `Vector` and `Matrix` are there by name, with no import. A pet file has:

| Name | Needed | What |
| --- | --- | --- |
| `COLORS` | yes | `base`, `light`, `accent`, `iris`, and optional `frail` (a duller body when underweight) `feet`, `toes`, `lid` (the eyelid when stuffed: set it if the face is not in the body colour) and `extra={"name": (r, g, b)}`. Linear RGB from 0 to 1: a hex colour looks too pale if you only divide by 255. Convert each channel with `(c/255) ** 2.2` |
| `head_parts(k)` | yes | Makes ears, horns, a crest, a hat. Returns the list of its objects: they tilt with the head |
| `body_parts(k)` | yes | Makes tail, wings, scarf, shell. Returns nothing |
| `MUZZLE` | no | Balls `((x, y, z), (width, depth, height))`: y is a share of the head's depth (-1 is the front), z counts from the head's centre. The mouth is at z -0.40 and is laid on the surface. `[]` for a flat face or a beak: make the beak in `head_parts`, just above the mouth |
| `HEAD_COLOR(x, z, front, k)` | no | Markings on the head: a colour, or None for the body colour. Blend from `k.base`. Draw one smooth edge |
| `NOSE = "button"` | no | A round nose. Without it: 2 nostrils |
| `HANDS = "mitten"` | no | No fingers: flippers, hooves |
| `BELLY_LINES`, `FANGS` | no | `True` for a reptile |

`k` holds this image's state and sizes: `kind` (frail, fit, normal, chubby, round), `mood` (hungry, fired, stuffed, happy, waiting), `pose` (eat, sleep, stretch, meal, `<mood>tap`, or "" for the plain mood), `rnd` (kind is round: head and body are one ball with no neck), `sit`, and

- head: centre height `hz`, half width `hw`, half depth `hd`, half height `hh`
- belly: `bw`, `bd`, `bh`, centre height `bz`. Chest: `cw`, `cd`, `ch`, `cz`. Shoulder: `sx`, `sz`
- `T`: the row of `TYPES`, with `T["wing"]` as a size for wings

The pet looks towards -y. x is left and right, z is up, the floor is z 0, and the whole pet is about 3.5 high. Place each part from these sizes, never at fixed numbers, so that it fits all 5 bodies.

`skin_y(k, x, z)` gives the y of the body's front there: use it to lay a bib, a badge or a beak on the skin.

Taken by the engine: the headband of `fired` (z from 0.5 to 0.7 of `hh` above the head's centre), flames behind the head, and "z" letters, "?" and a thought bubble at the upper right. Keep a hat or a tuft clear of them.

Helpers: `ball(place, size, material, rotation)` (a 3x3 `Matrix.Rotation(angle, 3, "X")`), `tube(points, radii, material, flat=1.0)` for ears, tails and horns, `flame(place, size, outline)`, `lathe(place, profile, material)`, `obj(name, vertices, faces, material)` for a flat sheet, `spline`, `mix`, `smoothstep`. Materials: "base", "light", "accent", "brown", "white", "red", "blush", "steel", and yours from `extra`. A list from `tube` is added with `+=`, the 1 object of `ball` with `append`.

Change `petkit.py` only if the pet cannot be built without it (4 legs, no arms, no legs). First copy it to `petkit_<pet>.py`, and render the examples again after your change.

## 3. Test small, look, correct

Blender 5 is needed (tested with 5.3). On a Mac it is `/Applications/Blender.app/Contents/MacOS/Blender`, on Windows `blender.exe` in its folder under Program Files. If it is missing, ask them to install it from blender.org.

```sh
blender -b -P scripts/petkit.py -- --pet pets/<pet>.py --only normal:happy,round:happy,fit:fired,chubby:hungry,frail:sleep,round:eat --size 300 --samples 12 --out test
```

The paths here count from this skill's folder. Git ignores `test`. The first run can take minutes, as Blender prepares the graphics card.

Open every image and look. Check each point, correct, and render again until all hold:

- A stranger names the animal at once, also at 80 px.
- The 5 bodies are clearly different. Round is a cute ball, fit is cool.
- Nothing floats, cuts through the face, hides the eyes or has a wrong colour. Look at `round` most of all: it has no neck.
- Hungry, fired-up and asleep are told apart by the outline alone.
- No line "WARNING: touches the frame" was printed.

Show them these 6 images. Change what they ask for. Go on when they like it, or at once if they asked you not to stop.

## 4. Render all, and check

```sh
blender -b -P scripts/petkit.py -- --pet pets/<pet>.py --size 600 --samples 96 --out ../../../images
blender -b -P scripts/check_images.py -- --pet <pet> --dir ../../../images --sheet test
```

Run the render in the background and tell them how many of the 70 are done. After a stop, use `--only` for those that are missing. Then look at the 5 sheets, one per body. The check must say `RESULT ready`.

## 5. Images from another tool

If they have no Blender, or a model from another tool, only the files matter: `<pet>_<body>_<pose>.png`, square, 600 px, transparent, under 1 MB, the pet centred and standing on the lower edge. The smallest set is 5 images, `<pet>_<body>_happy.png`. Then run the check with `--fill`: it copies the nearest pose for the rest. Tell them that the pet then changes only with body type, until they add `hungry`, `fired`, `stuffed` and `waiting`.

## 6. Make the widget files

The images need a public https address that the widget can load: a public GitHub repo of theirs. Ask before you create a repo or push. Say that anyone can see these images, and put no photo and no body data in it.

```sh
python3 scripts/make_widget.py --pet <pet> --name <name shown> --images https://raw.githubusercontent.com/<user>/<repo>/main/images/ --out ../../../my-widget
```

Open one image address to see that it loads. In `my-widget/widget.js`, the line `const REPLY` holds what the pet says when tapped: fit it to the pet (a dog says 「汪！再來！」), up to 8 characters each. Change nothing else there.

Last, give them `prompts/3-widget.md`, filled in with their name and address. Only the Claude app can place the widget on the phone.
