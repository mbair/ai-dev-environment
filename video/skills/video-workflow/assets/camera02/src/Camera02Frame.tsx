import React, {ReactNode} from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';

export type Camera02FrameProps = {
  children: ReactNode;
  width: number;
  /** Displayed picture width divided by picture height. */
  aspectRatio: number;
  timecodeStartSeconds?: number;
};

const timecode = (seconds: number) => {
  const total = Math.max(0, Math.floor(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  return [hours, minutes, secs].map((part) => String(part).padStart(2, '0')).join(':');
};

/** Fixed Beauty by Szimi Camera 02 monitor frame. Only width and footage ratio vary. */
export const Camera02Frame: React.FC<Camera02FrameProps> = ({
  children,
  width,
  aspectRatio,
  timecodeStartSeconds = 0,
}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const scale = width / 360;
  const borderWidth = Math.max(1.5, 1.7 * scale);
  const insideWidth = width - 2 * width * 0.0417 - 2 * borderWidth;
  const imageHeight = insideWidth / aspectRatio;
  const headerHeight = width * 0.137;
  const footerHeight = width * 0.072;
  const intro = interpolate(frame, [0, 0.42 * fps], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  // The sequence's final frames soften the exit without changing the fixed frame design.
  const exit = interpolate(
    frame,
    [durationInFrames - 0.38 * fps, durationInFrames - 0.04 * fps],
    [0, 1],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.quad)},
  );
  const opacity = intro * (1 - exit);
  const y = (1 - intro) * -12 * scale + exit * 8 * scale;
  const recPulse = 0.8 + 0.2 * Math.sin((frame / fps) * (2 * Math.PI / 1.1));
  const now = timecode(timecodeStartSeconds + frame / fps);

  return (
    <div
      style={{
        width,
        height: headerHeight + imageHeight + footerHeight,
        boxSizing: 'border-box',
        padding: `0 ${width * 0.0417}px`,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        border: `${borderWidth}px solid rgba(222,181,193,0.96)`,
        borderRadius: 28 * scale,
        background: 'radial-gradient(circle at 100% 0%, rgba(211,162,175,0.76), transparent 78%), linear-gradient(145deg,#f2e1e4 0%,#eacfd7 100%)',
        boxShadow: '0 12px 32px rgba(89,49,61,0.22), 0 2px 6px rgba(89,49,61,0.10)',
        opacity,
        transform: `translateY(${y}px) scale(${0.985 + 0.015 * intro})`,
        transformOrigin: 'top left',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          height: headerHeight,
          flex: `0 0 ${headerHeight}px`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 8 * scale,
          color: '#3e3033',
          fontFamily: 'Arial, sans-serif',
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 9 * scale, minWidth: 0}}>
          <div
            style={{
              width: 31 * scale,
              height: 31 * scale,
              borderRadius: '50%',
              display: 'grid',
              placeItems: 'center',
              flex: '0 0 auto',
              color: '#fffaf7',
              background: '#ad506c',
              fontSize: 13 * scale,
              fontWeight: 800,
              letterSpacing: 0.5 * scale,
            }}
          >
            02
          </div>
          <div style={{display: 'flex', flexDirection: 'column', lineHeight: 1.05, minWidth: 0}}>
            <span style={{fontSize: 10 * scale, fontWeight: 800, letterSpacing: 1.05 * scale}}>KAMERA</span>
            <span style={{marginTop: 4 * scale, fontSize: 12 * scale, fontWeight: 700, letterSpacing: 0.8 * scale}}>
              FELÜLNÉZET
            </span>
          </div>
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 5 * scale,
            padding: `${5 * scale}px ${8 * scale}px`,
            borderRadius: 20 * scale,
            color: '#7d2637',
            background: 'rgba(255,250,247,0.76)',
            border: `${Math.max(0.7, 0.8 * scale)}px solid rgba(173,80,108,0.23)`,
            fontFamily: 'Arial, sans-serif',
            fontSize: 9 * scale,
            fontWeight: 800,
            letterSpacing: 1.1 * scale,
          }}
        >
          <span
            style={{
              width: 7 * scale,
              height: 7 * scale,
              borderRadius: '50%',
              background: '#db4052',
              opacity: recPulse,
              boxShadow: '0 0 7px rgba(219,64,82,0.55)',
            }}
          />
          REC
        </div>
      </div>

      <div
        style={{
          width: insideWidth,
          height: imageHeight,
          position: 'relative',
          flex: `0 0 ${imageHeight}px`,
          overflow: 'hidden',
          borderRadius: 13 * scale,
          background: '#2b2023',
          outline: `${Math.max(1, scale)}px solid rgba(89,49,61,0.26)`,
          outlineOffset: `-${Math.max(1, scale)}px`,
        }}
      >
        <div style={{position: 'absolute', inset: 0}}>{children}</div>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            background: 'linear-gradient(180deg,rgba(23,16,19,0.08),transparent 20%,transparent 80%,rgba(23,16,19,0.10))',
          }}
        />
        <div style={{position: 'absolute', top: 9 * scale, left: 9 * scale, width: 13 * scale, height: 13 * scale, borderTop: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, borderLeft: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.4))'}} />
        <div style={{position: 'absolute', top: 9 * scale, right: 9 * scale, width: 13 * scale, height: 13 * scale, borderTop: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, borderRight: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.4))'}} />
        <div style={{position: 'absolute', bottom: 9 * scale, left: 9 * scale, width: 13 * scale, height: 13 * scale, borderBottom: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, borderLeft: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.4))'}} />
        <div style={{position: 'absolute', right: 9 * scale, bottom: 9 * scale, width: 13 * scale, height: 13 * scale, borderBottom: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, borderRight: `${Math.max(1, 1.5 * scale)}px solid rgba(255,250,247,0.78)`, filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.4))'}} />
      </div>

      <div
        style={{
          height: footerHeight,
          flex: `0 0 ${footerHeight}px`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: `0 ${6 * scale}px`,
          color: '#755963',
          fontFamily: 'Arial, sans-serif',
          fontSize: 8 * scale,
          fontWeight: 700,
          letterSpacing: 0.85 * scale,
        }}
      >
        <span style={{display: 'flex', alignItems: 'center', gap: 5 * scale}}>
          <span style={{width: 4 * scale, height: 4 * scale, borderRadius: '50%', background: '#ad506c'}} />
          BEAUTY BY SZIMI · TOP SHOT
        </span>
        <span style={{fontFamily: 'monospace', fontVariantNumeric: 'tabular-nums'}}>{now}</span>
      </div>
    </div>
  );
};
