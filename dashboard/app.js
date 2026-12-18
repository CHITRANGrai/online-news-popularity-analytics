const state = { channel: "All", day: "All", video: "All", cross: null, search: "", sortKey: "shares", sortDir: -1 };
let rows = [];
let insights = {};

function pct(value) { return (value * 100).toFixed(1) + "%"; }
function median(list) {
  if (!list.length) return 0;
  const values = list.map((row) => row.shares).sort((a, b) => a - b);
  const mid = Math.floor(values.length / 2);
  return values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2;
}
function theme() {
  const saved = localStorage.getItem("news-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}
function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (!el) return;
  el.innerHTML = ["All", ...values].map((value) => `<option>${value}</option>`).join("");
}
function filtered() {
  return rows.filter((row) => {
    if (state.channel !== "All" && row.channel !== state.channel) return false;
    if (state.day !== "All" && row.day_type !== state.day) return false;
    if (state.video === "Has video" && !(row.num_videos > 0)) return false;
    if (state.video === "No video" && row.num_videos > 0) return false;
    if (state.cross && String(row[state.cross.field]) !== String(state.cross.value)) return false;
    if (state.search && !`${row.article_id} ${row.channel}`.toLowerCase().includes(state.search)) return false;
    return true;
  });
}
function rate(list) { return list.length ? list.filter((row) => row.popular === 1).length / list.length : 0; }
function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const weekend = rows.filter((row) => row.day_type === "weekend" && (state.channel === "All" || row.channel === state.channel));
  const weekday = rows.filter((row) => row.day_type === "weekday" && (state.channel === "All" || row.channel === state.channel));
  const gap = rate(weekend) - rate(weekday);
  const items = [
    ["Articles", list.length.toLocaleString(), "Filtered articles"],
    ["Popular rate", pct(rate(list)), `Weekend vs weekday ${gap >= 0 ? "+" : ""}${(gap * 100).toFixed(1)} pts`],
    ["Median shares", Math.round(median(list)).toLocaleString(), "Shares in the filtered set"],
    ["Popular articles", list.filter((row) => row.popular === 1).length.toLocaleString(), "At least 1,400 shares"],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `<article class="card kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="delta">${delta}</div></article>`).join("");
}
function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: dark ? "#eef3f8" : "#142033", family: "Segoe UI" }, margin: { t: 36, r: 16, b: 70, l: 64 }, ...layout }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point || !node.dataset.field) return;
      const value = node.dataset.axis === "x" ? point.x : point.y;
      if (state.cross && state.cross.field === node.dataset.field && String(state.cross.value) === String(value)) state.cross = null;
      else state.cross = { field: node.dataset.field, value };
      render();
    });
  }
}
function group(list, key) {
  const map = new Map();
  list.forEach((row) => {
    const item = map.get(row[key]) || [];
    item.push(row);
    map.set(row[key], item);
  });
  return map;
}
function renderCharts(list) {
  const channelNode = document.getElementById("channelChart");
  if (channelNode) {
    const map = group(list, "channel");
    const labels = [...map.keys()].sort((a, b) => median(map.get(b)) - median(map.get(a)));
    channelNode.dataset.field = "channel";
    channelNode.dataset.axis = "x";
    plot("channelChart", [{ type: "bar", x: labels, y: labels.map((key) => median(map.get(key))), marker: { color: "#1E3A5F" }, hovertemplate: "%{x}<br>median %{y:,.0f}<extra></extra>" }], { title: "Median shares by channel" });
  }
  const dayNode = document.getElementById("dayChart");
  if (dayNode) {
    dayNode.dataset.field = "day_type";
    dayNode.dataset.axis = "x";
    plot("dayChart", [{ type: "bar", x: ["weekday", "weekend"], y: ["weekday", "weekend"].map((key) => rate(list.filter((row) => row.day_type === key))), marker: { color: "#C2410C" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Popular rate by day type", yaxis: { tickformat: ".0%" } });
  }
  const videoNode = document.getElementById("videoChart");
  if (videoNode) {
    plot("videoChart", [{ type: "bar", x: ["No video", "Has video"], y: [median(list.filter((row) => row.num_videos === 0)), median(list.filter((row) => row.num_videos > 0))], marker: { color: "#0F6E56" }, hovertemplate: "%{x}<br>median %{y:,.0f}<extra></extra>" }], { title: "Median shares by video" });
  }
  const rateNode = document.getElementById("rateChart");
  if (rateNode) {
    const map = group(list, "channel");
    const labels = [...map.keys()].sort();
    rateNode.dataset.field = "channel";
    rateNode.dataset.axis = "x";
    plot("rateChart", [{ type: "bar", x: labels, y: labels.map((key) => rate(map.get(key))), marker: { color: "#1E3A5F" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Popular rate by channel", yaxis: { tickformat: ".0%" } });
  }
  const titleNode = document.getElementById("titleChart");
  if (titleNode) {
    const bands = [["1-8", 1, 8], ["9-11", 9, 11], ["12-14", 12, 14], ["15+", 15, 99]];
    plot("titleChart", [{ type: "bar", x: bands.map((band) => band[0]), y: bands.map((band) => median(list.filter((row) => row.n_tokens_title >= band[1] && row.n_tokens_title <= band[2]))), marker: { color: "#B45309" }, hovertemplate: "%{x} title words<br>median %{y:,.0f}<extra></extra>" }], { title: "Median shares by title length" });
  }
}
function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `<h2>Key insights</h2>
    <p>${insights.rows.toLocaleString()} articles. The median is ${insights.median_shares.toLocaleString()} shares, and ${pct(insights.popular_rate)} reach at least 1,400 shares.</p>
    <p>Weekend articles reach 1,400 shares at ${pct(insights.weekend_popular)}. Weekday articles reach that mark at ${pct(insights.weekday_popular)}.</p>
    <p>Social Media has a median of ${insights.socmed_median.toLocaleString()} shares. World has a median of ${insights.world_median.toLocaleString()}.</p>
    <p>Articles with a video have a median of ${insights.video_median.toLocaleString()} shares, against ${insights.no_video_median.toLocaleString()} with no video. A logistic model reached a holdout ROC-AUC of ${insights.model_auc.toFixed(2)}.</p>`;
}
function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => (a[state.sortKey] < b[state.sortKey] ? -1 : 1) * state.sortDir);
  const page = sorted.slice(0, 250);
  body.innerHTML = page.map((row) => `<tr><td>${row.article_id}</td><td>${row.channel}</td><td>${row.day_type}</td><td>${row.n_tokens_title}</td><td>${row.num_videos}</td><td>${row.shares.toLocaleString()}</td><td>${row.popular}</td></tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} articles. Showing the first ${page.length}.`;
}
function exportCsv() {
  const list = filtered();
  const header = ["article_id", "channel", "day_type", "n_tokens_title", "n_tokens_content", "num_videos", "shares", "popular"];
  const blob = new Blob([[header.join(",")].concat(list.map((row) => header.map((key) => row[key]).join(","))).join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-articles.csv";
  link.click();
}
function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) { chip.hidden = false; chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`; chip.onclick = () => { state.cross = null; render(); }; }
    else chip.hidden = true;
  }
  renderKpis(list); renderCharts(list); renderInsights(); renderTable(list);
}
function bind() {
  [["channel", "channel"], ["day", "day"], ["video", "video"]].forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", () => { state[key] = el.value; render(); });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => th.addEventListener("click", () => {
    if (state.sortKey === th.dataset.key) state.sortDir *= -1; else { state.sortKey = th.dataset.key; state.sortDir = 1; }
    render();
  }));
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    localStorage.setItem("news-theme", document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
    theme(); render();
  });
}
async function boot() {
  theme();
  const payload = await (await fetch("data/articles.json")).json();
  rows = payload.rows; insights = payload.insights;
  fillSelect("channel", [...new Set(rows.map((row) => row.channel))].sort());
  fillSelect("day", ["weekday", "weekend"]);
  bind();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}
boot();
