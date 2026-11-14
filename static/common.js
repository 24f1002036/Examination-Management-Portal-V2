async function api(url, method = "GET", body) {
  const r = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { alert(data.error || "Something went wrong"); throw new Error(data.error); }
  return data;
}
async function logout() { await api("/api/logout", "POST"); location = "/"; }
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
