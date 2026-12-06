import { useEffect, useState } from "react";
import { api, fmtOdds, pct } from "../api.js";

export default function PredictTab({ teams, seasons, initial }) {
  const [form, setForm] = useState({ home: "", away: "", season: "", homeOdds: "", awayOdds: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Prefill when arriving from the Games tab
  useEffect(() => {
    if (initial) {
      setForm((f) => ({ ...f, home: String(initial.home), away: String(initial.away), season: String(initial.season) }));
      setResult(null);
    }
  }, [initial]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.home || !form.away) return setError("Pick both a home and an away team.");
    if (form.home === form.away) return setError("Home and away team must be different.");
    setBusy(true);
    try {
      setResult(
        await api.predict({
          home_team_id: Number(form.home),
          away_team_id: Number(form.away),
          season: form.season ? Number(form.season) : null,
          home_odds: form.homeOdds !== "" ? Number(form.homeOdds) : null,
          away_odds: form.awayOdds !== "" ? Number(form.awayOdds) : null,
        })
      );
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
          <option key={t.team_id} value={t.team_id}>
            {t.team_name}
          </option>
        ))}
      </select>
    </label>
  );

  return (
    <div className="grid-2">
      <section className="card">
        <div className="card-head">
          <h2>Matchup</h2>
        </div>
        <form onSubmit={submit} className="form">
          {teamSelect("away", "Away team")}
          {teamSelect("home", "Home team")}
          <label>
            Stats season
            <select value={form.season} onChange={set("season")}>
              <option value="">Latest available</option>
              {seasons.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <div className="row">
            <label>
              Away odds <span className="muted">(optional)</span>
              <input type="number" value={form.awayOdds} onChange={set("awayOdds")} placeholder="+130" />
            </label>
            <label>
              Home odds <span className="muted">(optional)</span>
              <input type="number" value={form.homeOdds} onChange={set("homeOdds")} placeholder="-150" />
            </label>
          </div>
          {error && <div className="banner error">{error}</div>}
          <button className="primary" disabled={busy}>
            {busy ? "Predicting…" : "Predict winner"}
          </button>
        </form>
      </section>

      <section className="card">
        <div className="card-head">
          <h2>Prediction</h2>
          {result && <span className="muted">based on {result.season} team stats</span>}
        </div>
        {!result ? (
          <p className="empty">Choose a matchup to see win probabilities and fair odds.</p>
        ) : (
          <Result r={result} />
        )}
      </section>
    </div>
  );
}

function Result({ r }) {
  const sides = [
    ["Away", r.away],
    ["Home", r.home],
  ];
  const fav = r.home.probability >= r.away.probability ? r.home : r.away;
  return (
    <div className="result">
      <p className="headline">
        <strong>{fav.team_name}</strong> favored at {pct(fav.probability)}
      </p>

      <div className="bar">
        <div className="seg away" style={{ width: `${r.away.probability * 100}%` }}>
          {pct(r.away.probability, 0)}
        </div>
        <div className="seg home" style={{ width: `${r.home.probability * 100}%` }}>
          {pct(r.home.probability, 0)}
        </div>
      </div>

      <div className="grid-sides">
        {sides.map(([label, s]) => (
          <div key={label} className="side">
            <div className="muted">{label}</div>
            <h3>{s.team_name}</h3>
            <dl>
              <dt>Win probability</dt>
              <dd>{pct(s.probability)}</dd>
              <dt>Fair odds</dt>
              <dd>{fmtOdds(s.fair_odds)}</dd>
              <dt>Runs scored / allowed</dt>
              <dd>
                {s.runs_scored} / {s.runs_allowed}
              </dd>
              {s.offered_odds != null && (
                <>
                  <dt>Book odds</dt>
                  <dd>
                    {fmtOdds(s.offered_odds)} <span className="muted">({pct(s.implied_probability)} implied)</span>
                  </dd>
                  <dt>Edge</dt>
                  <dd className={s.edge >= 0 ? "pos" : "neg"}>
                    {s.edge >= 0 ? "+" : ""}
                    {pct(s.edge)}
                  </dd>
                  <dt>EV per $100</dt>
                  <dd className={s.expected_value_per_dollar >= 0 ? "pos" : "neg"}>
                    {s.expected_value_per_dollar >= 0 ? "+" : "−"}$
                    {Math.abs(s.expected_value_per_dollar * 100).toFixed(2)}
                  </dd>
                </>
              )}
            </dl>
            {s.offered_odds != null && (
              <div className={`pill ${s.edge > 0 ? "ok" : "bad"}`}>{s.edge > 0 ? "Value bet" : "No value"}</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
