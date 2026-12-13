import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { BeatSceneItem } from '../types';
import { BeatState } from '../utils/beat';
import { WargameBoard } from './wargame/WargameBoard';

interface Props {
  scene: BeatSceneItem;
  beat: BeatState;
}

export const BeatVisuals: React.FC<Props> = ({ scene, beat }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const params = scene.visual_params || {};

  if (scene.visual_type === 'wargame_map') {
    return <WargameBoard scene={scene} beat={beat} />;
  }

  if (scene.visual_type === 'radar_pulse') {
    const coreScale = 1 + beat.impact * 0.22;
    const ringScale = 1 + (1 - beat.impact) * 1.4;
    const ringOpacity = beat.impact * 0.85;
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: 28 }}>
        <div
          style={{
            padding: '10px 26px',
            borderRadius: 999,
            border: `2px solid ${scene.accent}`,
            color: scene.accent,
            fontSize: 26,
            fontWeight: 800,
            letterSpacing: 4,
            transform: `scale(${1 + beat.impact * 0.08})`,
          }}
        >
          {params.badge || 'BEAT SYNC'}
        </div>
        <div style={{ position: 'relative', width: 260, height: 260, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div
            style={{
              position: 'absolute',
              width: 220,
              height: 220,
              borderRadius: '50%',
              border: `4px solid ${scene.accent}`,
              transform: `scale(${ringScale})`,
              opacity: ringOpacity,
            }}
          />
          <div
            style={{
              width: 150,
              height: 150,
              borderRadius: '50%',
              background: `radial-gradient(circle, ${scene.accent}, #1E293B 85%)`,
              transform: `scale(${coreScale}) rotate(${frame * 1.2}deg)`,
              boxShadow: `0 0 ${30 + beat.impact * 50}px ${scene.accent}`,
            }}
          />
        </div>
      </div>
    );
  }

  if (scene.visual_type === 'battle_clash') {
    const enemies = params.enemy_count ?? 12;
    const allies = params.ally_count ?? 9;
    const progress = interpolate(frame, [0, scene.durationInFrames], [0, 1], { extrapolateRight: 'clamp' });
    return (
      <div style={{ position: 'relative', width: '100%', height: '100%', borderRadius: 24, border: `2px solid rgba(255,255,255,${0.12 + beat.impact * 0.25})`, background: 'rgba(15,23,42,0.75)', overflow: 'hidden' }}>
        <svg width="100%" height="100%" viewBox="0 0 1200 460">
          {Array.from({ length: enemies }).map((_, i) => {
            const x = 120 + ((i * 71) % 360) + progress * 260;
            const y = 70 + ((i * 97) % 320) + Math.sin(frame * 0.14 + i) * 14;
            const r = 16 + beat.impact * 6;
            return <circle key={`e-${i}`} cx={x} cy={y} r={r} fill="#EF4444" opacity={0.9} />;
          })}
          {Array.from({ length: allies }).map((_, i) => {
            const x = 1080 - ((i * 67) % 320) - progress * 260;
            const y = 80 + ((i * 89) % 300) + Math.cos(frame * 0.14 + i) * 14;
            const s = 32 + beat.impact * 10;
            return <rect key={`a-${i}`} x={x - s / 2} y={y - s / 2} width={s} height={s} rx={8} fill={scene.accent} opacity={0.95} />;
          })}
          <line x1={600} y1={40} x2={600} y2={420} stroke={scene.accent} strokeWidth={2 + beat.impact * 8} opacity={0.25 + beat.impact * 0.6} strokeDasharray="10 10" />
        </svg>
        <div style={{ position: 'absolute', bottom: 18, left: 28, right: 28, display: 'flex', justifyContent: 'space-between', fontSize: 24, fontWeight: 800 }}>
          <span style={{ color: '#FCA5A5' }}>● {params.enemy_label || '入侵'}</span>
          <span style={{ color: scene.accent }}>■ {params.ally_label || '反击'}</span>
        </div>
      </div>
    );
  }

  if (scene.visual_type === 'beat_bars') {
    const bars = params.bars || [];
    return (
      <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%', padding: '0 40px' }}>
        {bars.map((bar, idx) => {
          const triggerFrame = scene.localBeatFrames[idx] ?? idx * 10;
          const enter = spring({ frame: frame - triggerFrame, fps, config: { damping: 14, stiffness: 140 } });
          const pct = Math.min(100, Math.max(0, bar.value * enter + (enter > 0.8 ? beat.impact * 4 : 0)));
          return (
            <div key={bar.label} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 28, fontWeight: 800 }}>
                <span>{bar.label}</span>
                <span style={{ color: bar.color }}>{Math.round(pct)}%</span>
              </div>
              <div style={{ width: '100%', height: 28, borderRadius: 14, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
                <div style={{ width: `${pct}%`, height: '100%', borderRadius: 14, background: bar.color }} />
              </div>
            </div>
          );
        })}
      </div>
    );
  }

  // beat_cards
  const cards = params.cards || [];
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-around', height: '100%', gap: 28, padding: '0 20px' }}>
      {cards.map((card) => {
        const triggerFrame = scene.localBeatFrames[card.beatOffset] ?? 0;
        const enter = spring({ frame: frame - triggerFrame, fps, config: { damping: 12, stiffness: 150 } });
        const pulse = enter > 0.9 ? 1 + beat.impact * 0.04 : 1;
        return (
          <div
            key={card.num}
            style={{
              flex: 1,
              padding: 36,
              borderRadius: 24,
              border: `2px solid ${scene.accent}`,
              background: 'rgba(255,255,255,0.05)',
              opacity: enter,
              transform: `translateY(${(1 - enter) * 50}px) scale(${pulse})`,
              display: 'flex',
              flexDirection: 'column',
              gap: 16,
            }}
          >
            <div style={{ fontSize: 48, fontWeight: 900, color: scene.accent }}>{card.num}</div>
            <div style={{ fontSize: 32, fontWeight: 800, lineHeight: 1.35 }}>{card.text}</div>
          </div>
        );
      })}
    </div>
  );
};
