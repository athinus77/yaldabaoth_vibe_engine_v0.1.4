import { WargameMapConfig } from './types/wargame';

export interface BeatBar {
  label: string;
  value: number;
  color: string;
}

export interface BeatCard {
  num: string;
  text: string;
  beatOffset: number;
}

export type VisualType =
  | 'radar_pulse'
  | 'battle_clash'
  | 'beat_bars'
  | 'beat_cards'
  | 'wargame_map';

export interface BeatSceneItem {
  id: string;
  beats: number;
  headline: string;
  subline: string;
  highlight?: string;
  accent: string;
  visual_type: VisualType;
  visual_params?: {
    badge?: string;
    enemy_label?: string;
    ally_label?: string;
    enemy_count?: number;
    ally_count?: number;
    bars?: BeatBar[];
    cards?: BeatCard[];
    wargame?: WargameMapConfig;
  };
  startFrame: number;
  durationInFrames: number;
  localBeatFrames: number[];
}

export interface BeatTimelineData {
  meta: {
    title: string;
    fps: number;
    width: number;
    height: number;
    bpm: number;
    bgmFile: string;
    hasBgm: boolean;
  };
  totalFrames: number;
  beatFrames: number[];
  scenes: BeatSceneItem[];
}
