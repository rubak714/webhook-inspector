// Everything shown here was written by strangers, so it only ever reaches the
// page through textContent. There is no innerHTML in this file, on purpose.
import { drawOverview } from "./overview.js";
import { forget, remember } from "./recent.js";

const PAGE_SIZE = 50;
const viewId = location.pathname.split("/").pop();
const api = `/api/bins/${viewId}`;
const $ = (id) => document.getElementById(id);

const requests = new Map(); // id -> summary
let bin = null;
let selected = null; // id
let detail = null;
let showRaw = false;
let hasOlder = false;
let gone = false;
let overviewOpen = false;
let unseen = 0; // requests that arrived while the tab was in the background

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function call(path, options) {
  const response = await fetch(api + path, options);
  if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
  return response.status === 204 ? null : response.json();
}

const send = (method, data) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

function formatSize(bytes) {
  if (bytes < 1000) return `${bytes} B`;
  return bytes < 1e6 ? `${(bytes / 1000).toFixed(1)} kB` : `${(bytes / 1e6).toFixed(1)} MB`;
}

function formatTime(seconds) {
  const date = new Date(seconds * 1000);
  const time = date.toLocaleTimeString();
  return date.toDateString() === new Date().toDateString()
    ? time
    : `${date.toLocaleDateString()} ${time}`;
}

async function copy(text, button) {
  const label = button.dataset.label ?? (button.dataset.label = button.textContent);
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy failed"; // the clipboard needs https or localhost
  }
  setTimeout(() => (button.textContent = label), 1500);
}

// List

function renderList() {
  const words = $("filter").value.toLowerCase().split(/\s+/);
  const items = [...requests.values()]
    .filter((item) => {
      const { method, path, query, service, event } = item;
      const searchable = [method, path, query, service, event].join(" ").toLowerCase();
      return words.every((word) => searchable.includes(word));
    })
    .sort((a, b) => b.id - a.id);
  const total = requests.size;
  const count = `${total}${hasOlder ? "+" : ""}`;
  $("count").textContent =
    items.length === total
      ? `${count} request${total === 1 && !hasOlder ? "" : "s"}`
      : `${items.length} of ${count}`;
  $("clear").disabled = !total;
  $("older").hidden = !hasOlder;
  const focused = document.activeElement?.dataset?.id;
  $("list").replaceChildren(
    ...items.map((item) => {
      const button = element("button", "item");
      button.dataset.id = item.id;
      button.setAttribute("aria-pressed", item.id === selected);
      const target = (item.path || "/") + (item.query ? `?${item.query}` : "");
      button.append(
        element("span", `method ${item.method}`, item.method),
        element("span", "target", target),
        element("span", "muted", `${formatTime(item.received_at)}, ${formatSize(item.size)}`),
      );
      const tags = element("span", "tags");
      if (item.service) {
        const label = item.event ? `${item.service}: ${item.event}` : item.service;
        tags.append(element("span", "service", label));
      }
      if (item.attempt > 1) tags.append(element("span", "repeat", `delivery ${item.attempt}`));
      button.append(tags);
      const row = element("li");
      row.append(button);
      return row;
    }),
  );
  if (focused) $("list").querySelector(`[data-id="${focused}"]`)?.focus();
  $("open-overview").setAttribute("aria-pressed", overviewOpen);
  showPane();
}

function showPane() {
  $("overview").hidden = !overviewOpen;
  $("request").hidden = overviewOpen || detail === null;
  $("empty").hidden = overviewOpen || detail !== null || requests.size > 0;
}

function addRequests(items) {
  for (const item of items) requests.set(item.id, item);
  // Follow new arrivals only until the user picks something themselves.
  if (overviewOpen) refreshOverview();
  else if (selected === null && requests.size) select(Math.max(...requests.keys()));
  renderList();
}

$("list").addEventListener("click", (event) => {
  const id = event.target.closest("button")?.dataset.id;
  if (id) select(Number(id));
});

$("filter").addEventListener("input", renderList);

// Up and down move through the list like in a mail program.
$("list").addEventListener("keydown", (event) => {
  const step = { ArrowDown: "nextElementSibling", ArrowUp: "previousElementSibling" }[event.key];
  const target = step && event.target.closest("li")?.[step]?.querySelector("button");
  if (!target) return;
  event.preventDefault();
  target.focus();
  select(Number(target.dataset.id));
});

$("older").addEventListener("click", async () => {
  const items = await call(`/requests?limit=${PAGE_SIZE}&before=${Math.min(...requests.keys())}`);
  hasOlder = items.length === PAGE_SIZE;
  addRequests(items);
});

function reset() {
  requests.clear();
  selected = detail = null;
  hasOlder = false;
  if (overviewOpen) refreshOverview();
  renderList();
}

$("clear").addEventListener("click", async () => {
  await call("/requests", { method: "DELETE" });
  reset();
});

// Overview

let refreshTimer = null;

function refreshOverview() {
  // A burst of requests should not cause a burst of redraws.
  refreshTimer ??= setTimeout(async () => {
    refreshTimer = null;
    drawOverview(await call("/overview"), formatSize);
  }, 250);
}

$("open-overview").addEventListener("click", async () => {
  drawOverview(await call("/overview"), formatSize);
  overviewOpen = true;
  selected = null;
  renderList();
});

// Detail

async function select(id) {
  selected = id;
  overviewOpen = false;
  renderList();
  try {
    const loaded = await call(`/requests/${id}`);
    if (selected !== id) return; // another one was picked meanwhile
    detail = loaded;
    showRaw = false;
    renderDetail();
  } catch {
    if (selected !== id) return;
    requests.delete(id); // dropped by the per-inspector limit
    selected = null;
    renderList();
  }
}

