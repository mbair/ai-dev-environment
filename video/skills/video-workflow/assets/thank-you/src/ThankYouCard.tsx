import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const C = {
  paper: '#fff6f1',
  warm: '#f5e5e6',
  rose: '#ad506c',
  ink: '#3e3033',
  blush: 'rgba(223,177,190,0.72)',
  edge: 'rgba(222,181,193,0.96)',
};

export const ThankYouCard: React.FC = () => {
  const rawFrame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const frame = rawFrame * 30 / fps;
  const entrance = spring({
    frame: frame - 8,
    fps: 30,
    config: {damping: 20, stiffness: 105, mass: 0.9},
  });
  const exit = interpolate(frame, [160, 179], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const opacity = interpolate(entrance, [0, 0.18, 1], [0, 1, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  }) * (1 - exit);
  const y = interpolate(entrance, [0, 1], [42, 0]) - exit * 12;
  const scale = interpolate(entrance, [0, 1], [0.965, 1]) - exit * 0.012;
  const rule = interpolate(frame, [40, 62], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <AbsoluteFill
      style={{
        background:
          'radial-gradient(ellipse at 50% 34%, rgba(196,125,147,0.28) 0%, transparent 58%), linear-gradient(145deg, #30252b 0%, #49323c 52%, #2c252a 100%)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          width: 1060,
          height: 1060,
          borderRadius: '50%',
          border: '1px solid rgba(255,246,241,0.08)',
          transform: `scale(${0.82 + 0.025 * Math.sin(frame / fps)})`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          width: 820,
          height: 820,
          borderRadius: '50%',
          border: '1px solid rgba(255,246,241,0.06)',
        }}
      />
      <div
        style={{
          width: 1370,
          height: 676,
          boxSizing: 'border-box',
          borderRadius: 48,
          padding: '72px 100px 64px',
          border: `2px solid ${C.edge}`,
          background: `radial-gradient(circle at 100% 0%, ${C.blush}, transparent 72%), linear-gradient(145deg, ${C.paper} 0%, ${C.warm} 100%)`,
          boxShadow: '0 38px 110px rgba(13, 8, 11, 0.34), 0 8px 26px rgba(13, 8, 11, 0.18)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          opacity,
          transform: `translateY(${y}px) scale(${scale})`,
          position: 'relative',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 13,
            color: C.rose,
            fontFamily: 'Arial, sans-serif',
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 4.4,
            textTransform: 'uppercase',
          }}
        >
          <span style={{width: 8, height: 8, borderRadius: 99, background: C.rose}} />
          Beauty by Szimi
        </div>
        <div
          style={{
            marginTop: 31,
            color: C.ink,
            fontFamily: "Georgia, 'Times New Roman', serif",
            fontSize: 94,
            lineHeight: 1.1,
            letterSpacing: -2.4,
            textAlign: 'center',
            fontWeight: 700,
          }}
        >
          Köszönöm, hogy
          <br />
          megnézted!
        </div>
        <div
          style={{
            width: 276,
            height: 3,
            marginTop: 37,
            borderRadius: 2,
            background: `linear-gradient(90deg, transparent, ${C.rose}, transparent)`,
            transform: `scaleX(${rule})`,
            transformOrigin: 'center',
          }}
        />
        <div
          style={{
            position: 'absolute',
            right: 48,
            bottom: 42,
            display: 'flex',
            gap: 10,
            opacity: opacity * 0.65,
          }}
        >
          {[0, 1, 2, 3, 4].map((i) => (
            <span
              key={i}
              style={{
                width: i === 4 ? 6 : 8,
                height: i === 4 ? 6 : 8,
                borderRadius: 20,
                background: C.rose,
                opacity: 0.35 + i * 0.12,
              }}
            />
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
