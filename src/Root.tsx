import React from 'react';
import { Composition } from 'remotion';
import timelineJson from './generated/timeline.json';
import { VibeBeatVideo } from './VibeBeatVideo';
import { BeatTimelineData } from './types';

const timeline = timelineJson as BeatTimelineData;

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="VibeBeatVideo"
      component={VibeBeatVideo}
      durationInFrames={Math.max(30, timeline.totalFrames)}
      fps={timeline.meta.fps || 30}
      width={timeline.meta.width || 1920}
      height={timeline.meta.height || 1080}
      defaultProps={{ timeline }}
    />
  );
};
