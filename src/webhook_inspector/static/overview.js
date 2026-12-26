// The overview: four numbers and three charts, drawn without a library.
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";

function shape(tag, attributes) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  return node;
}

function text(tag, content, className = "") {
  const node = document.createElement(tag);
  node.textContent = content;
  node.className = className;
  return node;
}

function drawTiles(data, formatSize) {
  const tiles = [
    ["Requests", data.total],
    ["Busiest minute", Math.max(...data.per_minute)],
    ["Repeated deliveries", data.repeats],
    ["Largest body", formatSize(data.largest)],
  ];
  $("tiles").replaceChildren(
    ...tiles.map(([label, value]) => {
      const tile = document.createElement("div");
      tile.append(text("dt", label), text("dd", value));
      return tile;
    }),
  );
}

function drawMinutes(counts) {
  const [width, height] = [600 / counts.length, 100];
  const top = Math.max(1, ...counts);
  const chart = $("minutes");
  chart.setAttribute(
    "aria-label",
    `Column chart. ${counts.reduce((a, b) => a + b)} requests in the last hour, at most ${Math.max(...counts)} in one minute.`,
  );
  chart.replaceChildren(shape("line", { x1: 0, x2: 600, y1: 110, y2: 110, class: "axis" }));
  counts.forEach((count, index) => {
    const size = (count / top) * height;
    const x = index * width;
    if (count) {
      const bar = { x: x + 1, y: 110 - size, width: width - 2, height: size, rx: 2, class: "column" };
      chart.append(shape("rect", bar));
    }
    // The whole height reacts, not only the column.
    const area = shape("rect", { x, y: 0, width, height: 110, class: "hit" });
    const ago = counts.length - 1 - index;
    const when = ago ? `${ago} min ago` : "this minute";
    area.addEventListener("mouseenter", () => ($("minute-readout").textContent = `${when}: ${count}`));
    area.addEventListener("mouseleave", () => ($("minute-readout").textContent = ""));
    chart.append(area);
  });
  for (const [x, anchor, label] of [[0, "start", "1 hour ago"], [600, "end", "now"]]) {
    const node = shape("text", { x, y: 126, "text-anchor": anchor });
    node.textContent = label;
    chart.append(node);
  }
}

function drawBars(list, pairs, classFor) {
  const top = Math.max(1, ...pairs.map(([, count]) => count));
  list.replaceChildren(
    ...pairs.map(([name, count]) => {
      const row = document.createElement("li");
      const bar = text("span", "", `fill ${classFor(name)}`);
      bar.style.width = `${(count / top) * 100}%`;
      const track = text("span", "", "track");
      track.append(bar);
      row.append(text("span", name), track, text("span", count, "number"));
      return row;
    }),
  );
}

export function drawOverview(data, formatSize) {
  drawTiles(data, formatSize);
  drawMinutes(data.per_minute);
  drawBars($("methods"), data.methods, (name) => `fill-${name}`);
  drawBars($("services"), data.services, () => "fill-service");
}
