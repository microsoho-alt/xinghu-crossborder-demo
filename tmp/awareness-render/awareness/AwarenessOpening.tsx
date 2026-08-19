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
import episode from './episode.json';

type Cue = {
  id: string;
  start: number;
  end: number;
  text: string;
  caption: string;
  rate: string;
  emphasis?: boolean;
};

const cues = episode.narration as Cue[];

const palette = {
  ivory: '#F4EFE6',
  gold: '#D6B77A',
  cyan: '#8AB9BF',
  ink: '#111417',
};

const ShotClip: React.FC<{
  src: string;
  durationInFrames: number;
  playbackRate: number;
  fadeInFrames?: number;
  fadeOutFrames?: number;
}> = ({src, durationInFrames, playbackRate, fadeInFrames = 0, fadeOutFrames = 0}) => {
  const frame = useCurrentFrame();
  const fadeIn =
    fadeInFrames > 0
      ? interpolate(frame, [0, fadeInFrames], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.out(Easing.cubic),
        })
      : 1;
  const fadeOut =
    fadeOutFrames > 0
      ? interpolate(
          frame,
          [durationInFrames - fadeOutFrames, durationInFrames - 1],
          [1, 0],
          {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.in(Easing.cubic),
          },
        )
      : 1;

  return (
    <AbsoluteFill style={{opacity: Math.min(fadeIn, fadeOut), backgroundColor: palette.ink}}>
      <OffthreadVideo
        src={staticFile(src)}
        muted
        playbackRate={playbackRate}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
        }}
      />
    </AbsoluteFill>
  );
};

const CinematicFootage: React.FC = () => {
  const {fps} = useVideoConfig();

  const firstDuration = Math.round(10.5 * fps);
  const secondFrom = Math.round(9.8 * fps);
  const secondDuration = Math.round(11.4 * fps);
  const thirdFrom = Math.round(20.5 * fps);
  const thirdDuration = Math.round(11.5 * fps);
  const crossfade = Math.round(0.7 * fps);

  return (
    <AbsoluteFill>
      <Sequence from={0} durationInFrames={firstDuration}>
        <ShotClip
          src="awareness/shot-01.mp4"
          durationInFrames={firstDuration}
          playbackRate={0.96}
          fadeOutFrames={crossfade}
        />
      </Sequence>
      <Sequence from={secondFrom} durationInFrames={secondDuration}>
        <ShotClip
          src="awareness/shot-02.mp4"
          durationInFrames={secondDuration}
          playbackRate={0.885}
          fadeInFrames={crossfade}
          fadeOutFrames={crossfade}
        />
      </Sequence>
      <Sequence from={thirdFrom} durationInFrames={thirdDuration}>
        <ShotClip
          src="awareness/shot-03.mp4"
          durationInFrames={thirdDuration}
          playbackRate={0.876}
          fadeInFrames={crossfade}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

const FilmTreatment: React.FC = () => {
  const frame = useCurrentFrame();
  const shimmer = 0.018 + Math.sin(frame * 0.21) * 0.004;

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(180deg, rgba(6,10,13,0.28) 0%, rgba(6,10,13,0.02) 34%, rgba(6,10,13,0.08) 62%, rgba(6,10,13,0.58) 100%)',
        }}
      />
      <AbsoluteFill
        style={{
          opacity: shimmer,
          mixBlendMode: 'screen',
          backgroundImage:
            'repeating-radial-gradient(circle at 20% 30%, rgba(255,255,255,0.9) 0 0.7px, transparent 0.8px 3px)',
          backgroundSize: '7px 7px',
          transform: `translate(${frame % 3}px, ${(frame * 2) % 3}px)`,
        }}
      />
      <AbsoluteFill
        style={{
          boxShadow: 'inset 0 0 220px rgba(0,0,0,0.38)',
        }}
      />
    </AbsoluteFill>
  );
};

const SeriesHeader: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const endFade = interpolate(frame, [29 * fps, 30 * fps], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: 118,
        left: 78,
        right: 180,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        opacity: endFade,
        color: palette.ivory,
        fontFamily: 'Noto Sans CJK SC, Source Han Sans SC, sans-serif',
        textShadow: '0 2px 18px rgba(0,0,0,0.55)',
      }}
    >
      <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
        <div style={{width: 42, height: 2, backgroundColor: palette.gold}} />
        <div style={{fontSize: 30, fontWeight: 600, letterSpacing: 4}}>
          觉察体验课 · 00
        </div>
      </div>
      <div style={{fontSize: 22, fontWeight: 400, letterSpacing: 3, opacity: 0.78}}>
        开课仪式
      </div>
    </div>
  );
};

