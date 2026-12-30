// The guessing game. The rounds come from outputs/game.json by way of the JSON block in the page.
(function () {
  const { rounds, cushion } = JSON.parse(document.getElementById("rounds").textContent);
  const game = document.getElementById("game");
  const LABELS = ["Cushion: what's left after paying everyone back", "Loans gone bad", "Profit over the year",
    "Deposits too big to be insured", "Paper losses on bonds"];
  const PER = ["of assets", "lent", "of assets", "deposited", "of cushion"];
  let at = 0, right = 0;

  const el = (tag, props, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  const money = v => (v < 0 ? "\u2212" : "") + "$" + Math.abs(v).toFixed(2);

  function play() {
    const r = rounds[at], failedLeft = Math.random() < 0.5;
    const cols = failedLeft ? [r.failed, r.open] : [r.open, r.failed];
    const heads = ["Bank A", "Bank B"].map(n => el("th", { scope: "col" }, n));
    const body = LABELS.map((l, i) => el("tr", {},
      el("th", { scope: "row" }, l, el("small", {}, "per $100 " + PER[i])), ...cols.map(c => el("td", {}, money(c[i])))));
    const buttons = ["Bank A", "Bank B"].map((n, i) => el("button", { type: "button", onclick: () => answer(i) }, n + " failed"));
    const after = el("div", { className: "after" });
    after.setAttribute("aria-live", "polite");
    game.replaceChildren(
      el("p", { className: "count" }, `Round ${at + 1} of ${rounds.length}, reports from ${r.when}`),
      el("table", {}, el("thead", {}, el("tr", {}, el("td"), ...heads)), el("tbody", {}, ...body)),
      el("div", { className: "picks" }, ...buttons), after);

    function answer(i) {
      const ok = (i === 0) === failedLeft;
      right += ok;
      buttons.forEach(b => b.remove());
      heads.forEach((h, k) => h.append(el("span", (k === 0) === failedLeft ? { className: "stamp" } : { className: "open" },
        (k === 0) === failedLeft ? "Failed" : "Still open")));
      const last = at === rounds.length - 1;
      const next = el("button", { type: "button", onclick: last ? finish : () => { at++; play(); } }, last ? "See how you did" : "Next pair");
      after.append(el("p", {}, el("b", {}, ok ? "Yes. " : "No, the other one. "), `${r.story} Closed ${r.closed}.`), next);
      next.focus({ preventScroll: true });
    }
  }

  function finish() {
    const line = right > cushion ? `Always picking the thinner cushion gets ${cushion}, so you beat it.`
      : right === cushion ? `So does always picking the thinner cushion.` : `Always picking the thinner cushion gets ${cushion}.`;
    game.className = "done";
    game.replaceChildren(el("p", { className: "score" }, `You got ${right} of ${rounds.length}.`), el("p", {}, line + " " + game.dataset.all),
      el("button", { type: "button", onclick: () => { at = right = 0; game.className = ""; play(); } }, "Play again"));
  }
  play();
})();
