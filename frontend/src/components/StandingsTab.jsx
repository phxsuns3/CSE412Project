import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function StandingsTab({ seasons }) {
  const [season, setSeason] = useState("");
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!season && seasons.length) setSeason(seasons[0]);
  }, [seasons, season]);

  useEffect(() => {
    if (!season) return;
    api.standings(season).then((r) => (setRows(r), setError(""))).catch((e) => setError(e.message));
  }, [season]);

  return (
    <section className="card">
      <div className="card-head">
        <h2>Regular-season standings</h2>
        <label className="inline">
          Season
          <select value={season} onChange={(e) => setSeason(e.target.value)}>
            {seasons.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
      </div>
      {error && <div className="banner error">{error}</div>}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Team</th>
              <th className="num">W</th>
              <th className="num">L</th>
              <th className="num">Win %</th>
              <th className="num">RS</th>
              <th className="num">RA</th>
              <th className="num">Diff</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.team_id}>
                <td className="muted">{i + 1}</td>
                <td>{r.team_name}</td>
                <td className="num">{r.wins}</td>
                <td className="num">{r.losses}</td>
                <td className="num">{Number(r.win_pct).toFixed(3)}</td>
                <td className="num">{r.runs_scored}</td>
                <td className="num">{r.runs_allowed}</td>
                <td className={`num ${r.runs_scored - r.runs_allowed >= 0 ? "pos" : "neg"}`}>
                  {r.runs_scored - r.runs_allowed > 0 ? "+" : ""}
                  {r.runs_scored - r.runs_allowed}
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan="8" className="empty">
                  No final games for this season.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
