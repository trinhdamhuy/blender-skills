# Marine animals

Measure the species you model. The values here are starting points for spotting mistakes, not data to copy.

## Bony fish

| Part | Build | Common mistake |
|---|---|---|
| Body | Oval sections, narrowest at the tail stalk. Belly and back outlines differ | A symmetric lens shape |
| Dorsal and anal fin | Sheet with visible rays, spines in front and soft rays behind | Smooth plastic sheet, or the base cut straight across a curved back |
| Tail fin | Base wraps the end of the tail stalk, rays fan out | A plate stuck on the end |
| Pectoral fin | Root just behind the gill cover, slanted. Folds against the flank | Root standing off the skin at its front corner |
| Pelvic fins | Two separate fins under or behind the pectorals | One fin, or forgotten |
| Gill cover | Raised rear edge with a soft shadow gap | Painted line |
| Scales | Normal map, size from photo counts along the lateral line | Same scale size on head and body |

Fins are usually single-sided sheets in games: render both faces in the engine, and do not add a second shell. Countershading (dark back, pale belly) is pigment and belongs in the base colour.

## Squid, cuttlefish, octopus

- Squid: eight arms and two longer feeding tentacles. Arms differ in length by pair. Octopus: eight arms, no tentacles.
- The mantle is a muscular tube with an open front edge. Head and siphon sit inside that opening, so build the rim with thickness and a dark inside.
- Fin shape separates species. Bigfin reef squid fins run along nearly the whole mantle, which reads as an oval from above. Arrow-shaped rear fins belong to other squid.
- Suckers are small cups on the inner side of the arms, on short stalks in squid. Use a separate mesh or a normal map at lower LODs.
- Eyes are large, with a shaped pupil (W-shaped in cuttlefish, horizontal slit in most octopus). Check the species in live photos.
- Colour comes from chromatophores: fine dots that open and close. Keep them as a mask so that the shader can change colour.

## Crabs, shrimps, lobsters

- Hard plates with soft joints: model separate segments that overlap, never a bending tube.
- Ten walking legs including claws in decapods. Count them. Joint axes alternate along the leg.
- Shrimp: curved abdomen of six segments, swimming legs below, tail fan. Many are translucent, so plan thickness and an inner gut line.

## Eels, rays, sharks, turtles, jellyfish

- Eel: long even loops for bending, one fin running around the tail. Morays have no pectoral fins.
- Ray: the disc is the pectoral fins. Loops run from nose to tail and out to the wing tips. Mouth and gills below, spiracles behind the eyes.
- Shark: stiff fins, five to seven open gill slits, no gill cover, upper tail lobe usually longer.
- Turtle: rigid shell, flippers with elbow low, skin folds at neck and shoulder.
- Jellyfish: thin bell with an inner surface. Translucency and light from behind carry the look.
