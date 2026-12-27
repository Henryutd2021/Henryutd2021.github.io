/* home.js — a course's home page: the semester's load curve and the schedule under it. Both are plain HTML (written by the
   course build step) and work as links without this script; with it, a week picked in the curve lights up its sessions, and a
   session under the pointer lights up its week. */
(function () {
  "use strict";
  if (typeof window === "undefined" || !window.LX) return;
  const LX = window.LX;
  LX.ready(() => {
    const curve = document.querySelector(".cx-load"), sched = document.querySelector(".cx-sched");
    if (!curve || !sched) return;
    const weeks = Array.from(curve.children), rows = Array.from(sched.querySelectorAll("li[data-lesson-id]"));
    const weekOf = r => Math.ceil(+r.querySelector(".n").textContent / 2);
    function light(w) {
      weeks.forEach((li, i) => li.classList.toggle("on", i + 1 === w));
      rows.forEach(r => r.classList.toggle("on", weekOf(r) === w));
    }
    weeks.forEach((li, i) => {
      const a = li.querySelector("a");
      a.addEventListener("click", e => {
        const t = document.getElementById("week-" + (i + 1)); if (!t) return;
        e.preventDefault(); light(i + 1); history.replaceState(null, "", "#week-" + (i + 1));
        t.scrollIntoView({ behavior: LX.reduced() ? "auto" : "smooth", block: "center" });
        const link = t.querySelector("a"); if (link) link.focus({ preventScroll: true });
      });
    });
    rows.forEach(r => r.addEventListener("pointerenter", () => weeks.forEach((li, i) => li.classList.toggle("on", i + 1 === weekOf(r)))));
    sched.addEventListener("pointerleave", () => weeks.forEach(li => li.classList.remove("on")));
    const m = /^#week-(\d+)$/.exec(location.hash); if (m) light(+m[1]);
  });
})();
