const KEY = "toolhub.recents";
const MAX = 5;

export function getRecents(): string[] {
  try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; }
}
export function pushRecent(id: string) {
  try {
    const list = [id, ...getRecents().filter((x) => x !== id)].slice(0, MAX);
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch { /* ignore */ }
}
