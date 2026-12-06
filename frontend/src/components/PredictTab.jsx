import { useEffect, useState } from "react";
import { api, fmtOdds, pct } from "../api.js";

const MARKETS = {
  moneyline: { label: "Moneyline (who wins)", side: true, line: false, dir: null },
  total_runs: { label: "Total runs (both teams)", side: false, line: true, dir: "ou", defaultLine: "8.5" },
  team_runs: { label: "Team runs", side: true, line: true, dir: "ou" },
  team_hits: { label: "Team hits", side: true, line: true, dir: "ou" },
  team_errors: { label: "Team errors", side: true, line: true, dir: "ou" },
  extra_innings: { label: "Extra innings", side: false, line: false, dir: "yn" },
};

const EMPTY = {
  home: "", away: "", market: "moneyline", side: "home", line: "", direction: "",
  odds: "", seasons: "3", recent: "",
};

const REC = {
  favorable: ["Favorable bet", "ok"],
  unfavorable: ["Unfavorable bet", "bad"],
  approximately_fair: ["Approximately fair", ""],
  no_action: ["No action", ""],
};

export default function PredictTab({ teams, initial }) {
  const [form, setForm] = useState(EMPTY);
  const [bets, setBets] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.bets().then(setBets).catch(() => {});
  }, []);

  // Prefill the matchup when arriving from the Games tab
  useEffect(() => {
    if (initial) {
      setForm((f) => ({ ...f, home: String(initial.home), away: String(initial.away) }));
      setResult(null);
    }
  }, [initial]);

  const m = MARKETS[form.market];
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const setMarket = (e) => {
    const market = e.target.value;
    setForm({ ...form, market, direction: "", line: MARKETS[market].defaultLine ?? "" });
    setResult(null);
  };
  const teamName = (id) => teams.find((t) => t.team_id === id)?.team_name ?? `Team ${id}`;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.home || !form.away) return setError("Pick both a home and an away team.");
    if (form.home === form.away) return setError("Home and away team must be different.");
    if (m.line && form.market !== "total_runs" && form.line === "")
      return setError("Enter a line for this market (e.g. 3.5).");
    if (form.odds !== "" && !form.direction && m.dir)
      return setError("Pick an outcome to compare against the sportsbook odds.");

    const body = {
      home_team_id: Number(form.home),
      away_team_id: Number(form.away),
      market: form.market,
      side: form.side,
      seasons: Number(form.seasons),
      line: m.line && form.line !== "" ? Number(form.line) : null,
      direction: m.dir ? form.direction || null : null,
      sportsbook_odds: form.odds !== "" ? Number(form.odds) : null,
      recent_games: form.recent !== "" ? Number(form.recent) : null,
    };
    setBusy(true);
    try {
      setResult(await api.predict(body));
    } catch (err) {
      setResult(null);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const teamSelect = (key, label) => (
    <label>
      {label}
      <select value={form[key]} onChange={set(key)}>
        <option value="">Select team…</option>
        {teams.map((t) => (
          <option key={t.team_id} value={t.team_id}>{t.team_name}</option>
        ))}
      </select>
    </label>
  );

  return (
    <div className="grid-2">
      <section className="card">
        <div className="card-head"><h2>Bet to evaluate</h2></div>
        <form onSubmit={submit} className="form">
          {teamSelect("away", "Away team")}
          {teamSelect("home", "Home team")}

          <label>
            Market
            <select value={form.market} onChange={setMarket}>
              {Object.entries(MARKETS).map(([k, v]) => (
                <option key={k} value={k}>{v.label}</option>
              ))}
            </select>
          </label>

          {m.side && (
            <label>
              {form.market === "moneyline" ? "Team you’re backing" : "Which team"}
              <select value={form.side} onChange={set("side")}>
                <option value="home">Home{form.home ? ` — ${teamName(Number(form.home))}` : ""}</option>
                <option value="away">Away{form.away ? ` — ${teamName(Number(form.away))}` : ""}</option>
              </select>
            </label>
          )}

          {m.line && (
            <label>
              Line {form.market === "total_runs" && <span className="muted">(defaults to 8.5)</span>}
              <input type="number" step="0.5" min="0" value={form.line} onChange={set("line")} placeholder="e.g. 3.5" />
            </label>
          )}

          {m.dir && (
            <label>
              Outcome
              <select value={form.direction} onChange={set("direction")}>
                <option value="">{form.odds !== "" ? "Select…" : "Show both"}</option>
                {m.dir === "ou" ? (
                  <>
                    <option value="over">Over</option>
                    <option value="under">Under</option>
                  </>
                ) : (
                  <>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                  </>
                )}
              </select>
            </label>
          )}

          <label>
            Sportsbook odds <span className="muted">(optional)</span>
            <input type="number" value={form.odds} onChange={set("odds")} placeholder="-110 or +130" />
            {bets.length > 0 && (
              <select value="" onChange={(e) => e.target.value && setForm({ ...form, odds: e.target.value })}>
                <option value="">…or use a saved bet</option>
                {bets.map((b) => (
                  <option key={b.id} value={b.odds}>{b.sportsbook} {fmtOdds(b.odds)}</option>
                ))}
              </select>
            )}
          </label>

          <div className="row">
            <label>
              Seasons of history
              <select value={form.seasons} onChange={set("seasons")}>
                <option value="1">1</option>
                <option value="2">2</option>
                <option value="3">3</option>
              </select>
            </label>
            <label>
              Recent games <span className="muted">(optional)</span>
              <input type="number" min="1" max="1000" value={form.recent} onChange={set("recent")} placeholder="all" />
            </label>
          </div>

          {error && <div className="banner error">{error}</div>}
          <button className="primary" disabled={busy}>{busy ? "Predicting…" : "Run prediction"}</button>
        </form>
      </section>

      <section className="card">
        <div className="card-head">
          <h2>Prediction</h2>
          {result && (
            <span className="muted">
              {result.home_games} home · {result.away_games} away games sampled
            </span>
          )}
        </div>
        {!result ? (
          <p className="empty">Choose a matchup and market to see probabilities, fair odds and whether a bet has value.</p>
        ) : (
          <Result r={result} teamName={teamName} />
        )}
      </section>
    </div>
  );
}

