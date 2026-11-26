// ---------- language (PT default, EN via data-en) ----------
const i18n = [...document.querySelectorAll("[data-en]")];
i18n.forEach((el) => { el.dataset.pt = el.innerHTML; });
function setLang(lang) {
  i18n.forEach((el) => { el.innerHTML = lang === "en" ? el.dataset.en : el.dataset.pt; });
  document.documentElement.lang = lang === "en" ? "en" : "pt-BR";
  document.getElementById("lang-l").textContent = lang === "en" ? "PT" : "EN";
  try { localStorage.setItem("cvw-lang", lang); } catch (e) {}
}
let lang = null;
try { lang = localStorage.getItem("cvw-lang"); } catch (e) {}
if (!lang) lang = (navigator.language || "pt").toLowerCase().startsWith("pt") ? "pt" : "en";
if (lang === "en") setLang("en");
document.getElementById("lang").addEventListener("click", () => {
  lang = lang === "en" ? "pt" : "en"; setLang(lang);
});

// ---------- marquee: duplicate items for a seamless loop ----------
const track = document.getElementById("track");
track.innerHTML += track.innerHTML;

// ---------- reveal on scroll ----------
const io = new IntersectionObserver((entries) => entries.forEach((e) => {
  if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
}), { threshold: 0.12 });
document.querySelectorAll(".rv").forEach((el) => io.observe(el));

// ---------- demo chapters ----------
const video = document.getElementById("demo-video");
const chapterBtns = [...document.querySelectorAll("#chapters button")];
chapterBtns.forEach((b) => b.addEventListener("click", () => {
  video.currentTime = Number(b.dataset.t); video.play().catch(() => {});
}));
video.addEventListener("timeupdate", () => {
  let cur = -1;
  chapterBtns.forEach((b, i) => { if (video.currentTime >= Number(b.dataset.t)) cur = i; });
  chapterBtns.forEach((b, i) => b.classList.toggle("on", i === cur));
});

// keep the statement chip on the 3D opener part of the demo
const chip = document.getElementById("chip-video");
chip.addEventListener("timeupdate", () => { if (chip.currentTime < 49.5 || chip.currentTime > 55.8) chip.currentTime = 49.5; });

// ---------- component filters ----------
const rows = [...document.querySelectorAll("#rows .row")];
document.getElementById("filters").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  document.querySelectorAll("#filters button").forEach((x) => x.classList.toggle("on", x === b));
  const f = b.dataset.f;
  rows.forEach((r) => r.classList.toggle("dim", f !== "all" && !r.dataset.k.split(" ").includes(f)));
});

// ---------- install tabs + copy ----------
let os = /Win/i.test(navigator.platform || navigator.userAgent) ? "win" : "unix";
function setOS(v) {
  os = v;
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.os === v));
  document.querySelectorAll(".code pre").forEach((p) => { p.hidden = p.dataset.os !== v; });
}
setOS(os);
document.getElementById("tabs").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (b) setOS(b.dataset.os);
});
document.getElementById("copy").addEventListener("click", async (e) => {
  const text = document.querySelector(`.code pre[data-os="${os}"]`).textContent;
  try {
    await navigator.clipboard.writeText(text);
    const b = e.currentTarget, old = b.innerHTML;
    b.textContent = lang === "en" ? "Copied ✓" : "Copiado ✓";
    setTimeout(() => { b.innerHTML = old; }, 1600);
  } catch (err) {}
});

// ---------- hero 3D ----------
const canvas = document.getElementById("hero3d");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
import("./mark3d.js?v=5").then(({ createMark }) => {
  const mark = createMark(canvas, { distance: innerWidth < 640 ? 12.5 : 9.5 });
  const fit = () => { const r = canvas.getBoundingClientRect(); mark.resize(r.width, r.height); };
  fit(); addEventListener("resize", fit);
  let visible = true;
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(canvas);
  let px = 0, py = 0, tx = 0, ty = 0;
  addEventListener("pointermove", (e) => {
    tx = (e.clientX / innerWidth - 0.5) * 2; ty = (e.clientY / innerHeight - 0.5) * 2;
  });
  const t0 = performance.now();
  if (reduce) { mark.renderAt(2.2); return; }
  (function loop() {
    requestAnimationFrame(loop);
    if (!visible) return;
    px += (tx - px) * 0.05; py += (ty - py) * 0.05;
    mark.setPointer(px, py);
    mark.renderAt((performance.now() - t0) / 1000);
  })();
}).catch(() => { canvas.remove(); });
