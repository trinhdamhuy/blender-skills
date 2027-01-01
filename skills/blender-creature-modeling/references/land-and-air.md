# Land and air animals

Measure the species you model. The notes point at the parts that are most often wrong.

## Mammals

- Find the real joints. In dogs and cats the "backward knee" is the heel: they stand on their toes. Horses stand on one toenail per foot. Bears and people stand on the whole foot.
- The shoulder blade lies flat on the ribs and slides. Nothing bony joins it to the spine in most runners, so leave loops for the skin to move over it.
- Cross-section of the chest is deeper than wide in runners. The belly line rises toward the hips.
- Loops: around eyes, lips, nostrils and ear bases, across the front of the shoulder, groin, and both sides of elbow, knee and heel.
- Model the body under the fur at its real size. Groom with `blender-hair-grooming`, using cards or shells for a game. Fur direction and length maps matter more than strand count.

## Birds

- Most of the outline is feathers. The neck is longer and the body smaller than they look.
- Wing: upper arm, forearm, hand. Primary feathers attach to the hand, secondaries to the forearm, and both overlap like shingles. Model flight feathers as separate cards so that the wing can fold.
- The visible "knee" is the ankle. Most birds have three toes forward and one back. Check owls, parrots and woodpeckers.
- Beak and leg scales are hard and smooth, with a clear edge at the feathers.

## Reptiles and amphibians

- Lizards and crocodiles hold their limbs out to the side, with the elbow bent outward. Snakes need even loops all along the body.
- Scales change size and shape over the body: large plates on head and belly, small ones on the flanks. Large plates want geometry or strong normals. Small ones want a tiling normal map.
- Frogs: no neck, large hind legs that fold in three parts, wet skin with low roughness.

## Insects, spiders, others

- Insect: head, thorax, abdomen. Six legs and the wings all attach to the thorax. Spider: two body parts, eight legs on the front one.
- Separate hard segments with joints between them, as in crabs. Keep every leg segment its own rigid part.
- Wings are single sheets with veins in the normal and opacity maps, translucent and often iridescent.
- Tiny animals need scaled tolerances. `creature_gate` sets them from the body length.
