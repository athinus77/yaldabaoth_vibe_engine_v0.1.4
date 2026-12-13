export interface BeatState {
  beatIndex: number;
  framesSinceBeat: number;
  /** 1.0 right on the beat, exponentially decaying to 0.0 */
  impact: number;
  /** true on beat 0, 4, 8... */
  isDownbeat: boolean;
}

export function getBeatState(frame: number, localBeatFrames: number[]): BeatState {
  let beatIndex = 0;
  for (let i = 0; i < localBeatFrames.length; i++) {
    if (frame >= localBeatFrames[i]) {
      beatIndex = i;
    } else {
      break;
    }
  }
  const lastBeatFrame = localBeatFrames[beatIndex] ?? 0;
  const framesSinceBeat = Math.max(0, frame - lastBeatFrame);
  const impact = Math.exp(-framesSinceBeat * 0.28);
  return {
    beatIndex,
    framesSinceBeat,
    impact,
    isDownbeat: beatIndex % 4 === 0,
  };
}
