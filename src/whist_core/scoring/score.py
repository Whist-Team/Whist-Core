"""
Result after one hand.
"""

import re
from typing import Any

from pydantic import BaseModel, field_serializer, field_validator

from whist_core.scoring.team import Team
from whist_core.user.player import Player

_LEGACY_PLAYER_PATTERN = re.compile(r"Player\(username='([^']*)', games=(\d+), rating=(\d+)\)")


def _team_from_legacy_key(key: str) -> Team:
    """
    Restores a team from the string key of a hand score saved before teams were stored as pairs.
    :param key: string representation of the team
    :return: restored team
    """
    players = [
        Player(username=username, games=int(games), rating=int(rating))
        for username, games, rating in _LEGACY_PLAYER_PATTERN.findall(key)
    ]
    if not players:
        raise ValueError(f"Cannot restore team from hand score key: {key!r}")
    return Team(players=players)


class Score(BaseModel):
    """
    Score of a hand being played.
    """

    hand_score: dict = {}

    def __init__(self, teams: list[Team] | None = None, scores: list[int] | None = None, **data: Any):
        """
        Constructor.
        :param teams: list of the teams
        :param scores: list if the scores as int
        """
        super().__init__(**data)
        if teams is not None or scores is not None:
            if teams is None or scores is None:
                raise TypeError("Both 'teams' and 'scores' must be provided.")
            for team, score in zip(teams, scores, strict=True):
                self.hand_score.update({team: score})
                team.games_played()

    @field_validator("hand_score", mode="before")
    @classmethod
    def _restore_hand_score(cls, value: Any) -> Any:
        """
        Restores the hand score from its serialized form.
        :param value: serialized hand score
        :return: hand score mapping teams to their score
        """
        if isinstance(value, list):
            return {Team.model_validate(item["team"]): item["score"] for item in value}
        if isinstance(value, dict) and all(isinstance(key, str) for key in value):
            return {_team_from_legacy_key(key): score for key, score in value.items()}
        return value

    @field_serializer("hand_score")
    def _serialize_hand_score(self, hand_score: dict[Team, int]) -> list[dict[str, Any]]:
        """
        Serializes the hand score as a list of team and score pairs.
        :param hand_score: hand score mapping teams to their score
        :return: serialized hand score
        """
        return [{"team": team, "score": score} for team, score in hand_score.items()]

    def __getitem__(self, item):
        """Returns a specific hand score."""
        return self.hand_score[item]

    @property
    def winner(self) -> Team:
        """
        Returns the winner team.
        :rtype: Team
        """
        return max(self.hand_score.items(), key=lambda x: x[1])[0]

    def won(self, team: Team) -> bool:
        """
        Check if the team won that round.
        :param team: Team for which to check if has won.
        :type team: Team
        :return: True if won, else false
        :rtype: bool
        """
        return self.hand_score[team] == max(self.hand_score.values())
