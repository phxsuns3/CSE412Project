import { useEffect, useState } from "react";
import { api, fmtOdds, impliedProb, pct } from "../api.js";

const BOOKS = ["DraftKings", "FanDuel", "BetMGM", "Caesars", "ESPN BET", "bet365"];
const EMPTY = { sportsbook: "", odds: "" };

function validate(f) {
  if (!f.sportsbook.trim()) return "Sportsbook is required.";
  const o = Number(f.odds);
  if (f.odds === "" || !Number.isInteger(o)) return "Odds must be a whole number like -150 or +130.";
  if (!((o >= 100 && o <= 10000) || (o <= -100 && o >= -10000)))
    return "Odds must be between +100 and +10000, or -100 and -10000.";
  return "";
}

export default function BetsTab() {
  const [bets, setBets] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => api.bets().then(setBets).catch((e) => setError(e.message));
  useEffect(() => {
    load();
  }, []);

  const flash = (msg) => {
    setNotice(msg);
    setTimeout(() => setNotice(""), 2500);
  };

  const reset = () => {
    setForm(EMPTY);
    setEditingId(null);
    setError("");
  };

  const submit = async (e) => {
    e.preventDefault();
    const problem = validate(form);
    if (problem) return setError(problem);
    setBusy(true);
    try {
      const body = { sportsbook: form.sportsbook.trim(), odds: Number(form.odds) };
      if (editingId == null) await api.createBet(body);
      else await api.updateBet(editingId, body);
      flash(editingId == null ? "Bet added." : "Bet updated.");
      reset();
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const edit = (b) => {
    setEditingId(b.id);
    setForm({ sportsbook: b.sportsbook, odds: String(b.odds) });
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = async (b) => {
    if (!window.confirm(`Delete bet #${b.id} (${b.sportsbook} ${fmtOdds(b.odds)})?`)) return;
    try {
      await api.deleteBet(b.id);
      if (editingId === b.id) reset();
      flash("Bet deleted.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="grid-2">
      <section className="card">
        <div className="card-head">
          <h2>{editingId == null ? "Add a bet" : `Edit bet #${editingId}`}</h2>
        </div>
        <form onSubmit={submit} className="form">
          <label>
            Sportsbook
            <input
              list="books"
              value={form.sportsbook}
              onChange={(e) => setForm({ ...form, sportsbook: e.target.value })}
              placeholder="e.g. DraftKings"
            />
            <datalist id="books">
              {BOOKS.map((b) => (
                <option key={b} value={b} />
              ))}
            </datalist>
          </label>
          <label>
            Moneyline odds
            <input
              type="number"
              value={form.odds}
              onChange={(e) => setForm({ ...form, odds: e.target.value })}
              placeholder="-150 or 130"
            />
            <small className="muted">
              {form.odds !== "" && !validate({ ...form, sportsbook: "x" })
                ? `Implied win probability ${pct(impliedProb(Number(form.odds)))}`
                : "American odds: -100 to -10000 or +100 to +10000"}
            </small>
          </label>
          {error && <div className="banner error">{error}</div>}
          {notice && <div className="banner ok">{notice}</div>}
          <div className="row">
            <button className="primary" disabled={busy}>
              {editingId == null ? "Add bet" : "Save changes"}
            </button>
            {editingId != null && (
              <button type="button" className="ghost" onClick={reset}>
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="card">
        <div className="card-head">
          <h2>Saved bets</h2>
          <span className="muted">{bets.length} total</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Sportsbook</th>
                <th className="num">Odds</th>
                <th className="num">Implied</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {bets.map((b) => (
                <tr key={b.id} className={editingId === b.id ? "editing" : ""}>
                  <td className="muted">#{b.id}</td>
                  <td>{b.sportsbook}</td>
                  <td className={`num ${b.odds > 0 ? "pos" : "neg"}`}>{fmtOdds(b.odds)}</td>
                  <td className="num">{pct(impliedProb(b.odds))}</td>
                  <td className="actions">
                    <button className="ghost small" onClick={() => edit(b)}>
                      Edit
                    </button>
                    <button className="danger small" onClick={() => remove(b)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
              {bets.length === 0 && (
                <tr>
                  <td colSpan="5" className="empty">
                    No bets yet — add one on the left.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
