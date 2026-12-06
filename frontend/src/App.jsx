import { useEffect, useState } from "react";
import { api } from "./api.js";
import GamesTab from "./components/GamesTab.jsx";
import BetsTab from "./components/BetsTab.jsx";
import PredictTab from "./components/PredictTab.jsx";
import StandingsTab from "./components/StandingsTab.jsx";

const TABS = [
  ["games", "Games"],
  ["standings", "Standings"],
  ["bets", "Bets"],
  ["predict", "Predict"],
];

export default function App() {
  const [tab, setTab] = useState("games");
  const [teams, setTeams] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [bootError, setBootError] = useState("");
  const [matchup, setMatchup] = useState(null); // set by "Predict" button on a game

  useEffect(() => {
    Promise.all([api.teams(), api.seasons()])
      .then(([t, s]) => {
        setTeams(t);
        setSeasons(s);
      })
      .catch((e) => setBootError(e.message));
  }, []);

  const predictGame = (g) => {
    setMatchup({ home: g.home_team_id, away: g.away_team_id, season: g.season, key: g.game_pk });
    setTab("predict");
  };

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">⚾</span>
          <div>
            <h1>MLB Games &amp; Bets</h1>
            <p>CSE 412 · games, standings, sportsbook odds &amp; win predictions</p>
          </div>
        </div>
        <nav>
          {TABS.map(([id, label]) => (
            <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </nav>
      </header>

      <main>
        {bootError && (
          <div className="banner error">
            Couldn’t reach the backend: {bootError}. Is <code>docker compose</code> running?
          </div>
        )}
        {tab === "games" && <GamesTab teams={teams} seasons={seasons} onPredict={predictGame} />}
        {tab === "standings" && <StandingsTab seasons={seasons} />}
        {tab === "bets" && <BetsTab />}
        {tab === "predict" && <PredictTab teams={teams} seasons={seasons} initial={matchup} />}
      </main>
    </div>
  );
}
