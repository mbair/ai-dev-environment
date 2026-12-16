import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

export type PriceTagProps = {
  productName: string;
  price: string;
  detail: string;
  fontFamily?: string;
  productFontSize?: number;
  priceFontSize?: number;
  detailFontSize?: number;
};

/**
 * Reusable Beauty by Szimi hanging price tag, adapted from the approved
 * Remotion sample. Put this component in a Sequence beginning when Szimi
 * starts presenting the product. The Sequence duration controls the hold.
 */
export const PriceTag: React.FC<PriceTagProps> = ({
  productName,
  price,
  detail,
  fontFamily = 'Arial, sans-serif',
  productFontSize = 30,
  priceFontSize = 91,
  detailFontSize = 23,
}) => {
  const frame = useCurrentFrame();
  const {fps, width, durationInFrames} = useVideoConfig();
  const scale = width / 1920;
  const easeOut = Easing.out(Easing.cubic);
  const enter = interpolate(frame, [0, 0.6 * fps], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: easeOut,
  });
  const angle = interpolate(
    frame,
    [0, 0.55 * fps, 0.85 * fps, 1.15 * fps, 1.5 * fps],
    [-9, 6, -3, 1.5, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );
  const leave = interpolate(
    frame,
    [durationInFrames - 0.45 * fps, durationInFrames - 0.05 * fps],
    [0, 1],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut},
  );
  const opacity = interpolate(
    frame,
    [0, 0.12 * fps, durationInFrames - 0.25 * fps, durationInFrames],
    [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );
  const y = (1 - enter) * -400 * scale - leave * 35 * scale;

  return (
    <AbsoluteFill style={{fontFamily, background: 'transparent', pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          right: 100 * scale,
          top: 0,
          width: 450 * scale,
          opacity,
          transform: `translateY(${y}px) rotate(${angle}deg)`,
          transformOrigin: '50% 0%',
          color: '#463238',
          filter: 'drop-shadow(0 10px 12px rgba(60,30,40,.22))',
        }}
      >
        <div style={{width: 3 * scale, height: 50 * scale, background: '#bf8797', margin: '0 auto'}} />
        <div
          style={{
            position: 'relative',
            background: '#fffaf7',
            border: `${3 * scale}px solid #e6c6d0`,
            borderRadius: 28 * scale,
            padding: `${20 * scale}px ${24 * scale}px ${23 * scale}px`,
            textAlign: 'center',
            boxSizing: 'border-box',
          }}
        >
          <div
            style={{
              width: 13 * scale,
              height: 13 * scale,
              borderRadius: '50%',
              background: '#d9aab8',
              margin: `${-10 * scale}px auto ${9 * scale}px`,
            }}
          />
          <div style={{fontWeight: 700, fontSize: productFontSize * scale, lineHeight: 1.15, overflowWrap: 'anywhere'}}>
            {productName}
          </div>
          <div
            style={{
              fontWeight: 800,
              fontSize: priceFontSize * scale,
              lineHeight: 1.12,
              color: '#ad506c',
              whiteSpace: 'nowrap',
            }}
          >
            {price}
          </div>
          <div style={{fontWeight: 600, fontSize: detailFontSize * scale, color: '#755963'}}>{detail}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
