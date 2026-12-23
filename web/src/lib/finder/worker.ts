import type { Manifest } from "../static/dataset.ts";
import type { Weights } from "../weights.ts";
import { answer } from "./host.ts";
import type { Rules } from "./rules.ts";

interface Request {
  id: number;
  manifest: Manifest;
  rules: Rules;
  weights: Weights;
}

const scope = self as unknown as {
  onmessage: (e: MessageEvent<Request>) => void;
  postMessage: (m: unknown, transfer?: Transferable[]) => void;
};

scope.onmessage = ({ data }) => {
  answer(data.manifest, data.rules, data.weights).then(
    (result) => scope.postMessage({ id: data.id, result }, [result.keys.buffer]),
    (e: unknown) => scope.postMessage({ id: data.id, error: String(e) }),
  );
};
