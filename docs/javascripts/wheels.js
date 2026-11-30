/* The install selector on the wheels page.
 *
 * Reads data/wheels/index.json, which .builders/wheelsite.py writes
 * beside the indexes on every publish, and rewrites the page's first
 * install command for the card, ROCm version, build and installer
 * chosen. The command in the markdown is what a reader without
 * JavaScript, or a site with no index published yet, is left with.
 *
 * Shape of index.json:
 *   { indexes: [{ arch, rocm, path, alias, latest, builds[],
 *                 metapackages[], metapackage, python, versions{} }] }
 * builds and metapackages are parallel and oldest first.
 *
 * WHY THREE INSTALLERS AND NOT ONE COMMAND. pip and uv read the same
 * two flags in opposite orders. uv gives --extra-index-url priority
 * over --index-url and takes a name from the first index that has it,
 * so the pip command sends uv to PyPI for amd-aiter and it reports the
 * set unsatisfiable. A project file needs a third thing again: uv
 * locks for every platform unless told these wheels are Linux x86-64.
 */

(function () {
  "use strict";

  const SITE = "https://sbates130272.github.io/rocm-bake";
  const PYPI = "https://pypi.org/simple";
  const META = "rocm-torch";

  const CANDIDATES = [
    "../data/wheels/index.json",
    "data/wheels/index.json",
    "/rocm-bake/data/wheels/index.json",
    "/data/wheels/index.json",
  ];

  // What a person calls the card. An arch missing from here is still
  // offered, under its own name.
  const CARDS = {
    gfx950: "Instinct MI350X / MI355X",
    gfx1201: "Radeon RX 9070 / 9070 XT",
    gfx1151: "Radeon 8060S (Strix Halo)",
    gfx1250: "MI450-class",
  };

  const INSTALLERS = [
    ["pip", "pip"],
    ["uv", "uv pip"],
    ["pyproject", "pyproject.toml (uv)"],
  ];

  function vkey(s) {
    return (String(s || "").match(/\d+/g) || []).map(Number);
  }

  function cmp(a, b) {
    const x = vkey(a), y = vkey(b);
    for (let i = 0; i < Math.max(x.length, y.length); i++) {
      const d = (x[i] || 0) - (y[i] || 0);
      if (d) return d;
    }
    return 0;
  }

  function rocmDir(index) {
    return index.path.split("/")[0];
  }

  async function load() {
    for (const url of CANDIDATES) {
      try {
        const res = await fetch(url, { cache: "no-store" });
        if (res.ok) return await res.json();
      } catch (e) {
        /* try the next candidate */
      }
    }
    return null;
  }

  function remember(key, value) {
    try {
      window.localStorage.setItem("rocm-bake.wheels." + key, value);
    } catch (e) {
      /* private mode: the choice just does not persist */
    }
  }

  function recall(key) {
    try {
      return window.localStorage.getItem("rocm-bake.wheels." + key);
    } catch (e) {
      return null;
    }
  }

  function command(state, index) {
    const pinned = state.build !== "";
    // The bare <arch>/ path follows the newest ROCm, so it is only
    // right for an install that wants to follow it. A named ROCm or a
    // named build gets the path that will still hold it next year.
    const path = !pinned && state.rocm === "" && index.alias
      ? index.alias : index.path;
    const url = SITE + "/data/wheels/" + path;
    let spec = META + "[device-" + index.arch + "]";
    if (pinned) {
      const at = index.builds.indexOf(state.build);
      spec += "==" + String(index.metapackages[at]).split("+")[0];
    }
    if (state.installer === "uv") {
      return [
        "uv pip install \\",
        "  --default-index " + PYPI + " \\",
        "  --index " + url + " \\",
        '  "' + spec + '"',
      ].join("\n");
    }
    if (state.installer === "pyproject") {
      return [
        "[project]",
        'requires-python = ">=' + (index.python || "3.14") + '"',
        'dependencies = ["' + spec + '"]',
        "",
        "[tool.uv]",
        "environments = [",
        "  \"sys_platform == 'linux' and platform_machine == 'x86_64'\",",
        "]",
        "",
        "[[tool.uv.index]]",
        'name = "rocm-bake"',
        'url = "' + url + '"',
      ].join("\n");
    }
    return [
      "pip install \\",
      "  --index-url " + url + " \\",
      "  --extra-index-url " + PYPI + " \\",
      '  "' + spec + '"',
    ].join("\n");
  }

  function group(label, node) {
    const wrap = document.createElement("div");
    wrap.className = "wheel-picker__group";
    const name = document.createElement("span");
    name.className = "wheel-picker__label";
    name.textContent = label;
    wrap.append(name, node);
    return wrap;
  }

  function buttons(options, current, onPick) {
    const row = document.createElement("div");
    row.className = "wheel-picker__buttons";
    row.setAttribute("role", "radiogroup");
    for (const [value, text] of options) {
      const b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "radio");
      b.setAttribute("aria-checked", String(value === current));
      b.textContent = text;
      b.addEventListener("click", () => onPick(value));
      row.append(b);
    }
    return row;
  }

  function select(options, current, onPick) {
    const s = document.createElement("select");
    for (const [value, text] of options) {
      const o = document.createElement("option");
      o.value = value;
      o.textContent = text;
      o.selected = value === current;
      s.append(o);
    }
    s.addEventListener("change", () => onPick(s.value));
    return s;
  }

  function render(root, code, byArch, state) {
    const arches = Object.keys(byArch);
    if (!byArch[state.arch]) state.arch = arches[0];
    const indexes = byArch[state.arch];              // newest ROCm first
    let index = indexes.find((i) => rocmDir(i) === state.rocm);
    if (!index) {
      state.rocm = "";
      index = indexes[0];
    }
    if (!index.builds.includes(state.build)) state.build = "";

    const again = (key) => (value) => {
      state[key] = value;
      if (key === "arch" || key === "installer") remember(key, value);
      render(root, code, byArch, state);
    };

    const newest = indexes[0];
    const rocms = [["", "newest (now " + newest.rocm + ")"]].concat(
      indexes.map((i) => [rocmDir(i), i.rocm]));
    const builds = [["", "newest (now " +
                     index.builds[index.builds.length - 1] + ")"]].concat(
      index.builds.slice().reverse().map((b) => [b, b]));

    root.replaceChildren(
      group("Card", select(
        arches.map((a) => [a, CARDS[a] ? a + " · " + CARDS[a] : a]),
        state.arch, again("arch"))),
      group("ROCm", select(rocms, state.rocm, again("rocm"))),
      group("Build", select(builds, state.build, again("build"))),
      group("Installer", buttons(INSTALLERS, state.installer,
                                 again("installer"))));

    code.textContent = command(state, index);

    const needs = document.getElementById("wheel-picker-needs");
    if (needs) {
      needs.textContent =
        "Needs ROCm " + index.rocm.split(".").slice(0, 2).join(".") +
        " already on the host, and Python " + (index.python || "3.14") +
        ".";
    }

    const list = document.getElementById("wheel-picker-versions");
    if (list && index.versions) {
      const at = state.build === ""
        ? index.builds.length - 1 : index.builds.indexOf(state.build);
      const isNewest = at === index.builds.length - 1;
      const rows = Object.keys(index.versions).sort().map((p) =>
        "<tr><td><code>" + p + "</code></td><td><code>" +
        index.versions[p] + "</code></td></tr>").join("");
      list.innerHTML =
        "<details><summary>What " +
        (isNewest ? "this installs" : "the newest build installs") +
        "</summary><table><thead><tr><th>project</th>" +
        "<th>version</th></tr></thead><tbody>" + rows +
        "</tbody></table>" +
        (isNewest ? "" :
          "<p>An older build may pin older versions than these; its " +
          "release page lists its own.</p>") +
        "</details>";
    }
    root.hidden = false;
  }

  async function init() {
    const root = document.getElementById("wheel-picker");
    if (!root || root.dataset.ready) return;
    root.dataset.ready = "1";
    const block = document.getElementById("wheel-picker-command");
    const code = block && block.querySelector("pre code");
    if (!code) return;

    const data = await load();
    const found = ((data && data.indexes) || []).filter(
      (i) => /^gfx/.test(i.arch) && i.builds && i.builds.length &&
             i.metapackages);
    if (!found.length) return;

    const byArch = {};
    for (const i of found) (byArch[i.arch] = byArch[i.arch] || []).push(i);
    for (const a of Object.keys(byArch)) {
      byArch[a].sort((x, y) => cmp(y.rocm, x.rocm));
    }

    const installer = recall("installer");
    render(root, code, byArch, {
      arch: recall("arch") || "gfx950",
      rocm: "",
      build: "",
      installer: INSTALLERS.some((i) => i[0] === installer)
        ? installer : "pip",
    });
  }

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(init);
  } else {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
