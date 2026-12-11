"use strict";
const byId = id => document.getElementById(id);
const value = id => byId(id).value;
const operations = [...document.querySelectorAll("[data-op]")];
let samples = [], latest = null;

function node(tag, text, parent) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (parent) parent.append(item);
  return item;
}

async function request(name, data = {}) {
  const response = await fetch("/api/" + name, {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(data)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "The request failed.");
  return result;
}

function table(parent, columns, rows) {
  const area = node("div", undefined, parent);
  area.className = "scroll";
  area.tabIndex = 0;
  area.setAttribute("aria-label", "Result table");
  const grid = node("table", undefined, area);
  const head = node("tr", undefined, node("thead", undefined, grid));
  columns.forEach(title => { node("th", title, head).scope = "col"; });
  const body = node("tbody", undefined, grid);
  for (const row of rows.slice(0, 300)) {
    const line = node("tr", undefined, body);
    row.forEach(cell => node("td", cell ?? "—", line));
  }
  if (rows.length > 300) node("p", "Showing 300 rows. Export JSON for the full result.", parent);
}

function details(parent, title, data) {
  if (data === undefined) return;
  const item = node("details", undefined, parent);
  node("summary", title, item);
  item.addEventListener("toggle", () => {
    if (item.open && item.children.length === 1) {
      if (Array.isArray(data) && data.length && data.every(row => row && typeof row === "object" && !Array.isArray(row))) {
        const keys = [...new Set(data.slice(0, 300).flatMap(Object.keys))];
        table(item, keys.map(key => key.replaceAll("_"," ")), data.slice(0,301).map(row => keys.map(key => typeof row[key] === "object" ? JSON.stringify(row[key]) : row[key])));
      } else node("pre", typeof data === "string" ? data : JSON.stringify(data, null, 2), item);
    }
  });
}

function render(result, op) {
  const output = byId("results");
  if (result.diagnostics?.length || result.diagnostic) {
    const diagnostics = result.diagnostics || [result.diagnostic];
    table(output, ["Stage","Line","Column","Message"], diagnostics.map(d => [d.stage,d.line,d.column,d.message]));
  }
  if (result.cases) {
    const stats = node("div", undefined, output);
    stats.className = "stats";
    for (const status of ["CONFORMING","INCOMPLETE","NON_CONFORMING"]) {
      node("strong", result.cases.filter(item => item.classification === status).length + " " + status.toLowerCase().replace("_","-"), stats);
    }
    table(output, ["Case","Classification","Final state","Reason","Permitted events"], result.cases.map(c => [c.case_id,c.classification,c.final_state,c.reason,c.violation?.permitted_events.join(", ")]));
    for (const c of result.cases.slice(0, 30)) details(output, "Trace for " + c.case_id, c.trace);
  }
  if (result.rows) table(output, ["Operation","Input size","States","Median (ms)","Peak Python bytes"], result.rows.map(r => [r.algorithm,r.size,r.states,r.median_ms.toFixed(4),r.peak_python_bytes]));
  if (result.result && typeof result.result === "string") node("h3", result.result, output);
  if (typeof result.accepted === "boolean") node("h3", result.accepted ? "Syntax accepted" : "Syntax rejected", output);
  if (typeof result.simulation?.accepted === "boolean") node("p", result.simulation.accepted ? "Input word accepted." : "Input word rejected.", output);
  if (typeof result.result?.accepted === "boolean") node("h3", result.result.accepted ? "Reduced log conforms" : "Reduced log does not conform", output);
  if (typeof result.equivalence?.equivalent === "boolean") node("h3", result.equivalence.equivalent ? "Languages are equivalent" : "Languages differ", output);
  if (typeof result.satisfiable === "boolean") node("h3", result.satisfiable ? "Satisfiable · clique found" : "Unsatisfiable · no clique of target size", output);
  if (op === "compile" && result.ok) node("h3", "Valid specification · " + result.model.name, output);
  for (const key of ["model","analysis","tokens","ast","trace","parse_tree","leftmost_derivation","rightmost_derivation","grammar","original","epsilon_removed","unit_removed","simplified","cnf","gnf","nfa","epsilon_free","closures","subsets","dfa","minimized","partitions","equivalence","simulation","source","result","nodes","edges","clique","environment","protocol"]) {
    details(output,key.replaceAll("_"," ").replace(/^./, c => c.toUpperCase()),result[key]);
  }
}

async function run(op) {
  operations.forEach(button => button.disabled = true);
  byId("results").replaceChildren();
  byId("download").hidden = true;
  byId("status").textContent = "Working…";
  latest = null;
  try {
    const args = {source:value("source"),log:value("log"),format:value("format"),pattern:value("pattern"),
      word:value("word"),events:value("events"),max_steps:value("steps")};
    if (op === "sat") Object.assign(args,{kind:"sat",clauses:JSON.parse(value("clauses"))});
    latest = await request(op === "sat" ? "reduction" : op,args);
    render(latest, op);
    byId("status").textContent = latest.ok === false || latest.accepted === false ? "Input rejected. Review the diagnostics below." : "Operation complete.";
    byId("download").hidden = false;
  } catch (error) {
    byId("status").textContent = error.message;
  } finally {
    operations.forEach(button => button.disabled = false);
  }
}

function loadExample() {
  const example = samples[Number(value("examples"))];
  if (!example) return;
  byId("source").value = example.source;
  byId("log").value = example.log;
  byId("format").value = "text";
  byId("events").value = example.log.split("\n")[0].split(":")[1].trim();
}

byId("examples").addEventListener("change", loadExample);
byId("solid").addEventListener("change", event => document.documentElement.classList.toggle("opaque",event.target.checked));
operations.forEach(button => button.addEventListener("click", () => run(button.dataset.op)));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => {
  for (const other of document.querySelectorAll("[data-view]")) {
    const active = other === button;
    other.setAttribute("aria-pressed",active);
    byId(other.dataset.view).hidden = !active;
  }
}));
byId("download").addEventListener("click", () => {
  if (!latest) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}));
  const link = node("a");
  link.href = url;
  link.download = "bpsl-result.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
});
request("examples").then(result => {
  samples = result.examples;
  byId("examples").replaceChildren();
  samples.forEach((sample,index) => { node("option",sample.name,byId("examples")).value = index; });
  if (!value("source") && !value("log")) loadExample();
}).catch(error => {
  byId("examples").replaceChildren(node("option","Examples unavailable"));
  byId("status").textContent = error.message;
});
