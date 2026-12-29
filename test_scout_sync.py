import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import scout_sync as scout

class ScoutTests(unittest.TestCase):
    def test_continuation_validated(self):
        old = {"league": {"league_id": "123", "season": "2026"}}
        data = {
            "/league/123": {"league_id": "123", "season": "2026"},
            "/user/u/leagues/nfl/2027": [
                {"league_id": "999", "season": "2027", "previous_league_id": "not-ours"},
                {"league_id": "456", "season": "2027", "previous_league_id": "123", "status": "pre_draft"},
            ],
            "/league/456": {"league_id": "456", "season": "2027", "previous_league_id": "123"},
        }
        with patch.object(scout, "get_json", side_effect=data.__getitem__):
            self.assertEqual(scout.resolve_league(old, {"league_create_season": "2027"}, {"user_id": "u"})["league_id"], "456")

    def test_matchup_mapping_and_bracket(self):
        league = {"league_id": "123", "season": "2026", "status": "post_season", "settings": {"last_scored_leg": 1, "leg": 1}}
        rows = [{"roster_id": 1, "matchup_id": 2, "points": 12, "starters": ["1"], "starters_points": [12], "players_points": {"1": 12}}]
        endpoints = {"/league/123/matchups/1": rows, "/league/123/winners_bracket": [], "/league/123/losers_bracket": []}
        with patch.object(scout, "get_json", side_effect=endpoints.__getitem__):
            result = scout.collect_matchups(league, {"season": "2027", "week": 8}, {"1": {"full_name": "Test QB"}}, {1: "Team"})
        self.assertEqual(result["weeks"]["1"][0]["starters"][0]["name"], "Test QB")
        self.assertEqual(result["fetched_through_week"], 1)

    def test_bad_response_rejected(self):
        with patch.object(scout, "get_json", return_value=None):
            with self.assertRaises(RuntimeError):
                scout.checked_list("/transactions")

    def test_split_and_manifest(self):
        s = {"league": {"league_id": "123", "season": "2026"}, "nfl_state": {}, "user": {},
             "rosters": [], "future_picks": [], "traded_picks": [], "drafts": [], "recent_transactions": [],
             "free_agent_summary": {}, "free_agents": [{"name": "x"*1000, "id": i} for i in range(1200)],
             "generated_at_utc": "old", "source": "test"}
        with tempfile.TemporaryDirectory() as td, patch.object(scout, "OUT", Path(td)/"scout_snapshot.json"):
            scout.write_json(scout.OUT, s, pretty=True)
            scout.publish_sections(s, {"weeks": {}}, "new")
            manifest = json.loads((Path(td)/"manifest.json").read_text())
            self.assertEqual(manifest["checked_at_utc"], "new")
            self.assertEqual(manifest["snapshot_generated_at_utc"], "old")
            index = json.loads((Path(td)/"free_agents.json").read_text())
            reconstructed = []
            for name in index["parts"]:
                reconstructed.extend(json.loads((Path(td)/name).read_text())["free_agents"])
            self.assertEqual(reconstructed, s["free_agents"])
            for name, meta in manifest["files"].items():
                raw = (Path(td)/name).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["sha256"])
                if name != "scout_snapshot.json":
                    self.assertLess(len(raw), 1_000_000)

if __name__ == "__main__":
    unittest.main()
