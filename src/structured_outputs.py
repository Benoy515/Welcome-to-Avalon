from dataclasses import dataclass
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

PlayerName = Literal[
    "Abhay", "Rith", "Soham", "Sahej", "Arnav", "Hassan", "Aneesh", "Bora", "Aashay"
]


class RoundResult(Enum):
    PASS = 1
    FAIL = 2
    EMPTY = 3


@dataclass
class RoundInfo:
    result: RoundResult
    players_involved: set[str]
    player_count: int
    good_votes: int
    bad_votes: int


class ChooseTeamSize3(BaseModel):
    team: set[PlayerName] = Field(min_length=3, max_length=3)


class ChooseTeamSize4(BaseModel):
    team: set[PlayerName] = Field(min_length=4, max_length=4)


class ChooseTeamSize5(BaseModel):
    team: set[PlayerName] = Field(min_length=5, max_length=5)


TEAM_SIZE_TO_MODEL = {3: ChooseTeamSize3, 4: ChooseTeamSize4, 5: ChooseTeamSize5}


class Vote(BaseModel):
    vote_to_pass: bool


class Discuss(BaseModel):
    contribution: str = Field(max_length=1000)
    done_speaking: bool


class Assasinate(BaseModel):
    target: PlayerName