function Result({ r, teamName }) {
  const label = (key) => {
    if (r.market === "moneyline") return `${teamName(key === "home" ? r.home_team_id : r.away_team_id)} (${key})`;
    return key[0].toUpperCase() + key.slice(1);
  };
  const entries = Object.entries(r.outcomes);
  const c = r.comparison;
  const [recText, recClass] = c ? REC[c.recommendation] ?? [c.recommendation, ""] : [];

  return (
    <div className="result">
      <p className="headline">
        {MARKETS[r.market].label}
        {r.line != null && <> · line <strong>{r.line}</strong></>}
        {r.market !== "moneyline" && r.market !== "total_runs" && r.market !== "extra_innings" && (
          <> · <strong>{teamName(r.side === "home" ? r.home_team_id : r.away_team_id)}</strong></>
        )}
      </p>

      <div className="outcomes">
        {entries.map(([key, o]) => (
          <div key={key} className={`outcome ${r.selection === key ? "selected" : ""}`}>
            <div className="outcome-top">
              <strong>{label(key)}</strong>
              <span>{pct(o.probability)}</span>
            </div>
            <div className="meter"><div style={{ width: `${o.probability * 100}%` }} /></div>
            <div className="muted">
              Fair odds {o.fair_odds_display ?? "n/a"}
              {r.selection === key && " · your pick"}
            </div>
          </div>
        ))}
      </div>

      <dl className="facts">
        <dt>Method</dt>
        <dd>{r.method === "poisson" ? "Poisson model" : "Historical frequency"}</dd>
        {r.lambda != null && (<><dt>Expected {r.market.replace("_", " ")}</dt><dd>{r.lambda.toFixed(2)}</dd></>)}
        {r.lambda_home != null && r.market !== "total_runs" && (
          <>
            <dt>Expected home / away</dt>
            <dd>{r.lambda_home.toFixed(2)} / {r.lambda_away.toFixed(2)}</dd>
          </>
        )}
        {r.push_probability > 0 && (<><dt>Push probability</dt><dd>{pct(r.push_probability)}</dd></>)}
        {r.sample_games != null && (<><dt>Games sampled</dt><dd>{r.sample_games}</dd></>)}
      </dl>

      {c && (
        <div className="side comparison">
          <div className="card-head">
            <h3>Vs. sportsbook {c.sportsbook_odds_display}</h3>
            <span className={`pill ${recClass}`}>{recText}</span>
          </div>
          <dl>
            <dt>Model win probability</dt><dd>{c.model_probability != null ? pct(c.model_probability) : "n/a"}</dd>
            <dt>Break-even probability</dt><dd>{pct(c.break_even_probability)}</dd>
            <dt>Edge</dt>
            <dd className={c.edge_percentage_points >= 0 ? "pos" : "neg"}>
              {c.edge_percentage_points != null
                ? `${c.edge_percentage_points >= 0 ? "+" : ""}${c.edge_percentage_points.toFixed(2)} pts`
                : "n/a"}
            </dd>
            <dt>Fair odds</dt><dd>{c.fair_odds_display ?? "n/a"}</dd>
            <dt>Expected profit per $100</dt>
            <dd className={c.expected_profit_per_100 >= 0 ? "pos" : "neg"}>
              {c.expected_profit_per_100 >= 0 ? "+" : "−"}${Math.abs(c.expected_profit_per_100).toFixed(2)}
            </dd>
          </dl>
        </div>
      )}
    </div>
  );
}
