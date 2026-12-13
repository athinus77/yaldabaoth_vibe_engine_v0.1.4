import React from 'react';
import { useCurrentFrame } from 'remotion';
import { BeatSceneItem } from '../../types';
import { BeatState } from '../../utils/beat';
import { clamp, easeOutCubic, getContinuousBeat, lerp } from '../../utils/wargameMath';
import { MapLayer } from './MapLayer';
import { ArrowLayer } from './ArrowLayer';
import { UnitLayer } from './UnitLayer';
import { CombatLayer } from './CombatLayer';
import { WargameHUD } from './WargameHUD';

interface WargameBoardProps {
  scene: BeatSceneItem;
  beat: BeatState;
}

export const WargameBoard: React.FC<WargameBoardProps> = ({ scene, beat }) => {
  const frame = useCurrentFrame();
  const cfg = scene.visual_params?.wargame;
  if (!cfg) return null;

  const bw = cfg.boardWidth ?? 1000;
  const bh = cfg.boardHeight ?? 560;
  const beatF = getContinuousBeat(frame, scene.localBeatFrames, scene.durationInFrames);
  const progress = clamp(frame / Math.max(1, scene.durationInFrames - 1));

  // Tactical Camera Pan & Zoom transform
  const cam = cfg.camera || {};
  const zoom = lerp(cam.zoomFrom ?? 1.0, cam.zoomTo ?? 1.0, easeOutCubic(progress));
  const fx = lerp(cam.focusX ?? bw / 2, cam.panToX ?? cam.focusX ?? bw / 2, easeOutCubic(progress));
  const fy = lerp(cam.focusY ?? bh / 2, cam.panToY ?? cam.focusY ?? bh / 2, easeOutCubic(progress));
  const camTransform = `translate(${(bw / 2).toFixed(1)}, ${(bh / 2).toFixed(1)}) scale(${zoom.toFixed(4)}) translate(${(-fx).toFixed(1)}, ${(-fy).toFixed(1)})`;

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        borderRadius: 14,
        border: '2px solid rgba(248, 244, 234, 0.25)',
        overflow: 'hidden',
        boxShadow: '0 18px 42px rgba(0, 0, 0, 0.45)',
      }}
    >
      <svg width="100%" height="100%" viewBox={`0 0 ${bw} ${bh}`} preserveAspectRatio="xMidYMid slice">
        <g transform={camTransform}>
          <MapLayer
            width={bw}
            height={bh}
            mapTheme={cfg.mapTheme ?? 'topo_day'}
            basemapImage={cfg.basemapImage}
            gridStyle={cfg.gridStyle ?? 'latlon'}
            scaleKm={cfg.scaleKm ?? 40}
            zones={cfg.zones ?? []}
            terrain={cfg.terrain ?? []}
            frontlines={cfg.frontlines ?? []}
            beatF={beatF}
            impact={beat.impact}
          />
          <ArrowLayer arrows={cfg.arrows ?? []} beatF={beatF} impact={beat.impact} frame={frame} />
          <UnitLayer units={cfg.units ?? []} beatF={beatF} impact={beat.impact} />
          <CombatLayer events={cfg.events ?? []} beatF={beatF} impact={beat.impact} frame={frame} />
        </g>
      </svg>

      <WargameHUD
        phase={cfg.phase}
        turnLabel={cfg.turnLabel}
        forceRatio={cfg.forceRatio}
        impact={beat.impact}
      />
    </div>
  );
};
