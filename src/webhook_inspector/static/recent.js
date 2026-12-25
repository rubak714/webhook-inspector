// Inspectors opened in this browser, so a closed tab is not a lost inspector.
const KEY = "webhook-inspector:recent";

export function loadRecent() {
  try {
    const list = JSON.parse(localStorage.getItem(KEY));
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

function save(list) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list.slice(0, 8)));
  } catch {
    // Storage is blocked or full. The list is only a convenience.
  }
}

export function remember(id) {
  save([{ id, at: Date.now() }, ...loadRecent().filter((r) => r.id !== id)]);
}

export function forget(id) {
  save(loadRecent().filter((r) => r.id !== id));
}
