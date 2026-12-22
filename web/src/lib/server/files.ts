import { readFile } from "node:fs/promises";
import { join } from "node:path";

export async function serverJson<T>(name: string): Promise<T> {
  return JSON.parse(await readFile(join(process.cwd(), "server-data", name), "utf8")) as T;
}

export function serverBytes(name: string): Promise<Buffer> {
  return readFile(join(process.cwd(), "server-data", name));
}

export async function publicJson<T>(name: string): Promise<T> {
  return JSON.parse(await readFile(join(process.cwd(), "public", "data", name), "utf8")) as T;
}

export function once<T>(run: () => Promise<T>): () => Promise<T> {
  let p: Promise<T> | null = null;
  return () => {
    p ??= run().catch((e) => {
      p = null;
      throw e;
    });
    return p;
  };
}
