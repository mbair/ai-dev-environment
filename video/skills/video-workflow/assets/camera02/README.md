# Beauty by Szimi Camera 02 overlay

Reusable, editable Remotion frame for the channel's overhead camera view. The component source is `src/Camera02Frame.tsx`; it is included here so the approved treatment can be reused without depending on an episode folder or a temporary preview render.

## Approved appearance

- Rounded monitor panel with a warm blush-pink fill, a matching pink edge and dark plum text. The blush stays visibly pink at the small inset size and must not wash out to white.
- Header: `02` badge and `KAMERA / FELÜLNÉZET`; a discreet red REC dot and label sit opposite.
- The footage sits inside its own rounded window with four subtle focus corners. The footer carries `BEAUTY BY SZIMI · TOP SHOT` and a running timecode.
- Keep the panel palette, typography, spacing, shadow, decoration and animation fixed between episodes. `width` and `aspectRatio` adapt to the shot; `timecodeStartSeconds` may reflect its timeline position. Preserve the footage crop and keep the frame attached to the image throughout its visible duration.
- Use the component's soft entrance and exit. Time any matching sound effect to those transitions in the episode composition.

The exact blush treatment is defined in the component source:

```css
radial-gradient(circle at 100% 0%, rgba(211,162,175,0.76), transparent 78%),
linear-gradient(145deg,#f2e1e4 0%,#eacfd7 100%)
```

The edge uses `rgba(222,181,193,0.96)`; the principal accent is `#ad506c`; dark text is `#3e3033`.

## Reuse

Copy `src/Camera02Frame.tsx` into the Remotion project and render the overhead footage as its `children`. Set `width` and the displayed footage `aspectRatio`; `timecodeStartSeconds` is optional. The parent composition controls position, source clip, crop, visibility and transition sound. Keep the frame and footage in the same visibility interval so no frame of the camera picture appears without its panel.

Make a short sample with real episode footage when first adopting this component or when a requested change would alter its fixed design. Review the crop, legibility, picture/frame attachment and transition timing before rendering the full episode.
