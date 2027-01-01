"""
Result after one hand.
"""

import ast
import re
from typing import Any

from pydantic import BaseModel, field_serializer, field_validator

from whist_core.scoring.team import Team
from whist_core.user.player import Player

_PLAYER_RE = re.compile(r"Player\(username=('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"), games=(\d+), rating=(-?\d+)\)")


class Score(BaseModel):
    """
    Score of a hand being played.
    """

    hand_score: dict[Team, int] = {}

    def __init__(self, teams: list[Team] | None = None, scores: list[int] | None = None, **data: Any):
        """
        Constructor.
        :param teams: list of the teams
        :param scores: list if the scores as int
        """
        if (teams is None) != (scores is None):
            raise TypeError("Both teams and scores are required to create a new score.")
        super().__init__(**data)
        if teams is not None and scores is not None:
            for team, score in zip(teams, scores, strict=True):
                self.hand_score.update({team: score})
                team.games_played()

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

    @field_serializer("hand_score")
    def _serialize_hand_score(self, hand_score: dict[Team, int]) -> list[dict[str, Any]]:
        """Store each team together with its points so it can be restored."""
        return [{"team": team, "points": points} for team, points in hand_score.items()]

    @field_validator("hand_score", mode="before")
    @classmethod
    def _validate_hand_score(cls, value: Any) -> dict[Team, int]:
        """Accept the current team/points pairs and the legacy score format."""
        if isinstance(value, dict):
            if all(isinstance(team, Team) for team in value):
                return value
            return {cls._parse_legacy_team(team): points for team, points in value.items()}
        if isinstance(value, list):
            return {
                Team.model_validate(entry["team"]) if isinstance(entry["team"], dict) else entry["team"]: entry[
                    "points"
                ]
                for entry in value
            }
        return value

    @staticmethod
    def _parse_legacy_team(encoded_team: str) -> Team:
        """Parse a team key produced by the previous JSON serialization."""
        matches = _PLAYER_RE.findall(encoded_team)
        canonical = ", ".join(
            f"Player(username={username}, games={games}, rating={rating})" for username, games, rating in matches
        )
        if not matches or encoded_team != f"players=[{canonical}]":
            raise ValueError(f"Cannot restore team from legacy score key: {encoded_team!r}")
        players = [
            Player(username=ast.literal_eval(username), games=int(games), rating=int(rating))
            for username, games, rating in matches
        ]
        return Team(players=players)
