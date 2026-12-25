import { loadRecent } from "./recent.js";

const button = document.getElementById("create");
const error = document.getElementById("error");

button.addEventListener("click", async () => {
  button.disabled = true;
  error.textContent = "";
  try {
    const response = await fetch("/api/bins", { method: "POST" });
    if (!response.ok) throw new Error();
    const { view_url } = await response.json();
    location.href = new URL(view_url).pathname;
  } catch {
    error.textContent = "The server did not answer. Check that it is running and try again.";
    button.disabled = false;
  }
});

// Coming back with the browser's Back button restores the page as it was left.
addEventListener("pageshow", () => (button.disabled = false));

const recent = loadRecent();
if (recent.length) {
  document.getElementById("recent").hidden = false;
  document.getElementById("recent-list").append(
    ...recent.map(({ id, at }) => {
      const link = document.createElement("a");
      link.href = `/b/${encodeURIComponent(id)}`;
      link.textContent = `${String(id).slice(0, 8)}…`;
      const item = document.createElement("li");
      item.append(link, ` opened ${new Date(at).toLocaleString()}`);
      return item;
    }),
  );
}
