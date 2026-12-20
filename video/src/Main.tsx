import { AbsoluteFill, Audio, Sequence, getStaticFiles, interpolate, staticFile, useVideoConfig } from "remotion";
import { BG, type FormatId, type SceneId, sceneFrames } from "./config";
import { ensureFonts } from "./lib/theme";
import { Compare } from "./scenes/Compare";
import { Cta } from "./scenes/Cta";
import { How } from "./scenes/How";
import { Hook, Problem } from "./scenes/Listings";
import { Opening } from "./scenes/Opening";
import { Priority } from "./scenes/Priority";
import { Transparency } from "./scenes/Transparency";

ensureFonts();

const SCENES: Record<SceneId, (p: { dur: number }) => React.ReactNode> = {
  hook: Hook,
  problem: Problem,
  opening: Opening,
  how: How,
  priority: Priority,
  compare: Compare,
  transparency: Transparency,
  cta: Cta,
};

export function hasMusic() {
  return getStaticFiles().some((f) => f.name === "music.mp3");
}

export function Main({ format }: { format: FormatId }) {
  const { durationInFrames, fps } = useVideoConfig();
  const music = hasMusic();
  return (
    <AbsoluteFill style={{ background: BG.dark }}>
      {sceneFrames(format).map(({ id, from, frames }) => {
        const Scene = SCENES[id];
        return (
          <Sequence key={id} from={from} durationInFrames={frames} name={id}>
            <Scene dur={frames} />
          </Sequence>
        );
      })}
      {music && (
        <Audio
          src={staticFile("music.mp3")}
          volume={(f) =>
            interpolate(f, [0, fps, durationInFrames - fps * 1.5, durationInFrames], [0, 0.8, 0.8, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
          }
        />
      )}
    </AbsoluteFill>
  );
}
