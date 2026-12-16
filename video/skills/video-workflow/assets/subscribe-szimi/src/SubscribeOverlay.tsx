import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const SubscribeButton: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const y = interpolate(frame, [0.45 * fps, 0.85 * fps], [65, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const alpha = interpolate(frame, [0.45 * fps, 0.7 * fps, 5.1 * fps, 5.5 * fps], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const clicked = frame >= 2 * fps;
  const ringing = frame >= 3.4 * fps;
  const cursorX = interpolate(frame, [1 * fps, 1.8 * fps, 2.2 * fps, 3.2 * fps], [440, 310, 310, 285], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const cursorY = interpolate(frame, [1 * fps, 1.8 * fps, 3.2 * fps], [95, 53, 53], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const cursorOpacity = interpolate(frame, [0.9 * fps, 1.2 * fps, 3.7 * fps, 4 * fps], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const ring = interpolate(frame, [3.4 * fps, 3.48 * fps, 3.57 * fps, 3.68 * fps, 3.8 * fps], [0, -15, 13, -7, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div
      style={{
        position: 'absolute',
        left: 58,
        bottom: 78,
        opacity: alpha,
        transform: `translateY(${y}px)`,
        fontFamily: 'Arial, sans-serif',
        filter: 'drop-shadow(0 6px 12px rgba(0,0,0,.24))',
      }}
    >
      <div style={{height: 86, padding: '0 19px', display: 'flex', alignItems: 'center', gap: 15, borderRadius: 44, background: '#fff', color: '#0f0f0f'}}>
        <div style={{width: 49, height: 35, borderRadius: 10, background: '#f00', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <svg width="17" height="18" viewBox="0 0 17 18"><path d="M2 1 L16 9 L2 17 Z" fill="white" /></svg>
        </div>
        <div style={{fontWeight: 700, fontSize: 23, whiteSpace: 'nowrap'}}>Beauty by Szimi</div>
        <div style={{background: clicked ? '#f2f2f2' : '#0f0f0f', color: clicked ? '#0f0f0f' : 'white', height: 48, borderRadius: 28, padding: '0 20px', display: 'flex', alignItems: 'center', gap: 9, fontWeight: 700, fontSize: 21, whiteSpace: 'nowrap'}}>
          {clicked && (
            <svg style={{transform: `rotate(${ring}deg)`}} width="23" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 20a2 2 0 0 0 4 0" />
              {ringing && <><path d="M2 7c.3-2 1.2-3.5 2.5-4.5M22 7c-.3-2-1.2-3.5-2.5-4.5" /></>}
            </svg>
          )}
          {clicked ? 'Feliratkozva' : 'Feliratkozás'}
        </div>
      </div>
      <svg style={{position: 'absolute', left: cursorX, top: cursorY, opacity: cursorOpacity, filter: 'drop-shadow(0 2px 2px #444)'}} width="33" height="41" viewBox="0 0 24 30">
        <path d="M2 1 L2 23 L8 17 L12 28 L16 26 L12 15 L21 15 Z" fill="white" stroke="#111" strokeWidth="1.5" />
      </svg>
    </div>
  );
};

export const SubscribeOverlay: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: 'transparent'}}>
    <SubscribeButton />
    <Sequence from={60} layout="none">
      <Audio src={staticFile('szimi-subscribe/click.mp3')} volume={0.16} />
    </Sequence>
    <Sequence from={102} layout="none">
      <Audio src={staticFile('szimi-subscribe/chime.mp3')} volume={0.28} />
    </Sequence>
  </AbsoluteFill>
);
