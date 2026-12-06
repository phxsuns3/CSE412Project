const BASE = import.meta.env.VITE_API_URL ?? "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail))
        message = body.detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
    } catch {
      /* ignore */
    }
    throw new Error(message);
  }
  return res.json();
}

const qs = (params) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== "" && v != null && p.set(k, v));
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const api = {
  teams: () => request("/teams"),
  seasons: () => request("/seasons"),
  games: (params) => request(`/games${qs(params)}`),
  standings: (season) => request(`/standings?season=${season}`),
  bets: () => request("/bets"),
  createBet: (bet) => request("/bets", { method: "POST", body: JSON.stringify(bet) }),
  updateBet: (id, bet) => request(`/bets/${id}`, { method: "PUT", body: JSON.stringify(bet) }),
  deleteBet: (id) => request(`/bets/${id}`, { method: "DELETE" }),
  predict: (body) => request("/predict", { method: "POST", body: JSON.stringify(body) }),
};

export const fmtOdds = (o) => (o > 0 ? `+${o}` : `${o}`);
export const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
export const impliedProb = (o) => (o > 0 ? 100 / (o + 100) : -o / (-o + 100));
