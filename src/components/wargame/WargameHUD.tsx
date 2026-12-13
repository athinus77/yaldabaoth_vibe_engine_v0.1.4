import React from 'react';
import { ForceRatio } from '../../types/wargame';

interface WargameHUDProps {
  phase?: string;
  turnLabel?: string;
  forceRatio?: ForceRatio;
  impact: number;
}

export const WargameHUD: React.FC<WargameHUDProps> = ({
  phase,
  turnLabel,
  forceRatio,
  impact,
}) => {
  const totalForce = forceRatio ? Math.max(1, forceRatio.leftValue + forceRatio.rightValue) : 1;
  const leftPct = forceRatio ? (forceRatio.leftValue / totalForce) * 100 : 50;

  return (
    <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', padding: 14, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
      {/* Top tactical strip: Phase & Turn/Date */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        {phase ? (
          <div
            style={{
              background: 'rgba(20, 17, 14, 0.88)',
              borderLeft: '4px solid #C81E1E',
              color: '#F8F4EA',
              padding: '6px 14px',
              borderRadius: 4,
              fontSize: 16,
              fontWeight: 900,
              letterSpacing: 1.5,
              transform: `scale(${1 + impact * 0.025})`,
              transformOrigin: 'left center',
            }}
          >
            {phase}
          </div>
        ) : <div />}

        {turnLabel ? (
          <div
            style={{
              background: 'rgba(20, 17, 14, 0.85)',
              border: '1px solid rgba(250, 204, 21, 0.45)',
              color: '#FDE047',
              padding: '5px 12px',
              borderRadius: 4,
              fontSize: 15,
              fontWeight: 800,
              fontFamily: 'monospace',
            }}
          >
            {turnLabel}
          </div>
        ) : null}
      </div>

      {/* Bottom-right force ratio bar */}
      {forceRatio ? (
        <div style={{ alignSelf: 'flex-end', width: 320, background: 'rgba(20, 17, 14, 0.86)', padding: '8px 12px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.16)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 800, marginBottom: 5 }}>
            <span style={{ color: '#FCA5A5' }}>{forceRatio.leftLabel}: {forceRatio.leftValue}</span>
            <span style={{ color: '#93C5FD' }}>{forceRatio.rightLabel}: {forceRatio.rightValue}</span>
          </div>
          <div style={{ height: 8, borderRadius: 4, overflow: 'hidden', display: 'flex', background: 'rgba(255,255,255,0.12)' }}>
            <div style={{ width: `${leftPct}%`, background: forceRatio.leftColor }} />
            <div style={{ width: `${100 - leftPct}%`, background: forceRatio.rightColor }} />
          </div>
        </div>
      ) : null}
    </div>
  );
};
