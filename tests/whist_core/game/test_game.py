import json
import random
from unittest.mock import MagicMock, patch

from tests.whist_core.team_base_test_case import TeamBaseTestCase
from whist_core.error.table_error import PlayerNotJoinedError
from whist_core.game.errors import HandNotDoneError
from whist_core.game.game import Game
from whist_core.game.hand import TRICKS_IN_GAME, Hand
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

    def test_hand_not_done(self):
        _ = self.game.next_hand()
        with self.assertRaises(HandNotDoneError):
            self.game.next_hand()

    def test_second_hand_after_first_played_through(self):
        random_state = random.getstate()
        self.addCleanup(random.setstate, random_state)
        random.seed(0)
        first_hand = self.game.next_hand()
        first_order = [table_player.player for table_player in self.game.play_order]

        self._play_hand(first_hand)

        self.assertTrue(first_hand.done())
        self.assertEqual(13, len(first_hand.tricks))
        self.assertEqual([first_hand], self.game.hands)
        self.assertEqual(0, len(self.game.score_card))
        for table_player in self.game.play_order:
            self.assertEqual(0, len(table_player.hand))

        second_hand = self.game.next_hand()

        self.assertIs(second_hand, self.game.current_hand)
        self.assertIsNot(first_hand, second_hand)
        self.assertEqual([first_hand, second_hand], self.game.hands)
        self.assertEqual(13, len(first_hand.tricks))
        self.assertFalse(second_hand.done())
        self.assertEqual(1, len(second_hand.tricks))
        self.assertEqual(second_hand.trump, second_hand.current_trick.trump)
        self.assertEqual(0, len(second_hand.current_trick.stack))
        self.assertEqual(
            first_order[1:] + first_order[:1], [table_player.player for table_player in self.game.play_order]
        )
        self.assertEqual(list(self.game.play_order), second_hand.current_trick.play_order)
        for table_player in self.game.play_order:
            self.assertEqual(13, len(table_player.hand))

        tricks_won = [0, 0]
        for trick in first_hand.tricks:
            tricks_won[trick.winner.team] += 1
        self.assertEqual(13, sum(tricks_won))
        self.assertEqual(1, len(self.game.score_card.hands))
        score = self.game.score_card.hands[0]
        self.assertEqual(max(0, tricks_won[0] - 6), score.hand_score[self.team_a])
        self.assertEqual(max(0, tricks_won[1] - 6), score.hand_score[self.team_b])
        self.assertEqual(1, self.game.score_card.max)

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

    def _play_hand(self, hand):
        for _ in range(TRICKS_IN_GAME):
            trick = hand.current_trick
            for table_player in trick.play_order:
                first_card = trick.stack.first
                cards = sorted(table_player.hand.cards)
                cards_of_first_suit = [
                    card for card in cards if first_card is not None and card.suit == first_card.suit
                ]
                card = cards_of_first_suit[0] if cards_of_first_suit else cards[0]
                trick.play_card(table_player, card)
            if not hand.done():
                hand.next_trick(self.game.play_order)
