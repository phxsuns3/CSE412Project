import { useEffect, useState } from "react";
import { api } from "../api.js";

const PAGE = 25;

export default function GamesTab({ teams, seasons, onPredict }) {
  const [filters, setFilters] = useState({ season: "", team_id: "", date: "", status: "" });
  const [page, setPage] = useState(0);
  const [data, setData] = useState({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .games({ ...filters, limit: PAGE, offset: page * PAGE })
      .then((d) => !cancelled && (setData(d), setError("")))
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [filters, page]);

  const set = (k) => (e) => {
    setFilters({ ...filters, [k]: e.target.value });
    setPage(0);
  };
  const pages = Math.max(1, Math.ceil(data.total / PAGE));

  return (
    <section className="card">
      <div className="card-head">
        <h2>Games</h2>
        <span className="muted">{data.total.toLocaleString()} results</span>
      </div>

      <div className="filters">
        <label>
          Season
          <select value={filters.season} onChange={set("season")}>
            <option value="">All</option>
            {seasons.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Team
          <select value={filters.team_id} onChange={set("team_id")}>
            <option value="">All teams</option>
            {teams.map((t) => (
              <option key={t.team_id} value={t.team_id}>
                {t.team_name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Date
          <input type="date" value={filters.date} onChange={set("date")} />
        </label>
        <label>
          Status
          <select value={filters.status} onChange={set("status")}>
            <option value="">Any</option>
            <option>Final</option>
            <option>Scheduled</option>
            <option>Postponed</option>
          </select>
        </label>
        <button className="ghost" onClick={() => (setFilters({ season: "", team_id: "", date: "", status: "" }), setPage(0))}>
          Clear
        </button>
      </div>

      {error && <div className="banner error">{error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Away</th>
              <th className="num">Score</th>
              <th>Home</th>
              <th>Venue</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody className={loading ? "loading" : ""}>
            {data.items.map((g) => (
              <tr key={g.game_pk}>
                <td>{g.official_date}</td>
                <td className={g.away_winner ? "winner" : ""}>{g.away_team}</td>
                <td className="num score">
                  {g.away_score ?? "–"} <span className="muted">:</span> {g.home_score ?? "–"}
                </td>
                <td className={g.home_winner ? "winner" : ""}>{g.home_team}</td>
                <td className="muted">{g.venue_name}</td>
                <td>
                  <span className={`pill ${g.status === "Final" ? "ok" : ""}`}>{g.status}</span>
                </td>
                <td>
                  <button className="ghost small" onClick={() => onPredict(g)}>
                    Predict
                  </button>
                </td>
              </tr>
            ))}
            {!loading && data.items.length === 0 && (
              <tr>
                <td colSpan="7" className="empty">
                  No games match those filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="pager">
        <button className="ghost" disabled={page === 0} onClick={() => setPage(page - 1)}>
          ← Prev
        </button>
        <span className="muted">
          Page {page + 1} of {pages}
        </span>
        <button className="ghost" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
          Next →
        </button>
      </div>
    </section>
  );
}
