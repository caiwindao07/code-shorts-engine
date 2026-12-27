# Format rules for code-rendered shorts

Distilled from running real daily faceless channels (map stories,
cosmic scale comparisons, voxel builds). Numbers below are from
those channels' analytics, not theory.

## The opening decides

- Stayed-to-watch is the first metric to read. One episode with an
  empty opening frame, small subject, and no label held only ~7%
  of viewers; the same format with a frame-filling subject and a
  huge hook held ~50%. Topic was not the difference — the first
  frame was.
- Checklist for frame 0 and the ~1s frame, viewed at phone size:
  - [ ] Subject fills at least ~60% of the frame
  - [ ] Hook text readable without the title or narration,
        ≤6 words, upper third, high contrast
  - [ ] Something is already moving (zoom, counter, build, route)
  - [ ] No empty background dominating the shot
- Start close on the subject, then pull back to reveal context.
  Keep the hook on screen through the reveal (~2.6s).

## Episode shape

- 20–28 seconds, one idea, payoff as early as the format allows.
- Captions timed to narration beats; each caption card ≤2 lines.
- Follow CTA in the last 2 seconds, tied to the series promise
  ("follow to feel small"), not a generic "subscribe".
- Verify every fact, number, and label against a source before
  rendering; keep sources in the episode script's docstring.

## Queue and publishing

- Render a week ahead once the format is proven; a missed day
  should never break the cadence.
- Keep one manifest for the queue: channel, title, publish
  date/time with timezone, video file/link, status
  (rendered / uploaded / scheduled / public — these are different
  states, report them separately).
- Check the channel's daily upload limit and phone-verification
  status before batch-uploading a queue; unverified channels hit
  caps mid-batch.
- Set schedules in the platform's timezone display and read them
  back after saving.
- Make the AI/synthetic-content disclosure and audience settings
  on every upload; read the copyright-check result before calling
  an episode ready.
- Cross-post natively per platform with its own caption; a link
  out to another platform is not content and travels poorly.
- Stagger publish times across channels run by the same person.

## Reading analytics

- Order of signals: stayed-to-watch share, average view duration,
  traffic source, then views/likes/subscribers.
- Low stayed share + decent duration among those who stayed =
  opening failed. Fix the opening across the unsent queue instead
  of changing topics.
- Change one variable at a time; a first view spike is not a
  trend and not revenue. Monetization has subscriber and
  watch-time/view thresholds — check them before repeating any
  income claim seen on social media.

## Assets and honesty

- Everything drawn by code is yours; a genre (voxel blocks, tilted
  2.5D maps, scale bars) is fine, a named game's or studio's
  assets are not.
- No bundled fonts: the engine finds a heavy system sans or falls
  back to Pillow's default. `CODE_SHORTS_FONT=/path/to/font.ttf`
  overrides. Use fonts you have the rights to use.
- Music is synthesized sample-free; narration you supply is your
  responsibility, including voice-clone consent and disclosure.
