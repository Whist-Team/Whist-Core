from tests.whist_core.team_base_test_case import TeamBaseTestCase
from whist_core.scoring.score import Score
from whist_core.scoring.team import Team


class ScoreTestCase(TeamBaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.score = Score([self.team_a, self.team_b], [7, 6])

    def test_score(self):
        self.assertTrue(self.score[self.team_a] > self.score[self.team_b])

    def test_won(self):
        self.assertTrue(self.score.won(self.team_a))
        self.assertFalse(self.score.won(self.team_b))

    def test_winner(self):
        self.assertEqual(self.team_a, self.score.winner)

    def test_json_round_trip(self):
        restored = Score(**self.score.model_dump(mode="json"))
        self.assertEqual(restored[self.team_a], 7)
        self.assertEqual(restored[self.team_b], 6)

    def test_load_legacy_hand_score(self):
        legacy = {
            "hand_score": {
                "players=[Player(username='a', games=1, rating=1600), Player(username='b', games=1, rating=1800)]": 7,
                "players=[Player(username='c', games=1, rating=1700), Player(username='d', games=1, rating=1700)]": 6,
            }
        }

        restored = Score(**legacy)

        self.assertEqual(restored[self.team_a], 7)
        self.assertEqual(restored[self.team_b], 6)
        for team in restored.hand_score:
            self.assertIsInstance(team, Team)
            self.assertTrue(all(player.games == 1 for player in team.players))
