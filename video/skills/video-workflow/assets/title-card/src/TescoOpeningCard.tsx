import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const OPENING_PALETTE = {
  blush: 'rgba(223, 177, 190, 0.72)',
  paper: '#fff6f1',
  warmPaper: '#f5e5e6',
  edge: 'rgba(222, 181, 193, 0.96)',
  accent: '#ad506c',
  ink: '#3e3033',
  slipPaper: '#fff8f5',
  slipWarmPaper: '#f9ebeb',
  slipShadow: 'rgba(89, 49, 61, 0.12)',
};

const ReceiptSlip: React.FC<{
  readonly date: string;
  readonly label: string;
  readonly from: 'left' | 'right';
  readonly delay: number;
  readonly exit: number;
}> = ({date, label, from, delay, exit}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entrance = spring({
    frame: frame - delay,
    fps,
    config: {damping: 18, stiffness: 150, mass: 0.72},
  });
  const x = interpolate(entrance, [0, 1], [from === 'left' ? -90 : 90, 0]);
  const rotation = interpolate(entrance, [0, 1], [from === 'left' ? -4 : 4, 0]);
  const opacity = interpolate(entrance, [0, 0.22, 1], [0, 1, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  }) * exit;

  return (
    <div
      style={{
        width: 252,
        height: 83,
        boxSizing: 'border-box',
        borderRadius: 19,
        border: '1px solid #efd6dc',
        background: `linear-gradient(135deg, ${OPENING_PALETTE.slipPaper} 0%, ${OPENING_PALETTE.slipWarmPaper} 100%)`,
        display: 'flex',
        alignItems: 'center',
        padding: '0 20px',
        gap: 16,
        opacity,
        translate: `${x}px 0px`,
        rotate: `${rotation}deg`,
        boxShadow: `0 9px 22px ${OPENING_PALETTE.slipShadow}, 0 2px 6px rgba(89, 49, 61, 0.07)`,
      }}
    >
      <div
        style={{
          width: 5,
          height: 43,
          borderRadius: 4,
          background: 'linear-gradient(180deg, #cc7990, #ad506c)',
        }}
      />
      <div style={{display: 'flex', flexDirection: 'column', gap: 5}}>
        <div
          style={{
            fontFamily: 'Arial, sans-serif',
            fontWeight: 800,
            fontSize: 16,
            letterSpacing: 1.6,
            color: '#ad506c',
          }}
        >
          {date}
        </div>
        <div
          style={{
            fontFamily: 'Arial, sans-serif',
            fontWeight: 600,
            fontSize: 20,
            letterSpacing: 0.15,
            color: '#493b3f',
          }}
        >
          {label}
        </div>
      </div>
    </div>
  );
};

const TescoLogo: React.FC<{readonly width?: number; readonly height?: number}> = ({
  width = 118,
  height = 41,
}) => (
  <svg
    width={width}
    height={height}
    viewBox="0 0 180 62"
    role="img"
    aria-label="Tesco"
    style={{flexShrink: 0, overflow: 'visible'}}
  >
    <text
      x="1"
      y="44"
      fill="#e31e24"
      fontFamily="Georgia, 'Times New Roman', serif"
      fontSize="50"
      fontWeight="700"
      letterSpacing="-1.6"
    >
      TESCO
    </text>
    {[0, 36, 72, 108, 144].map((x) => (
      <path
        key={x}
        d={`M ${x + 10} 47 L ${x + 36} 47 L ${x + 26} 60 L ${x} 60 Z`}
        fill="#00529b"
      />
    ))}
  </svg>
);

