"use strict";
const $ = id => document.getElementById(id);
const show = text => { $("status").textContent = text; };
let sessions = [];
function valid(url) {
  try { return ["http:", "https:"].includes(new URL(url).protocol); }
  catch { return false; }
}
async function refresh() {
  const data = await chrome.storage.local.get("sessions");
  sessions = Array.isArray(data.sessions) ? data.sessions : [];
  $("sessions").replaceChildren();
  for (const session of sessions) {
    const option = document.createElement("option");
    option.value = session.id;
    option.textContent = new Date(session.time).toLocaleString() + " — " + session.urls.length + " tabs";
    $("sessions").append(option);
  }
  for (const id of ["preview", "restore", "remove"]) $(id).disabled = !sessions.length;
}
const selected = () => sessions.find(s => s.id === $("sessions").value);
async function persist(next) {
  await chrome.storage.local.set({sessions: next});
  await refresh();
}
function action(id, fn) {
  $(id).addEventListener("click", async () => {
    try { await fn(); } catch (error) { show(String(error.message || error)); }
  });
}
action("save", async () => {
  const tabs = await chrome.tabs.query({currentWindow: true});
  const urls = tabs.filter(t => !t.incognito && valid(t.url)).map(t => t.url);
  if (!urls.length) { show("No eligible tabs."); return; }
  await persist([{id: crypto.randomUUID(), time: Date.now(), urls}, ...sessions]);
  show("Saved " + urls.length + " tabs.");
});
action("preview", async () => {
  const session = selected();
  if (session) show(session.urls.join("\n"));
});
action("restore", async () => {
  const session = selected();
  if (!session) return;
  const urls = session.urls.filter(valid);
  if (!urls.length) throw Error("No eligible URLs");
  await chrome.windows.create({url: urls});
  show("Opened session without closing any current tabs.");
});
action("remove", async () => {
  const session = selected();
  if (!session || !confirm("Delete this saved session?")) return;
  await persist(sessions.filter(s => s.id !== session.id));
  show("Deleted checkpoint.");
});
refresh().catch(error => show(String(error)));