const MomentLabel: React.FC<{at: number; text: string}> = ({at, text}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const start = at * fps;
  const opacity = interpolate(frame, [start, start + 10, start + 44, start + 58], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const y = interpolate(frame, [start, start + 18], [18, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: 258,
        left: 90,
        opacity,
        transform: `translateY(${y}px)`,
        padding: '14px 22px',
        borderLeft: `3px solid ${palette.cyan}`,
        backgroundColor: 'rgba(8,12,15,0.34)',
        backdropFilter: 'blur(8px)',
        color: palette.ivory,
        fontFamily: 'Noto Sans CJK SC, Source Han Sans SC, sans-serif',
        fontSize: 29,
        fontWeight: 500,
        letterSpacing: 3,
        textShadow: '0 2px 12px rgba(0,0,0,0.55)',
      }}
    >
      {text}
    </div>
  );
};

const SubtitleLayer: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const active = cues.find((cue) => frame >= cue.start * fps && frame < cue.end * fps);

  if (!active) {
    return null;
  }

  const localFrame = frame - active.start * fps;
  const cueDuration = (active.end - active.start) * fps;
  const enter = spring({
    frame: localFrame,
    fps,
    config: {damping: 18, stiffness: 150, mass: 0.8},
    durationInFrames: Math.min(18, Math.round(cueDuration / 2)),
  });
  const leave = interpolate(localFrame, [cueDuration - 10, cueDuration], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const fontSize = active.emphasis ? 80 : 65;

  return (
    <div
      style={{
        position: 'absolute',
        left: 84,
        right: 190,
        bottom: 330,
        transform: `translateY(${(1 - enter) * 24}px)`,
        opacity: enter * leave,
        color: palette.ivory,
        fontFamily: active.emphasis
          ? 'Noto Serif CJK SC, Source Han Serif SC, serif'
          : 'Noto Sans CJK SC, Source Han Sans SC, sans-serif',
        fontSize,
        fontWeight: active.emphasis ? 700 : 600,
        lineHeight: 1.38,
        letterSpacing: active.emphasis ? 3 : 1.5,
        whiteSpace: 'pre-line',
        textAlign: 'left',
        textShadow: '0 3px 22px rgba(0,0,0,0.86), 0 1px 3px rgba(0,0,0,0.95)',
      }}
    >
      <div
        style={{
          width: 46,
          height: 4,
          marginBottom: 22,
          borderRadius: 999,
          backgroundColor: active.emphasis ? palette.gold : palette.cyan,
          boxShadow: '0 2px 12px rgba(0,0,0,0.35)',
        }}
      />
      {active.caption}
    </div>
  );
};

const EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const start = 29.35 * fps;
  const opacity = interpolate(frame, [start, start + 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const scale = interpolate(frame, [start, start + 28], [0.97, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  if (frame < start) {
    return null;
  }

  return (
    <AbsoluteFill
      style={{
        opacity,
        background: 'linear-gradient(180deg, rgba(7,10,12,0.20), rgba(7,10,12,0.82))',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '0 170px 0 90px',
        color: palette.ivory,
        textAlign: 'center',
        fontFamily: 'Noto Sans CJK SC, Source Han Sans SC, sans-serif',
      }}
    >
      <div style={{transform: `scale(${scale})`, width: '100%'}}>
        <div style={{fontSize: 25, letterSpacing: 6, color: palette.gold, marginBottom: 26}}>
          岸舟式心智重建
        </div>
        <div
          style={{
            fontFamily: 'Noto Serif CJK SC, Source Han Serif SC, serif',
            fontSize: 93,
            fontWeight: 700,
            lineHeight: 1.2,
            letterSpacing: 5,
            textShadow: '0 4px 30px rgba(0,0,0,0.72)',
          }}
        >
          觉察体验课
        </div>
        <div
          style={{
            width: 100,
            height: 2,
            margin: '34px auto 30px',
            backgroundColor: palette.cyan,
          }}
        />
        <div style={{fontSize: 29, lineHeight: 1.6, letterSpacing: 2, opacity: 0.9}}>
          下一集｜事件没有伤你，解释才会
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Soundtrack: React.FC = () => {
  const {fps} = useVideoConfig();
  return (
    <>
      <Audio
        src={staticFile('awareness/audio/bgm.wav')}
        volume={(frame) => {
          const fadeIn = interpolate(frame, [0, 2 * fps], [0, 0.13], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });
          const fadeOut = interpolate(frame, [29.5 * fps, 32 * fps], [0.13, 0.035], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });
          return Math.min(fadeIn, fadeOut);
        }}
      />
      {cues.map((cue) => (
        <Sequence key={cue.id} from={Math.round(cue.start * fps)}>
          <Audio src={staticFile(`awareness/audio/line-${cue.id}.mp3`)} volume={1} />
        </Sequence>
      ))}
    </>
  );
};

export const AwarenessOpening: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: palette.ink}}>
      <CinematicFootage />
      <FilmTreatment />
      <SeriesHeader />
      <MomentLabel at={10.15} text="01｜让身体回来" />
      <MomentLabel at={20.85} text="02｜启动旁观者" />
      <SubtitleLayer />
      <EndCard />
      <Soundtrack />
    </AbsoluteFill>
  );
};
