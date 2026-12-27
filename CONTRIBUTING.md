# Contributing

Thanks for helping make code-rendered shorts better.

## Ground rules

- **Original assets only.** Graphics must be drawn by code or be assets
  you have the rights to redistribute. No game/film/stock assets, no
  sampled music, no fonts without an open license.
- **Hook-first.** New examples must pass the first-frame test: subject
  fills the frame, big hook text in the upper third, motion from frame
  one. Include a contact sheet (`--preview`) in your PR description.
- **Verify facts.** If an example states numbers, cite the source in a
  comment or docstring.
- Keep dependencies to Pillow + numpy + ffmpeg.

## Adding an example

1. Copy the structure of `examples/voxel_house.py`: a `frame(t)`
   function, `argparse` with `--out/--narration/--music/--preview`.
2. Reuse helpers from `src/code_shorts/common.py` instead of
   re-implementing easing, captions or encoding.
3. Render it once end-to-end and confirm the MP4 is 1080×1920.
4. Add a row to the examples table in `README.md`.

## Reporting issues

Include your OS, Python/Pillow/numpy versions, ffmpeg version, the exact
command, and the full error output.
