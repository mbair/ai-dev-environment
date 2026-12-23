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

Beauty by Szimi long-form YouTube edits require at least two separated appearances of the approved six-second subscribe animation, or at least three for 30 minutes and up. Cover every spoken subscription or notification-bell prompt, including in shorter edits. Use edited word times and listen for prompts missed by ASR. A single visible instance can cover consecutive mentions. Add non-overlapping instances at clear moments when needed, including an early reminder if prompts are clustered at the end. Preserve the Hungarian design and original click and chime. Verify the actual rendered picture, uninterrupted speech, effects and prompt coverage before handing off any preview or export.
