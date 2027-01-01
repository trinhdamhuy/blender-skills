# Human track

Use these skills in order. The gates of the pipeline apply unchanged, including sign-off of LOD0 before the rig.

| Step | Skill and tool | Watch for |
|---|---|---|
| Body and head forms | `blender-sculpting`, `sculpt_ops` | Real height in meters, A-pose, landmarks (clavicle, elbow, knee, heel) before pores |
| Animation topology and UVs | `blender-retopology-uv`, `auto_retopo`, `uv_pack` | Loops around eyes, mouth, shoulders, elbows, knees |
| Skin and cloth maps | `blender-pbr-materials`, `blender-texture-baking` | No baked light in the base colour |
| Clothes | `blender-clothing`, `garment` | Hide or delete covered skin, check penetration in bent poses |
| Hair, beard, fur | `blender-hair-grooming`, `groom` | Curves for renders, cards for real time |
| Skeleton and weights | `blender-character-rigging`, `rigify_build`, `bind_mesh`, `stress_poses`, `rig_check` | Shoulder, hip and wrist at their extreme poses |
| Face | `blender-facial-shapekeys`, `shapekeys` | Same vertex order in every key, lids close, lips seal |
| Motion | `blender-animation`, `retarget`, `bake_action`, `loop_check` | Foot sliding, root motion agreed with the engine |
| LODs and export | `blender-game-optimization`, `blender-export-pipelines` | Humanoid mapping for Unity, mannequin names for Unreal |

`creature_gate` works on people too. Pass the body, clothes and hair of one LOD together. For clothes and hair, which are separate shells on purpose, read the `parts` messages as hints and trust the `garment` penetration check.

Do not model a real person without their agreement.
