"""Hand of whist"""

import builtins
from typing import TYPE_CHECKING, Any
from warnings import deprecated

from pydantic import BaseModel

from whist_core.cards.card import Card, Suit
from whist_core.cards.card_container import OrderedCardContainer, UnorderedCardContainer
from whist_core.game.errors import HandDoneError
from whist_core.game.play_order import PlayOrder
from whist_core.game.trick import Trick
from whist_core.game.warnings import TrickNotDoneWarning
from whist_core.util import enforce_str_on_dict

if TYPE_CHECKING:
    from whist_core.game.player_at_table import PlayerAtTable

TRICKS_IN_GAME = 13


class Hand(BaseModel):
    """
    Track the tricks and trump suit for one deal of whist.

    The tricks are stored in play order, including the current trick.
    Each player's cards are kept on the player, not on the hand.
    """

    tricks: list[Trick] = []
    trump: Suit

    def done(self) -> bool:
        """
        Check whether the final trick has started.

        :return: True once the thirteenth trick exists, even if it is still in progress.
        :rtype: bool
        """
        return len(self.tricks) == TRICKS_IN_GAME and self.tricks[-1] is not None

    @property
    def current_trick(self):
        """
        Get the most recently started trick without advancing play.

        :return: The last trick, whether in progress or complete.
        :rtype: Trick
        :raises IndexError: If no trick has been started.
        """
        return self.tricks[-1]

    @staticmethod
    def deal(play_order: PlayOrder) -> "Hand":
        """
        Deal a full deck one card at a time and start the first trick.

        The suit of the last card dealt determines trump for the entire hand.

        :param play_order: The players in dealing order. Cards are added to their hands in place.
        :return: A new hand with its trump suit set and its first trick ready to play.
        :rtype: Hand
        """
        deck = UnorderedCardContainer.full()
        card: Card | None = None
        while deck:
            player = play_order.get_next_player()
            card = deck.pop_random()
            player.hand.add(card)
        trump = card.suit

        first_trick = Trick(play_order=list(play_order), stack=OrderedCardContainer.empty(), trump=trump)
        return Hand(tricks=[first_trick], trump=trump)

    def next_trick(self, play_order: PlayOrder) -> Trick:
        """
        Append a new trick using the hand's trump suit.

        :param play_order: The seating order for the first trick. For later tricks, the order is
            rotated so the winner of the previous trick leads.
        :return: The newly started trick.
        :rtype: Trick
        :raises HandDoneError: If the thirteenth trick has already started.
        :raises TrickNotDoneWarning: If any of the first twelve tricks is still in progress.
        """
        if self.done():
            raise HandDoneError
        if len(self.tricks) == 0:
            next_trick_order = play_order
        elif self.tricks[-1].done:
            next_trick_order = self._winner_plays_first_card(play_order)
        else:
            raise TrickNotDoneWarning
        next_trick = Trick(play_order=list(next_trick_order), trump=self.trump)
        self.tricks.append(next_trick)
        return next_trick

    @deprecated("Use 'model_dump()' instead")
    def dict(self, *args, **kwargs):
        """
        Serialize the hand using the deprecated Pydantic API. Use :meth:`model_dump` instead.

        :param args: Forwarded to ``BaseModel.dict``, which accepts only keyword arguments.
        :param kwargs: Keyword arguments forwarded to ``BaseModel.dict``.
        :return: A dictionary with the trump suit as a string if included.
        """
        super_dict = super().dict(*args, **kwargs)
        return enforce_str_on_dict(super_dict, ["trump"])

    # fix trump to be returned as string
    # pylint: disable=too-many-arguments, duplicate-code
    def model_dump(self, *args: Any, **kwargs: Any) -> builtins.dict[str, Any]:
        """
        Serialize the hand, converting the trump suit to its name (for example, ``"hearts"``).

        :param args: Forwarded to ``BaseModel.model_dump``, which accepts only keyword arguments.
        :param kwargs: Pydantic serialization options, such as ``include`` and ``exclude``.
        :return: A dictionary of the selected fields with ``trump`` as a string if included.
        """
        model = super().model_dump(*args, **kwargs)
        return enforce_str_on_dict(model, ["trump"])

    def _winner_plays_first_card(self, play_order: PlayOrder) -> PlayOrder:
        """
        Rotate the seating order so the winner of the last trick leads.

        :param play_order: The original seating order, which is left unchanged.
        :return: A new play order starting with the winner.
        """
        winner: PlayerAtTable = self.tricks[-1].winner
        return play_order.rotate(winner)
