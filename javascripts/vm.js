/* Render the VM lane's runs on the VM Runs page.
 *
 * Same arrangement as images.js and for the same reason: the numbers
 * are not built into the site. vm.yml's publish job puts each run's
 * summary.json on gh-pages under data/vm/<stamp>/ and runs vmsite.py,
 * which writes data/vm/index.json over all of them, and this fetches
 * at runtime.
 *
 * Shape of data/vm/index.json (see .builders/vmsite.py), newest first:
 *   { runs: [{ stamp, build, runner, runner_cpu, stages[] }] }
 * where a stage is
 *   { name, result, metrics }
 * and metrics may hold seconds, startup_s, decode_tps, computed_s and
 * cached_s. One run in full, with every check, is its
 * data/vm/<stamp>/summary.json as .builders/vm-test.sh wrote it.
 *
 * Every number here is an emulator's on whichever hosted runner the
 * run drew, so the runner is on every row and under every bar group:
 * the same wheels have taken twice as long on one as on another.
 */

(function () {
  "use strict";

  // Site root is not knowable from here — Pages serves from
  // /rocm-bake/, `mkdocs serve` from /, dist/site from a file:// path.
  const ROOTS = [
    "../data/",
    "../../data/",
    "data/",
    "/rocm-bake/data/",
    "/data/",
  ];

  // Order, titles and colours as in vmsite.py, so a stage is the same
  // colour here as in the charts under data/vm/. Fixed per stage, not
  // per position: a chart that lacks a stage does not repaint the rest.
  const STAGES = ["vllm", "lmcache", "nixl-nvme", "nixl-nvmeof"];
  const TITLES = {
    install: "Install",
    vllm: "vLLM alone",
    lmcache: "LMCache MP, L1",
    "nixl-nvme": "NIXL L2, NVMe",
    "nixl-nvmeof": "NIXL L2, NVMe-oF",
  };
  const COLOURS = {
    vllm: "#2a78d6",
    lmcache: "#eb6834",
    "nixl-nvme": "#1baf7a",
    "nixl-nvmeof": "#8a63d2",
  };

  // canvas id -> [metric, what it is, unit]. Each is drawn only once
  // two runs carry the metric: one bar is not a series.
  const CHARTS = {
    "vm-stage": ["seconds", "stage wall clock", "s"],
    "vm-startup": ["startup_s", "time to /health", "s"],
    "vm-decode": ["decode_tps", "decode rate", "tok/s"],
    "vm-cached": ["cached_s", "repeated prompt, from the cache", "s"],
  };

  // The newest that fit. The table lists every run.
  const CHARTED = 24;

  let charts = [];

  async function get(url) {
    try {
      const res = await fetch(url, { cache: "no-store" });
      if (res.ok) return await res.json();
    } catch (e) {
      /* the caller tries the next candidate */
    }
    return null;
  }

  // A site last published before index.json existed has only the list
  // of stamps and each run's own summary, so read those. The runner is
  // then the CPU's name less its trademarks: shortening it properly is
  // vmsite.py's, and is not repeated here.
  async function load() {
    for (const root of ROOTS) {
      const index = await get(root + "vm/index.json");
      if (index && Array.isArray(index.runs)) {
        return { root: root, runs: index.runs };
      }
      const stamps = await get(root + "vm/runs.json");
      if (!Array.isArray(stamps)) continue;
      const runs = await Promise.all(
        stamps.map(async function (stamp) {
          const s = await get(root + "vm/" + stamp + "/summary.json");
          if (!s || !Array.isArray(s.stages)) return null;
          const cpu = (s.runner || {}).cpu || null;
          return {
            stamp: stamp,
            build: s.rocm_torch || "?",
            runner: cpu && cpu.replace(/\((R|TM)\)/g, ""),
            runner_cpu: cpu,
            stages: s.stages,
          };
        })
      );
      return { root: root, runs: runs.filter(Boolean) };
    }
    return null;
  }

  function el(tag, props, ...children) {
    const node = Object.assign(document.createElement(tag), props || {});
    node.append(...children.filter((c) => c != null));
    return node;
  }

  function note(target, text) {
    target.replaceChildren(el("p", { className: "bench-empty" }, text));
  }

  // 20261223T011116Z -> 2026-12-23 01:11
  function when(stamp) {
    const m = /^(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)/.exec(stamp || "");
    return m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : stamp;
  }

  // A measurement, or a dash: absent is not zero. Always with its
  // decimals: JSON's 9.0 arrives as 9, and "8.80s" beside "9s" reads
  // as two kinds of number.
  function num(value, unit) {
    if (typeof value !== "number") return "–";
    return (value < 10 ? value.toFixed(2) : value.toFixed(1)) + (unit || "");
  }

  // Seconds and rates are measurements; the rest of a stage's metrics
  // are counts, and a count has no decimals.
  function metric(key, value) {
    return /(_s|_tps|seconds)$/.test(key) ? num(value) : String(value);
  }

  function stage(run, name) {
    return (run.stages || []).find((st) => st.name === name) || null;
  }

  // What one stage of one run says: its result, then the numbers worth
  // a column. `text` is the two on one line, for a heading.
  function cell(st) {
    if (!st) return { result: "–", bits: [], text: "–", cls: "vm-skip" };
    if (st.result === "skip") {
      return { result: "not run", bits: [], text: "not run", cls: "vm-skip" };
    }
    const m = st.metrics || {};
    const bits = [];
    if (m.startup_s != null) bits.push("up " + num(m.startup_s, "s"));
    if (m.decode_tps != null) bits.push(num(m.decode_tps) + " tok/s");
    if (m.cached_s != null && m.computed_s != null) {
      bits.push(num(m.computed_s, "s") + " → " + num(m.cached_s, "s"));
    }
    if (m.seconds != null && !bits.length) bits.push(num(m.seconds, "s"));
    const passed = st.result === "pass";
    const result = passed ? "pass" : String(st.result || "?").toUpperCase();
    return {
      result: result,
      bits: bits,
      text: result + (bits.length ? " · " + bits.join(", ") : ""),
      cls: passed ? "" : "vm-fail",
    };
  }

  // Eight columns in a text column's width: every cell is a few short
  // lines that do not wrap, so a column reads straight down.
  function lines(parts) {
    return parts.flatMap((p, i) => (i ? [el("br"), p] : [p]));
  }

  function verdict(run) {
    const failed = (run.stages || []).filter(
      (st) => st.result !== "pass" && st.result !== "skip"
    );
    if (failed.length) {
      return "FAILED: " + failed.map((st) => TITLES[st.name] || st.name).join(", ");
    }
    const ran = (run.stages || []).filter((st) => st.result === "pass").length;
    return ran + " of " + (run.stages || []).length + " stages passed";
  }

  function renderRuns(target, runs, choose) {
    const names = ["install"].concat(STAGES);
    const head = el(
      "tr",
      null,
      ...["Run (UTC)", "Build", "Runner"]
        .concat(names.map((n) => TITLES[n]))
        .map((t) => el("th", null, t))
    );
    const body = runs.map(function (r) {
      const link = el(
        "a",
        { href: "?run=" + r.stamp + "#one-run" },
        ...lines(when(r.stamp).split(" "))
      );
      link.addEventListener("click", function (ev) {
        ev.preventDefault();
        choose(r.stamp, true);
      });
      // 10.2.0.20261222+gfx1250.dfd2a97d breaks at the plus and nowhere
      // else, and a runner at each space.
      const build = String(r.build || "?");
      const plus = build.indexOf("+");
      return el(
        "tr",
        null,
        el("td", null, link),
        el(
          "td",
          null,
          el(
            "code",
            null,
            ...lines(plus > 0 ? [build.slice(0, plus), build.slice(plus)] : [build])
          )
        ),
        el(
          "td",
          { title: r.runner_cpu || "" },
          ...lines((r.runner || "–").split(" ").filter(Boolean))
        ),
        ...names.map(function (n) {
          const c = cell(stage(r, n));
          return el(
            "td",
            null,
            ...lines(
              [el("span", { className: c.cls }, c.result)].concat(
                c.bits.map((b) => el("span", { className: "vm-bits" }, b))
              )
            )
          );
        })
      );
    });
    target.replaceChildren(
      el("table", null, el("thead", null, head), el("tbody", null, ...body))
    );
  }

  // The theme's own text and rule colours, resolved to something a
  // canvas takes: its variables are hsla() over another variable.
  function ink() {
    const probe = el("span");
    document.body.append(probe);
    const read = function (name) {
      probe.style.color = "var(" + name + ")";
      return getComputedStyle(probe).color;
    };
    const out = {
      text: read("--md-default-fg-color--light"),
      rule: read("--md-default-fg-color--lightest"),
    };
    probe.remove();
    return out;
  }

  function paint(chart, c) {
    const o = chart.options;
    o.plugins.legend.labels.color = c.text;
    for (const axis of [o.scales.x, o.scales.y]) {
      axis.ticks.color = c.text;
      axis.title.color = c.text;
      axis.grid.color = c.rule;
      axis.border.color = c.rule;
    }
  }

  function renderChart(canvas, runs, key, what, unit) {
    if (typeof Chart === "undefined") return null;
    const value = function (r, name) {
      const v = ((stage(r, name) || {}).metrics || {})[key];
      return typeof v === "number" && v > 0 ? v : null;
    };
    const shown = runs
      .filter((r) => STAGES.some((n) => value(r, n) != null))
      .slice(0, CHARTED)
      .reverse();
    if (shown.length < 2) return null;
    const names = STAGES.filter((n) => shown.some((r) => value(r, n) != null));

    // One stage needs no legend, so the axis says which it is.
    const axis =
      what + (names.length === 1 ? ", " + TITLES[names[0]] : "") + " (" + unit + ")";

    const chart = new Chart(canvas, {
      type: "bar",
      data: {
        // Two lines under each group: the day, and the runner it drew.
        labels: shown.map((r) => [when(r.stamp).slice(0, 10), r.runner || "–"]),
        datasets: names.map(function (n) {
          return {
            label: TITLES[n],
            backgroundColor: COLOURS[n],
            borderRadius: 3,
            maxBarThickness: 26,
            categoryPercentage: 0.75,
            barPercentage: 0.85,
            data: shown.map((r) => value(r, n)),
          };
        }),
      },
      options: {
        responsive: true,
        scales: {
          x: {
            grid: { display: false },
            border: {},
            ticks: {},
            title: { display: false },
          },
          y: {
            beginAtZero: true,
            grid: {},
            border: { display: false },
            ticks: {},
            title: { display: true, text: axis },
          },
        },
        plugins: {
          legend: { display: names.length > 1, labels: { boxWidth: 12 } },
          tooltip: {
            callbacks: {
              title: (items) =>
                when(shown[items[0].dataIndex].stamp) +
                " · " +
                (shown[items[0].dataIndex].runner_cpu || "runner not recorded"),
              label: (c) => c.dataset.label + ": " + num(c.parsed.y) + " " + unit,
            },
          },
        },
      },
    });
    paint(chart, ink());
    chart.update("none");
    return chart;
  }

  function facts(s, stamp, root) {
    const guest = s.guest || {};
    const runner = s.runner || {};
    const run = s.run || {};
    const join = (parts) => parts.filter(Boolean).join(", ");
    const rows = [
      ["Build", s.rocm_torch],
      ["Index", s.index],
      ["Model", s.model],
      ["GPU", guest.gpu],
      ["VRAM", guest.vram_mb != null ? guest.vram_mb + " MiB" : null],
      [
        "Guest",
        join([
          guest.kernel,
          guest.vcpus ? guest.vcpus + " vCPU" : null,
          guest.mem_mb ? guest.mem_mb + " MiB" : null,
        ]),
      ],
      [
        "Packages",
        Object.keys(s.versions || {})
          .sort()
          .map((k) => k + " " + s.versions[k])
          .join(", "),
      ],
      ["qemu-tool", s.qemu_tool],
      ["Runner", join([runner.cpu, runner.cpus ? runner.cpus + " CPUs" : null])],
      ["Commit", run.sha],
    ]
      .filter((row) => row[1])
      .map((row) => el("tr", null, el("th", null, row[0]), el("td", null, String(row[1]))));

    const links = el("p", null);
    if (run.url) links.append(el("a", { href: run.url }, "Workflow run"), " · ");
    links.append(
      el("a", { href: root + "vm/" + stamp + "/" }, "this run's page in the archive")
    );
    return [el("table", null, el("tbody", null, ...rows)), links];
  }

  function checks(st) {
    const c = cell(st);
    const m = st.metrics || {};
    const out = [
      el(
        "h3",
        null,
        TITLES[st.name] || st.name || "?",
        " ",
        el("small", { className: c.cls }, c.text)
      ),
    ];
    const metrics = Object.keys(m)
      .sort()
      .map((k) => k + " " + metric(k, m[k]))
      .join(", ");
    if (metrics) out.push(el("p", { className: "vm-metrics" }, metrics));
    const rows = (st.checks || []).map(function (ch) {
      const result = String(ch.result || "?");
      const cls = result === "pass" ? "" : result === "skip" ? "vm-skip" : "vm-fail";
      return el(
        "tr",
        null,
        el("td", { className: cls }, result),
        el("td", null, String(ch.name || "")),
        el("td", null, String(ch.detail || ""))
      );
    });
    if (rows.length) {
      out.push(
        el(
          "table",
          null,
          el(
            "thead",
            null,
            el(
              "tr",
              null,
              ...["result", "check", "detail"].map((t) => el("th", null, t))
            )
          ),
          el("tbody", null, ...rows)
        )
      );
    }
    return out;
  }

  async function renderRun(target, root, stamp) {
    const s = await get(root + "vm/" + stamp + "/summary.json");
    if (!s || !Array.isArray(s.stages)) {
      note(target, "The summary for " + when(stamp) + " could not be read.");
      return;
    }
    target.replaceChildren(
      ...facts(s, stamp, root),
      ...s.stages.flatMap((st) => checks(st))
    );
  }

  function renderPicker(target, runs, current, choose) {
    const label = el(
      "label",
      { className: "wheel-picker__label", htmlFor: "vm-run-select" },
      "Run"
    );
    const select = el("select", { id: "vm-run-select" });
    for (const r of runs) {
      select.append(
        el(
          "option",
          { value: r.stamp, selected: r.stamp === current },
          [when(r.stamp), r.runner, verdict(r)].filter(Boolean).join(" · ")
        )
      );
    }
    select.addEventListener("change", () => choose(select.value, false));
    target.replaceChildren(label, select);
    target.hidden = false;
  }

  async function init() {
    // Not "vm-runs": the theme gives the page's heading that id.
    const runsEl = document.getElementById("vm-table");
    if (!runsEl) return;
    const stampEl = document.getElementById("vm-generated");
    const pickEl = document.getElementById("vm-run-pick");
    const runEl = document.getElementById("vm-run");
    const emptyEl = document.getElementById("vm-charts-empty");
    const canvases = Object.keys(CHARTS)
      .map((id) => document.getElementById(id))
      .filter(Boolean);

    charts.forEach((c) => c.destroy());
    charts = [];

    const loaded = await load();
    const runs = (loaded && loaded.runs) || [];
    if (!runs.length) {
      note(
        runsEl,
        "No VM runs are published yet. The weekly starts one once the " +
          "wheels are out."
      );
      canvases.forEach((c) => c.parentElement.remove());
      if (runEl) note(runEl, "No run to show.");
      return;
    }

    if (stampEl) {
      const r = runs[0];
      stampEl.textContent =
        runs.length +
        (runs.length === 1 ? " run" : " runs") +
        " published. Newest: " +
        when(r.stamp) +
        " UTC, " +
        (r.runner ? "on " + r.runner + ", " : "") +
        verdict(r) +
        ".";
    }

    // The run shown in full lives in the URL, ?run=<stamp>, so a view
    // can be linked; choosing another redraws that section in place.
    const choose = function (stamp, scroll) {
      const q = new URLSearchParams(window.location.search);
      q.set("run", stamp);
      window.history.replaceState(null, "", "?" + q.toString() + "#one-run");
      if (pickEl) renderPicker(pickEl, runs, stamp, choose);
      if (runEl) renderRun(runEl, loaded.root, stamp);
      const heading = document.getElementById("one-run");
      if (scroll && heading) heading.scrollIntoView();
    };

    renderRuns(runsEl, runs, choose);

    for (const canvas of canvases) {
      const chart = renderChart(canvas, runs, ...CHARTS[canvas.id]);
      if (chart) charts.push(chart);
      else canvas.parentElement.remove();
    }
    if (emptyEl) emptyEl.hidden = charts.length > 0;

    const asked = new URLSearchParams(window.location.search).get("run");
    const current = runs.some((r) => r.stamp === asked) ? asked : runs[0].stamp;
    if (pickEl) renderPicker(pickEl, runs, current, choose);
    if (runEl) renderRun(runEl, loaded.root, current);
  }

  // The palette toggle changes the scheme without a reload, and a
  // canvas does not inherit: repaint the axes and legends when it does.
  new MutationObserver(function () {
    const c = ink();
    charts.forEach(function (chart) {
      paint(chart, c);
      chart.update("none");
    });
  }).observe(document.body, {
    attributes: true,
    attributeFilter: ["data-md-color-scheme"],
  });

  // Material loads pages without a full reload, so DOMContentLoaded
  // alone misses every navigation after the first.
  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(init);
  } else {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