export const TescoOpeningCard: React.FC<{
  readonly withBackground?: boolean;
  readonly withAudio?: boolean;
}> = ({withBackground = true, withAudio = true}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entrance = spring({
    frame: frame - 9,
    fps,
    config: {damping: 18, stiffness: 135, mass: 0.82},
  });
  const exit = interpolate(frame, [258, 297], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const opacity = (interpolate(entrance, [0, 0.12, 1], [0, 1, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  }) * (1 - exit));
  const x = interpolate(entrance, [0, 1], [138, 0]);
  const y = interpolate(entrance, [0, 1], [-68, 0]);
  const rotation = interpolate(entrance, [0, 1], [9, 0]);
  const scale = interpolate(entrance, [0, 1], [0.88, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    output: 'perceptual-scale',
  });
  const titleOpacity = interpolate(frame, [26, 38], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  }) * (1 - exit);
  const titleY = interpolate(frame, [26, 42], [18, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const accent = interpolate(frame, [14, 54], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <AbsoluteFill style={{backgroundColor: withBackground ? '#191417' : 'transparent'}}>
      {withBackground ? (
        <>
          <OffthreadVideo
            src={staticFile('opening-base.mp4')}
            style={{width: '100%', height: '100%', objectFit: 'cover'}}
          />
          <AbsoluteFill
            style={{
              background:
                'linear-gradient(90deg, rgba(28, 19, 23, 0.03) 40%, rgba(28, 19, 23, 0.14) 100%)',
            }}
          />
        </>
      ) : null}
      <div
        style={{
          position: 'absolute',
          top: 72,
          right: 72,
          width: 598,
          height: 371,
          boxSizing: 'border-box',
          padding: 39,
          borderRadius: 34,
          border: `2px solid ${OPENING_PALETTE.edge}`,
          background:
            `radial-gradient(circle at 100% 0%, ${OPENING_PALETTE.blush}, transparent 72%), linear-gradient(145deg, ${OPENING_PALETTE.paper} 0%, ${OPENING_PALETTE.warmPaper} 100%)`,
          boxShadow:
            '0 28px 72px rgba(32, 18, 24, 0.25), 0 5px 16px rgba(56, 32, 39, 0.12), inset 0 1px 0 rgba(255,255,255,0.98)',
          opacity,
          translate: `${x}px ${y}px`,
          rotate: `${rotation}deg`,
          scale,
          transformOrigin: '82% 18%',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            position: 'absolute',
            top: 0,
            left: 39,
            width: 122 * accent,
            height: 5,
            borderRadius: '0 0 5px 5px',
            background: 'linear-gradient(90deg, #d18ca0, #ad506c)',
          }}
        />
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 12,
            opacity: titleOpacity,
            translate: `0px ${titleY}px`,
          }}
        >
          <div
            style={{
              fontFamily: 'Arial, sans-serif',
              fontSize: 13,
              fontWeight: 800,
              letterSpacing: 1.8,
              color: OPENING_PALETTE.accent,
            }}
          >
            2 NAP • 2 VÁSÁRLÁS
          </div>
          <div
            style={{
              width: 35,
              height: 35,
              borderRadius: 18,
              border: '1px solid #e8c9d1',
              color: '#ad506c',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: 'Georgia, serif',
              fontSize: 16,
              fontWeight: 700,
            }}
          >
            2×
          </div>
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 12,
            opacity: titleOpacity,
            translate: `0px ${titleY}px`,
          }}
        >
          <div
            style={{
              flex: 1,
              minWidth: 0,
              color: OPENING_PALETTE.ink,
              fontFamily: 'Georgia, Times New Roman, serif',
              fontSize: 58,
              fontWeight: 700,
              lineHeight: 1.01,
              letterSpacing: -1.7,
              textShadow: '0 1px 0 rgba(255,255,255,0.9)',
            }}
          >
            Két Tesco-
            <br />
            bevásárlás
          </div>
          <TescoLogo width={124} height={43} />
        </div>
        <div
          style={{
            height: 1,
            marginTop: 21,
            marginBottom: 16,
            background: `linear-gradient(90deg, rgba(211,162,175,${0.75 * accent}), rgba(211,162,175,${0.12 * accent}))`,
          }}
        />
        <div style={{display: 'flex', gap: 14}}>
          <ReceiptSlip date="10. DEC" label="Online rendelés" from="left" delay={41} exit={1 - exit} />
          <ReceiptSlip date="12. DEC" label="Bolti vásárlás" from="right" delay={50} exit={1 - exit} />
        </div>
        <div
          style={{
            position: 'absolute',
            right: 36,
            bottom: 18,
            display: 'flex',
            gap: 7,
            opacity: 0.58 * (1 - exit),
          }}
        >
          {[0, 1, 2, 3, 4, 5, 6].map((dot) => (
            <div
              key={dot}
              style={{width: 4, height: 4, borderRadius: 4, backgroundColor: '#c27b90'}}
            />
          ))}
        </div>
      </div>
      {withAudio ? (
        <>
          <Sequence from={8}>
            <Audio src={staticFile('sfx/whoosh-short.mp3')} volume={0.16} />
          </Sequence>
          <Sequence from={258}>
            <Audio src={staticFile('sfx/whoosh-short-reverse.mp3')} volume={0.12} />
          </Sequence>
          <Sequence from={43}>
            <Audio src={staticFile('sfx/pop.mp3')} volume={0.09} />
          </Sequence>
        </>
      ) : null}
    </AbsoluteFill>
  );
};
