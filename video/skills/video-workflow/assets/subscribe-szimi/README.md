# Beauty by Szimi subscribe overlay

This is the editable, footage-free source for the YouTube-style subscribe animation selected by the creator. It includes the chosen click and chime sounds. The complete review video is private and is not included.

## Use in a Remotion project

1. Copy `src/SubscribeOverlay.tsx` into the project source tree.
2. Copy `public/szimi-subscribe/click.mp3` and `public/szimi-subscribe/chime.mp3` into the same relative `public/szimi-subscribe/` folder.
3. Use a project with Remotion 4.0.548 and React 19. Register the component as a 1920×1080, 30 fps, 180-frame composition, for example:

   ```tsx
   import {Composition, registerRoot} from 'remotion';
   import {SubscribeOverlay} from './SubscribeOverlay';

   const Root = () => (
     <Composition
       id="SzimiSubscribe"
       component={SubscribeOverlay}
       durationInFrames={180}
       fps={30}
       width={1920}
       height={1080}
     />
   );

   registerRoot(Root);
   ```

4. Render through that project's local CLI with `--codec=vp9 --pixel-format=yuva420p`; keep alpha enabled when adding the result as an overlay. Check the renderer's output format and alpha support in your editor before a full episode export.

The subscribe click and bell chime are timed in the composition. Keep both bundled MP3s and their relative paths together with the component. Do not alter the chosen audio/timing when reusing the default.

Sound-effect source and license: Pixabay Content License; copied from the shared `media-use` skill's `click.mp3` and `chime.mp3`.

## Mandatory subscribe coverage • 2026-12-23

For long Hauls use the approved six-second subscribe animation near the beginning, middle and end. Show it once per continuous appeal including repeated wording and bell reminders. Cover separate appeals independently. Move redundant closing reminders to a clear midpoint away from price cards and product close-ups. Move the original effects with the overlay. Check edited speech, picture and audio. For other long formats keep at least two appearances, three from 30 minutes. In short videos follow each distinct appeal.
