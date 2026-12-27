# Three.js episodes (optional 3D path)

Pillow is the default renderer in this skill: light, deterministic,
runs anywhere. Three.js is the optional path for episodes that are
genuinely 3D — a voxel build the camera orbits, planets with real
rotation and lighting, a globe that spins to the place a map story
is about. Same contract as the Pillow path: one deterministic
`frame(t)`, 1080×1920, hook in the first 2 seconds, frames piped
into ffmpeg. Only the frame source changes.

## When to choose which

| Episode kind | Renderer |
|---|---|
| Counting, charts, data, captions-led | Pillow |
| Flat maps, borders, routes, labels | Pillow |
| Size comparisons with flat shapes | Pillow |
| Voxel/blocky builds with camera moves | Three.js |
| Planets, globes, orbits, lighting | Three.js |
| Anything on a weak machine or in CI | Pillow |

If WebGL is unavailable or the headless browser fails to start,
fall back to the Pillow version of the episode instead of blocking
the queue. A shipped 2.5D episode beats a perfect 3D one that
never rendered.

## Architecture

```
scene.html (Three.js, exposes window.renderFrame(t))
  -> headless Chrome (Puppeteer or Playwright), viewport 1080x1920
  -> for each frame i: renderFrame(i / fps), screenshot PNG
  -> PNG stream piped into ffmpeg (image2pipe), same audio mix
     and loudnorm as scripts/engine.py
```

Rules that keep it deterministic and batchable:

- **Step time manually.** `renderFrame(t)` sets every animated
  value from `t` alone — camera, object transforms, material
  uniforms. Never drive the render from `requestAnimationFrame`
  or a wall clock; a queue render must produce the same frames on
  a slow machine as on a fast one.
- **Seed all randomness** (star fields, block placement, particles)
  with a fixed seed, same as the Pillow path.
- **Fixed canvas:** 1080×1920, `devicePixelRatio = 1`, no
  responsive resizing. What you preview is what encodes.
- **Capture after render:** call `renderer.render(scene, camera)`
  inside `renderFrame(t)`, then screenshot. If reading pixels via
  `canvas.toDataURL()`, create the renderer with
  `preserveDrawingBuffer: true` or the buffer may be blank.
- **Text stays in the Pillow layer when possible.** Render the 3D
  scene without hook/captions, then composite `hook_text()` and
  `caption_box()` from `scripts/engine.py` over each frame. One
  text style across 2D and 3D episodes keeps a channel coherent
  and avoids font loading races in the browser. HTML overlay text
  is acceptable if the font is embedded and loaded before frame 0.

## Performance

Measured on a software-rendered headless Chrome (SwiftShader, no
GPU), one voxel scene, 1080×1920: baseline 2.4 s/frame — an
11-minute render for a 10-second episode. Capture format barely
matters (PNG vs JPEG vs `canvas.toDataURL` within ~10%); the
render itself is the bottleneck, and shadows are half of it
(shadows off: 1.2 s/frame). What works, in order:

- **Render the 3D layer at 540×960 and CSS-upscale it** under the
  full-resolution text overlay: 0.92 s/frame with shadows at
  1024. Voxel/flat-shaded scenes upscale cleanly; text stays
  crisp because it never goes through the 3D buffer.
- **24 fps instead of 30** for build timelapses and slow orbits:
  20% fewer frames, no visible loss.
- Together: ~3.7 minutes for 10 s instead of 11 — about 3×.
  720×1280 with shadow 1024 is the quality step up (~1.3 s/frame).
- On a machine with a real GPU these numbers collapse; benchmark
  15 frames on the target machine before committing a queue.

- Voxel scenes: use `InstancedMesh` (or merged geometry) per block
  type, not one mesh per block. Thousands of draw calls will crawl
  in headless software rendering.
- Keep shadow maps modest (1024–2048) and limit shadow-casting
  lights to one. Baked-looking gradients often read better than
  expensive real shadows at phone size anyway.
- Headless Chrome may render WebGL in software (SwiftShader).
  Budget render time accordingly and test one episode end to end
  before committing a week-long queue to the 3D path.
- Reuse one browser instance for the whole batch; restart it only
  on failure, and log which episode/frame failed.

## Scene recipes

- **Voxel build timelapse:** blocks appear in build order (scale or
  drop-in per block, staggered by index), camera starts close on
  the first blocks with the hook up, then orbits and pulls back to
  reveal the finished build at sunset lighting. Original block
  colors and shapes only — a blocky style is a genre, a named
  game's textures are not.
- **Cosmic scale:** real spheres with procedural surface shading
  (no downloaded planet textures unless their license is checked),
  slow rotation, camera dolly for the reveal, counters and labels
  in the Pillow overlay. Verify every size ratio against a source
  before rendering, same as the 2D path.
- **Globe map story:** sphere with procedural landmass shading or
  a licensed equirectangular texture, marker pins and route arcs
  drawn as geometry, camera flies to the subject in the first
  2 seconds so the hook frame already shows the place.

## Checklist before encoding

- [ ] Preview frames at t=0.4s and t≈1s pass the hook rules in
      `references/format-rules.md` (subject fills frame, hook
      readable, motion already happening)
- [ ] Two renders of the same episode produce identical frames
      (determinism check)
- [ ] Output verified with `ffprobe`: 1080×1920, expected
      duration, audio track present
- [ ] Fallback Pillow version exists or the failure mode is
      accepted for this episode

## Licensing notes

Three.js is MIT licensed. The approach of code-rendered video
skills with layered references was also seen in community
collections such as zhenbai123/GPT-code-video-skills (MIT);
this reference is an original write-up for this skill's pipeline,
not a copy of theirs. Check the license of any texture, font, or
model before it enters a scene, and prefer procedural assets.
