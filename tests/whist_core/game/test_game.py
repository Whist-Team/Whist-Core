import json
from unittest.mock import MagicMock, patch

from tests.whist_core.team_base_test_case import TeamBaseTestCase
from whist_core.error.table_error import PlayerNotJoinedError
from whist_core.game.errors import HandNotDoneError
from whist_core.game.game import Game
from whist_core.game.hand import TRICKS_IN_GAME, Hand
from whist_core.game.legal_checker import LegalChecker
from whist_core.game.play_order import PlayOrder
from whist_core.game.trick import Trick
from whist_core.user.player import Player


class GameTestCase(TeamBaseTestCase):
    def setUp(self):
        super().setUp()
        self.game = Game(play_order=PlayOrder.from_team_list([self.team_a, self.team_b]))

    def test_first_hand(self):
        current_hand = self.game.next_hand()
        self.assertIsInstance(current_hand, Hand)

    @staticmethod
    def _play_trick(trick: Trick):
        for player in trick.play_order:
            card = next(c for c in player.hand if LegalChecker.check_legal(player.hand, c, trick.stack.first))
            trick.play_card(player, card)

    def test_second_hand(self):
        # Scoring increments the game counters on the players shared by this test class.
        game = self.game.model_copy(deep=True)
        original_order = list(game.play_order)
        first_hand = game.next_hand()
        for _ in range(TRICKS_IN_GAME - 1):
            self._play_trick(first_hand.current_trick)
            first_hand.next_trick(game.play_order)

        with self.assertRaises(HandNotDoneError):
            game.next_hand()
        self._play_trick(first_hand.current_trick)
        second_hand = game.next_hand()

        self.assertIsNot(first_hand, second_hand)
        self.assertIs(second_hand, game.current_hand)
        self.assertEqual(1, len(game.score_card))
        for index, team in enumerate((self.team_a, self.team_b)):
            wins = sum(trick.winner.team == index for trick in first_hand.tricks)
            self.assertEqual(max(0, wins - 6), game.score_card.score(team))

        self.assertEqual(1, len(second_hand.tricks))
        self.assertEqual(0, len(second_hand.current_trick.stack))
        self.assertEqual(original_order[1:] + original_order[:1], second_hand.current_trick.play_order)
        for player in game.play_order:
            self.assertEqual(13, len(player.hand))

    def test_hand_not_done(self):
        _ = self.game.next_hand()
        with self.assertRaises(HandNotDoneError):
            self.game.next_hand()

    def test_done(self):
        with patch("whist_core.scoring.score_card.ScoreCard.max", new_callable=MagicMock(return_value=4)):
            self.assertTrue(self.game.done)

    def test_not_done(self):
        self.assertFalse(self.game.done)

    def test_player_to_table_player(self):
        player_at_table = self.game.get_player(self.player_a)
        self.assertEqual(self.player_a, player_at_table.player)

    def test_player_not_joined(self):
        not_join_player = Player(username="not joined", rating=1700)
        with self.assertRaises(PlayerNotJoinedError):
            self.game.get_player(not_join_player)

    def test_trick_initialize(self):
        hand = self.game.next_hand()
        trick = hand.current_trick
        for player in self.game.play_order:
            self.assertEqual(13, len(player.hand))
        self.assertIsInstance(trick, Trick)

    def test_json_after_play(self):
        trick = self.game.next_hand().current_trick
        first_player = list(self.game.play_order)[0]
        first_card = list(first_player.hand)[0]
        trick.play_card(first_player, first_card)
        game_json = self.game.json()
        self.assertIsInstance(game_json, str)
        self.assertEqual(self.game, Game(**json.loads(game_json)))
