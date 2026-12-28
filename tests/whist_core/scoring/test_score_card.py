import json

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

    def test_round_trip_after_scoring(self):
        teams = [Team(players=[Player(username=name, rating=1600) for name in pair]) for pair in ("ab", "cd")]
        card = ScoreCard(hands=[Score(teams, [1, 0])])
        saved = card.model_dump(mode="json")
        restored = ScoreCard(**saved)
        self.assertEqual(1, restored.score(teams[0]))
        self.assertEqual(0, restored.score(teams[1]))
        self.assertEqual(teams[0], restored.hands[0].winner)
        for team in teams:
            for player in team.players:
                self.assertEqual(1, player.games)
        for team in restored.hands[0].hand_score:
            for player in team.players:
                self.assertEqual(1, player.games)

    def test_round_trip_from_json(self):
        teams = [Team(players=[Player(username=name, rating=1600) for name in pair]) for pair in ("ab", "cd")]
        card = ScoreCard(hands=[Score(teams, [1, 0])])
        restored = ScoreCard(**json.loads(card.model_dump_json()))
        self.assertEqual(1, restored.score(teams[0]))
        self.assertEqual(0, restored.score(teams[1]))

    def test_round_trip_from_dict(self):
        teams = [Team(players=[Player(username=name, rating=1600) for name in pair]) for pair in ("ab", "cd")]
        card = ScoreCard(hands=[Score(teams, [1, 0])])
        restored = ScoreCard(**card.model_dump())
        self.assertEqual(card, restored)
