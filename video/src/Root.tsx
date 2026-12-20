import { Composition } from "remotion";
import { FORMATS, FPS, type FormatId, totalFrames } from "./config";
import { Main } from "./Main";

export function Root() {
  return (
    <>
      {(Object.keys(FORMATS) as FormatId[]).map((id) => (
        <Composition
          key={id}
          id={FORMATS[id].id}
          component={Main}
          width={FORMATS[id].width}
          height={FORMATS[id].height}
          fps={FPS}
          durationInFrames={totalFrames(id)}
          defaultProps={{ format: id }}
        />
      ))}
    </>
  );
}