function fillTable(tbody, pairs) {
  tbody.replaceChildren(
    ...pairs.map(([name, value]) => {
      const row = element("tr");
      const head = element("th", "", name);
      head.scope = "row";
      row.append(head, element("td", "", value));
      return row;
    }),
  );
}

function renderBody() {
  const { kind, text, pretty, fields } = detail.body;
  const label = kind === "binary" && detail.size > 1024 ? "binary, first 1024 bytes" : kind;
  $("body-kind").textContent = label + (detail.unpacked ? ", unpacked for reading" : "");
  $("body").classList.toggle("hex", kind === "binary");
  const parsed = pretty !== null || fields !== null;
  $("toggle-raw").hidden = !parsed;
  $("toggle-raw").textContent = showRaw ? "Show parsed" : "Show raw";
  const asTable = fields !== null && !showRaw;
  $("fields").hidden = !asTable;
  $("body").hidden = asTable;
  if (asTable) fillTable($("fields").tBodies[0], fields);
  else $("body").textContent = kind === "empty" ? "No body" : showRaw ? text : (pretty ?? text);
}

function renderDetail() {
  showPane();
  $("method").textContent = detail.method;
  $("method").className = `method ${detail.method}`;
  $("path").textContent = detail.path || "/";
  $("meta").textContent = [
    `#${detail.id}`,
    new Date(detail.received_at * 1000).toLocaleString(),
    `from ${detail.client || "unknown"}`,
    formatSize(detail.size),
    ...(detail.attempt > 1 ? [`delivery ${detail.attempt} of the same event`] : []),
    ...(detail.service ? [`looks like ${detail.service}`] : []),
  ].join(", ");
  $("download").href = `${api}/requests/${detail.id}/body`;
  const query = [...new URLSearchParams(detail.query)];
  $("query-section").hidden = !query.length;
  fillTable($("query"), query);
  fillTable($("headers"), detail.headers);
  $("verdict").textContent = "";
  if (detail.signature_provider) $("provider").value = detail.signature_provider;
  renderBody();
}

$("toggle-raw").addEventListener("click", () => {
  showRaw = !showRaw;
  renderBody();
});
$("copy-curl").addEventListener("click", (event) => copy(detail.curl, event.currentTarget));

$("verify").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = detail.id;
  const verdict = $("verdict");
  try {
    const data = { provider: $("provider").value, secret: $("secret").value };
    const result = await call(`/requests/${id}/verify`, send("POST", data));
    if (detail?.id !== id) return;
    verdict.className = result.valid ? "good" : "bad";
    verdict.textContent = (result.valid ? "Valid. " : "Not valid. ") + result.reason;
  } catch (error) {
    verdict.className = "bad";
    verdict.textContent = error.message;
  }
});

// Reply settings

$("open-response").addEventListener("click", () => {
  const form = $("response-form");
  for (const [name, value] of Object.entries(bin.response)) form.elements[name].value = value;
  $("response-error").textContent = "";
  $("response-dialog").showModal();
});
$("response-cancel").addEventListener("click", () => $("response-dialog").close());

$("response-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget));
  data.status = Number(data.status);
  data.delay_seconds = Number(data.delay_seconds);
  try {
    bin.response = await call("/response", send("PUT", data));
    $("response-dialog").close();
  } catch (error) {
    $("response-error").textContent = error.message;
  }
});

// Two presses instead of confirm(), which blocks the page.
$("delete-bin").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  if (!button.dataset.armed) {
    button.dataset.armed = "yes";
    button.textContent = "Press again to delete";
    setTimeout(() => {
      delete button.dataset.armed;
      button.textContent = "Delete inspector";
    }, 4000);
    return;
  }
  await call("", { method: "DELETE" });
  leave();
});

function leave() {
  gone = true;
  forget(viewId);
  location.href = "/";
}

// Live updates

function setLive(state, text) {
  $("live").className = `live ${state}`;
  $("live").textContent = text;
}

function connect(attempt = 0) {
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${scheme}://${location.host}/ws/${viewId}`);

  socket.addEventListener("message", async (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "request") {
      addRequests([message.request]);
      if (document.hidden) document.title = `(${++unseen}) Webhook Inspector`;
    }
    if (message.type === "cleared") reset();
    if (message.type === "deleted") leave();
    if (message.type === "ready") {
      attempt = 0;
      setLive("on", "Live");
      await catchUp();
    }
  });
  socket.addEventListener("close", (event) => {
    if (gone) return;
    if (event.code === 4404) return leave();
    setLive("off", "Reconnecting");
    setTimeout(() => connect(attempt + 1), Math.min(500 * 2 ** attempt, 15000));
  });
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  unseen = 0;
  document.title = "Webhook Inspector";
});

async function catchUp() {
  if (!requests.size) {
    const items = await call(`/requests?limit=${PAGE_SIZE}`);
    hasOlder = items.length === PAGE_SIZE;
    addRequests(items);
    return;
  }
  let missed;
  do {
    missed = await call(`/requests?limit=200&after=${Math.max(...requests.keys())}`);
    addRequests(missed);
  } while (missed.length === 200);
}

bin = await call("");
remember(viewId);
$("hook-url").value = bin.hook_url;
$("hook-url").addEventListener("focus", (event) => event.currentTarget.select());
$("export").href = `${api}/export`;
$("copy-hook").addEventListener("click", (event) => copy(bin.hook_url, event.currentTarget));
const sample = `curl -X POST '${bin.hook_url}/orders?source=test' \\\n  -H 'Content-Type: application/json' \\\n  -d '{"event": "order.paid", "amount": 4200}'`;
$("sample").textContent = sample;
$("copy-sample").addEventListener("click", (event) => copy(sample, event.currentTarget));
renderList();
connect();
