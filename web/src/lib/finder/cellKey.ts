export function cellKey(id: string): number {
  return parseInt(id.slice(3, 12), 16);
}
