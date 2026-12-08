// Smoke test for the built page. Setup once: npm install   Run: node tests/smoke_test.js [--sample]
const { JSDOM } = require("jsdom");
const fs = require("fs"), path = require("path"), assert = require("assert");
const read = p => fs.readFileSync(path.join(__dirname, "..", p), "utf8");
const sample = process.argv.includes("--sample");
const html = read(sample ? "dist/sample.html" : "dist/index.html");
const data = JSON.parse(read(sample ? "data/sample/out/gold/data.json" : "data/gold/data.json"));
const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true, url: "file:///index.html" });
const w = dom.window, d = w.document, errors = [];
w.addEventListener("error", e => errors.push(e.message));
const $ = s => d.querySelector(s), $$ = s => [...d.querySelectorAll(s)];
const typeQ = v => { const q = $("#q"); q.value = v; q.dispatchEvent(new w.Event("input")); return $("#sug").hidden ? [] : $$("#sug li").map(l => l.textContent); };
const pick = re => $$("#sug li").find(l => re.test(l.textContent)).dispatchEvent(new w.MouseEvent("mousedown", { bubbles: true, cancelable: true }));
const click = el => el.dispatchEvent(new w.MouseEvent("click", { bubbles: true }));
const roads = data.works.filter(x => x[4] === 0).length.toLocaleString("en-IN");
const shows = n => new RegExp("Showing " + n + " awarded works").test($("#summary").textContent);

