# Athletic: recovered development map

Chapter 05, **Prototyping**, now opens Athletic (stage 2) instead of Bob-omb Battlefield. Choose **ATHLETIC TEST MAP**, then press A. Hold L and press B to restore Mario's health, lives, position, movement state and camera at the starting point. L + R + Start returns to the chapter menu. With the default keyboard mapping, reset is Left Shift + comma.

## What this is

This is a community port of the recovered Athletic map, running with this fork's release-game Mario and camera. It is not an executable of the original early prototype, and it is not evidence that the original test room described in interviews has been recovered intact. The in-game caption makes the distinction explicit.

The geometry, collision and textures come from [showfloor](https://github.com/96flashbacks/showfloor/tree/036788323534737d27d2aa4b17f3c8ff08940013/levels/athletic), pinned to commit `036788323534737d27d2aa4b17f3c8ff08940013`. showfloor is a community recreation based on The Preservation Project; its overall reconstruction claims should not be confused with a recovered complete prototype. Credits belong to Nintendo for the original material and the showfloor / The Preservation Project contributors for the preservation port. See [showfloor's complete credits](https://github.com/96flashbacks/showfloor/blob/036788323534737d27d2aa4b17f3c8ff08940013/README.md).

[The Cutting Room Floor's development documentation](https://tcrf.net/Development:Super_Mario_64_(Nintendo_64)/Levels#Stage2) identifies the original map path as `sm64/map/stage2/test/test_shape.sou`, describes varying slopes and surface types, and notes mismatches between the visible geometry and collision. Those mismatches are retained here. [Readable mirror](https://tcrf.tiago.zip/development/Development-3aSuper_Mario_64_%28Nintendo_64%29-2fLevels).

## Adaptations in this fork

- Restored the unused stage 2 slot; existing game courses remain available.
- Kept the imported model vertices, collision and surface classifications unchanged.
- Converted the eight RGBA16 texture arrays to explicit big-endian bytes for the Mac renderer. Pixel values remain the same.
- Translated the scene layout to the release engine's standard macros, retaining its background colour, camera type and view distances.
- Used the preservation port's spawn at `(1000, 5000, 1000)`.
- Added classroom reset and local death-return warp nodes, restoring health and lives on return. No star or enemy objectives have been invented for the map.
- No background music is assigned to this test scene. Development launches additionally disable all sound using `SDL_AUDIODRIVER=dummy`.

## Rebuilding

The three recovered asset files stay local and are ignored by Git, following this repository's asset policy. The normal build script runs `scripts/import_athletic_assets.py`, which downloads only these files if missing, verifies their upstream SHA-256 checksums, and converts the textures. Subsequent builds work offline with the verified local files. The Google Drive course source copy includes the local assets.

`provenance.json` records the original checksums of the eight files inspected during adaptation. The scene script, header and geo layout have been adapted; those original hashes do not describe their modified versions.

## Teaching prompts

- Compare the same movement on different slopes and coloured surface strips.
- Watch for places where the surface Mario stands on differs from the surface the player sees.
- Ask what could be learned from a space with no collectible objective.
- Compare the test geometry with the terrain in Bob-omb Battlefield, without claiming a documented direct development sequence between individual shapes.

## Validation

Built and signed on this Mac. Visually checked chapter entry, textured geometry, walking, jumping, camera movement, classroom reset, return to the chapter menu, and entry into Whomp's Fortress afterwards. Development checks ran with dummy audio and a separate temporary save folder. Model and collision files match the pinned upstream hashes; all 349 vertices, 454 triangles and surface batch counts were checked. The texture conversion preserves the eight arrays as portable byte data.
