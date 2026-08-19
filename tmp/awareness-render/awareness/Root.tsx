import React from 'react';
import {Composition} from 'remotion';
import {AwarenessOpening} from './AwarenessOpening';
import episode from './episode.json';

export const FPS = 30;
export const DURATION_SECONDS = episode.durationSeconds;

export const AwarenessRoot: React.FC = () => {
  return (
    <Composition
      id="AwarenessOpening"
      component={AwarenessOpening}
      durationInFrames={FPS * DURATION_SECONDS}
      fps={FPS}
      width={1080}
      height={1920}
    />
  );
};