setTimeout(() => {
  assert.deepStrictEqual(errors, [], "page threw errors on load");
  assert(shows(roads), "default view should show every road work (" + roads + ")");
  assert(!/NaN|undefined/.test($("#summary").textContent + $("#p-roads").textContent), "no broken values");
  // the made-up sample is too small for the checks below, which expect statewide data
  if (sample) {
    ["works", "cons", "trends"].forEach(t => { $("#t-" + t).click(); assert(!/NaN|undefined/.test($("#p-" + t).innerHTML), t + " tab"); });
    click($('.views [data-view="dash"]'));
    assert(!/NaN|undefined/.test($("#p-dash").innerHTML), "dashboard");
    assert.deepStrictEqual(errors, [], "page threw errors");
    console.log("smoke test passed (sample)");
    process.exit(0);
  }
  const shaded = () => $$("#map path[data-dist]").filter(p => /var\(--s[1-5]\)/.test(p.getAttribute("style") || ""));
  assert(shaded().length >= 26, "state view should shade the districts");
  assert.strictEqual($$("#dyn circle").length, 0, "state view should have no dots");
  assert($$("#p-roads .road").length > 0, "roads list should not be empty");

  // a district dot selects the district and shows its places
  click(shaded()[0]);
  assert(/District: /.test($("#chips").textContent), "district chip should appear");
  const dots = () => $$("#dyn circle[data-p]").length;
  assert(dots() > 10, "district view should show place dots");
  assert.strictEqual(shaded().length, 0, "shading should clear when zoomed in");
  assert(/hidden/.test($("#hidden-note").textContent), "smaller places should be held back until zoomed");
  assert($$("#dyn [data-zoom]").length > 0, "held-back places should be counted in badges");
  assert(dots() <= 60, "district view should not be crowded with dots (" + dots() + ")");
  $("#reset").click();

  // typo-tolerant suggestions
  assert(/^Anakapalli/.test(typeQ("Anak")[0]), "'Anak' should suggest Anakapalli first");
  assert(typeQ("Anap").some(s => /^Anakapalli/.test(s)), "'Anap' should still offer Anakapalli");
  assert(typeQ("anakpalli").some(s => /^Anakapalli/.test(s)), "typo 'anakpalli' should offer Anakapalli");
  assert(typeQ("vakda").some(s => /^Vakada/.test(s)), "'vakda' should suggest a Vakada contractor");

  // selecting a place filters the list and draws dotted legs
  typeQ("Anakapalli"); pick(/^Anakapalliplace/);
  assert(/Place: Anakapalli/.test($("#chips").textContent), "place chip should appear");
  assert($$("#dyn path[stroke-dasharray]").length > 0, "dotted legs should be drawn for a selected place");

  // selecting a road switches to Works and shows rows
  $("#mapinfo button").click();
  assert($$("#p-works tr.row").length > 0, "works table should have rows");
  $("#p-works tr.row td").click();
  assert(/Tender number/.test($("#p-works").textContent), "row should open its detail");

  // every tab renders, with all works included
  $("#reset").click();
  $("#ty").value = "all"; $("#ty").dispatchEvent(new w.Event("change"));
  ["works", "cons", "trends"].forEach(t => {
    $("#t-" + t).click();
    assert($("#p-" + t).textContent.length > 100, t + " tab should render");
    assert(!/NaN|undefined/.test($("#p-" + t).innerHTML), t + " tab has broken values");
  });

  // full screen map toggles, and Escape leaves it
  $("#reset").click();
  $("#full").click();
  assert($("#mapbox").classList.contains("full"), "map should go full screen");
  d.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  assert(!$("#mapbox").classList.contains("full"), "Escape should leave full screen");

  // dashboard: one row per district, totals agree with the data, year and district filters work
  click($('.views [data-view="dash"]'));
  const dist = () => $$("#p-dash .dash > section")[0].querySelectorAll("tbody tr");
  assert.strictEqual(dist().length, 26, "dashboard should list every district");
  assert($(".grid").hidden && !$("#dashview").hidden, "dashboard should replace the map and lists");
  assert(!$(".tabs [data-tab=\"dash\"]"), "dashboard should not be one of the list tabs");
  click($('#p-dash .years button[data-year="2019"]'));
  const n2019 = data.works.filter(x => x[4] === 0 && x[2].startsWith("2019")).length.toLocaleString("en-IN");
  assert.strictEqual($("#p-dash .tile b").textContent, n2019, "year button should filter the dashboard");
  const first = dist()[0].querySelector("[data-dd]"), name = first.textContent, id = +first.dataset.dd;
  click(first);
  const nd = data.works.filter(x => x[4] === 0 && x[2].startsWith("2019") && x[12] === id).length.toLocaleString("en-IN");
  assert.strictEqual($("#p-dash .tile b").textContent, nd, "district row should filter the dashboard");
  assert($("#chips").textContent.includes(name));
  click($('#p-dash [data-heat="v"]'));
  click($("#p-dash [data-tender]"));
  assert.strictEqual($$("#p-works tr.row").length >= 1, true, "a large work should open in Works");
  assert(!$(".grid").hidden && $("#dashview").hidden, "leaving the dashboard should bring the map back");

  // Telugu: interface switches, every view renders without broken values, and English comes back
  click($('.lang [data-lang="te"]'));
  assert.strictEqual(d.documentElement.lang, "te");
  assert(/ఎవరు నిర్మించారు/.test($("h1").textContent), "heading should be in Telugu");
  assert(/కేటాయించిన పనులు/.test($("#summary").textContent), "summary should be in Telugu");
  assert($("#yrs").textContent.length > 0 && $("#stamp").textContent.length > 0, "dates should survive the switch");
  assert(/విశాఖపట్నం/.test($("#dist").textContent), "district names should be in Telugu");
  ["roads", "works", "cons", "trends"].forEach(t => {
    $("#t-" + t).click();
    assert(!/NaN|undefined/.test($("#p-" + t).innerHTML), t + " tab has broken values in Telugu");
  });
  click($('.views [data-view="dash"]'));
  assert(/జిల్లాల వారీగా/.test($("#p-dash").textContent), "dashboard should be in Telugu");
  assert(!/NaN|undefined/.test($("#p-dash").innerHTML), "dashboard has broken values in Telugu");
  assert(typeQ("విశాఖ").some(s => /విశాఖపట్నం/.test(s)), "Telugu district name should be searchable");
  typeQ("");
  click($('.views [data-view="explore"]'));
  click($('.lang [data-lang="en"]'));
  assert(/Who built/.test($("h1").textContent), "English should come back");
  assert(/Showing/.test($("#summary").textContent), "summary should be English again");

  // the map's clear button removes every filter, including type of work
  $("#dist").value = "3"; $("#dist").dispatchEvent(new w.Event("change"));
  click($("#mapreset"));
  assert(shows(data.works.length.toLocaleString("en-IN")), "clear all should show every awarded work");
  assert.strictEqual($("#chips").textContent, "", "clear all should clear chips");

  // reset returns to the default view
  $("#reset").click();
  assert(shows(roads), "reset should show every road work again");
  assert.strictEqual($("#chips").textContent, "", "reset should clear chips");
  assert.deepStrictEqual(errors, [], "page threw errors");
  console.log("smoke test passed");
  process.exit(0);
}, 300);
