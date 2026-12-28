from tests.whist_core.team_base_test_case import TeamBaseTestCase
from whist_core.scoring.score import Score
from whist_core.scoring.team import Team
from whist_core.user.player import Player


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

    def test_round_trip(self):
        teams = [Team(players=[Player(username=name, rating=1600) for name in pair]) for pair in ("ab", "cd")]
        score = Score(teams, [7, 6])
        restored = Score(**score.model_dump(mode="json"))
        self.assertEqual(score, restored)
        self.assertEqual(teams[0], restored.winner)
        for team in teams:
            for player in team.players:
                self.assertEqual(1, player.games)

    def test_restore_legacy_hand_score(self):
        legacy = {
            "players=[Player(username='a', games=1, rating=1600), Player(username='b', games=1, rating=1600)]": 1,
            "players=[Player(username='c', games=1, rating=1600), Player(username='d', games=1, rating=1600)]": 0,
        }
        score = Score(hand_score=legacy)
        team_a = Team(players=[Player(username="a", rating=1600), Player(username="b", rating=1600)])
        team_b = Team(players=[Player(username="c", rating=1600), Player(username="d", rating=1600)])
        self.assertEqual(1, score[team_a])
        self.assertEqual(0, score[team_b])
        self.assertEqual(team_a, score.winner)
        for team in score.hand_score:
            for player in team.players:
                self.assertEqual(1, player.games)
