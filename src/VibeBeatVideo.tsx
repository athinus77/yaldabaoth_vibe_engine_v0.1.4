import React from 'react';
import { AbsoluteFill, Audio, Series, staticFile, useCurrentFrame } from 'remotion';
import { BeatSceneItem, BeatTimelineData } from './types';
import { getBeatState } from './utils/beat';
import { BeatVisuals } from './components/BeatVisuals';

const BeatSceneView: React.FC<{ scene: BeatSceneItem; index: number; total: number }> = ({
  scene,
  index,
  total,
}) => {
  const frame = useCurrentFrame();
  const beat = getBeatState(frame, scene.localBeatFrames);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#090D16',
        backgroundImage: `radial-gradient(circle at 50% 45%, ${scene.accent}${Math.round(18 + beat.impact * 28).toString(16).padStart(2, '0')}, transparent 60%)`,
        color: '#F8FAFC',
        fontFamily: '"Noto Sans SC", "Microsoft YaHei", "PingFang SC", sans-serif',
        padding: '54px 84px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      {/* Top kinetic headline */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div style={{ transform: `scale(${1 + beat.impact * 0.025})`, transformOrigin: 'left center' }}>
          <div style={{ fontSize: 64, fontWeight: 900, letterSpacing: 1 }}>{scene.headline}</div>
          <div style={{ fontSize: 30, color: '#CBD5E1', marginTop: 10, fontWeight: 600 }}>{scene.subline}</div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div
            style={{
              width: 16,
              height: 16,
              borderRadius: '50%',
              background: scene.accent,
              transform: `scale(${1 + beat.impact * 0.8})`,
            }}
          />
          <span style={{ fontSize: 24, fontWeight: 800, color: '#94A3B8' }}>
            {String(index + 1).padStart(2, '0')} / {String(total).padStart(2, '0')}
          </span>
        </div>
      </div>

      {/* Center beat-synced visual */}
      <div style={{ flex: 1, margin: '32px 0', minHeight: 0 }}>
        <BeatVisuals scene={scene} beat={beat} />
      </div>

      {/* Bottom beat indicator dots */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', gap: 12 }}>
          {scene.localBeatFrames.map((_, bIdx) => (
            <div
              key={bIdx}
              style={{
                width: bIdx === beat.beatIndex ? 38 : 14,
                height: 10,
                borderRadius: 99,
                background: bIdx <= beat.beatIndex ? scene.accent : 'rgba(255,255,255,0.16)',
              }}
            />
          ))}
        </div>
        {scene.highlight ? (
          <div style={{ fontSize: 30, fontWeight: 900, color: scene.accent, letterSpacing: 2 }}>
            #{scene.highlight}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

export const VibeBeatVideo: React.FC<{ timeline: BeatTimelineData }> = ({ timeline }) => {
  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16' }}>
      {timeline.meta.hasBgm && timeline.meta.bgmFile ? (
        <Audio src={staticFile(timeline.meta.bgmFile)} />
      ) : null}
      <Series>
        {timeline.scenes.map((scene, idx) => (
          <Series.Sequence key={scene.id} durationInFrames={scene.durationInFrames}>
            <BeatSceneView scene={scene} index={idx} total={timeline.scenes.length} />
          </Series.Sequence>
        ))}
      </Series>
    </AbsoluteFill>
  );
};
