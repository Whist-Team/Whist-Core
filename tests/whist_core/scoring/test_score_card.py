from tests.whist_core.team_base_test_case import TeamBaseTestCase
from whist_core.scoring.score import Score
from whist_core.scoring.score_card import ScoreCard
from whist_core.scoring.team import Team
from whist_core.user.player import Player


class ScoreCardTestCase(TeamBaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.score_card = ScoreCard()

    def test_add_score(self):
        score = Score([self.team_a, self.team_b], [1, 0])
        self.score_card.add_score(score)
        self.assertEqual(1, len(self.score_card))
        self.assertEqual(1, self.score_card.score(self.team_a))
        self.assertEqual(0, self.score_card.score(self.team_b))

    def test_draw(self):
        score = Score([self.team_a, self.team_b], [1, 0])
        self.score_card.add_score(score)
        score = Score([self.team_a, self.team_b], [0, 1])
        self.score_card.add_score(score)
        self.assertEqual(0, self.score_card.won(self.team_a))

    def test_max(self):
        score = Score([self.team_a, self.team_b], [1, 0])
        self.score_card.add_score(score)
        score = Score([self.team_a, self.team_b], [0, 1])
        self.score_card.add_score(score)
        score = Score([self.team_a, self.team_b], [0, 1])
        self.score_card.add_score(score)
        self.assertEqual(2, self.score_card.max)

    def test_max_without_hand(self):
        self.assertEqual(0, self.score_card.max)

    def test_json_round_trip_preserves_scores_and_games(self):
        players = [Player(username=name, rating=1600) for name in ("a", "b", "c", "d")]
        team_a = Team(players=players[:2])
        team_b = Team(players=players[2:])
        score_card = ScoreCard(hands=[Score([team_a, team_b], [1, 0])])
        self.assertTrue(all(player.games == 1 for player in players))

        restored = ScoreCard(**score_card.model_dump(mode="json"))

        restored_hand = restored.hands[0]
        self.assertEqual(restored_hand[team_a], 1)
        self.assertEqual(restored_hand[team_b], 0)
        self.assertEqual(1, restored.score(team_a))
        self.assertEqual(0, restored.score(team_b))
        self.assertTrue(all(player.games == 1 for team in restored_hand.hand_score for player in team.players))
        self.assertTrue(all(player.games == 1 for player in players))
