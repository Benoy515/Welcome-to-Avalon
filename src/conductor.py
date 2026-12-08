from collections import defaultdict
from random import shuffle
import uuid
from .structured_outputs import RoundInfo, RoundResult
from anthropic import Anthropic
from .messageBoard import MessageBoard

def test():
    cond = Conductor(8)
    testID = list(cond.player_ids.keys())[0]
    cond.mBoard.uploadMessage(testID, "miguel")
    print(cond.mBoard.board[testID])
    cond.mBoard.clear()
    print(cond.mBoard.board[testID])

class Conductor:
    def __init__(self, num_players: int):
        self.num_players = num_players
        example_names = ["Abhay", "Rith", "Soham", "Sahej", "Arnav", "Hassan", "Aneesh", "Bora", "Aashay"]
        self.player_ids = {uuid.uuid4(): example_names[i-1] for i in range(1, num_players + 1)}
        self.players = list(self.player_ids.values())
        roles = ["Mordred", "Morgana", "Assassin", "Merlin", "Percival", "Loyal Servant", "Loyal Servant", "Loyal Servant"]
        shuffle(self.players)
        shuffle(roles)

        self.player_roles = {player: role for player, role in zip(self.players, roles)}
        self.player_roles_reversed: dict[str, list[str]]= defaultdict(list)
        for player in self.players:
            self.player_roles_reversed[self.player_roles[player]].append(player)
        self.round_log = [RoundInfo(RoundResult.EMPTY, set(), i, 0, 0) for i in [3, 4, 4, 5, 5]]
        self.round_num = 0
        
        self.mBoard = MessageBoard(self.player_ids)
        
#         client = Anthropic()
#         self.agent_sessions = {}
#
#         for id, name in self.player_ids.items():
#
#             # template  + your role + your role info + player name,id
#             role_info = ""
#             match self.player_roles[name]:
#                 case "Merlin":
#                     role_info = f"You are Merlin. {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Assassin']} are evil."
#                 case "Percival":
#                     role_info = f"You are Percival. You can see {self.player_roles_reversed['Merlin']} and {self.player_roles_reversed['Morgana']}"
#                 case "Mordred":
#                     role_info = f"You are Mordred, you are invisible to Merlin. Your evil teammates are {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Assassin']}"
#                 case "Morgana":
#                     role_info = f"You are Morgana, Percival sees you and Merlin but doesn't know who is each. Your evil teammates are {self.player_roles_reversed['Mordred']} and {self.player_roles_reversed['Assassin']}"
#                 case "Assasin":
#                     role_info = f"You are the Assassin, you have the final say on who to assasinate as Merlin if the good people win. Your evil teammates are {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Mordred']}"
#                 case "Loyal Servant":
#                     role_info = "You are a Loyal Servant for the good team."
#                 case _:
#                     raise RuntimeError("Invalid role in game state")
#
#             player_info = f"Your name is {name} and your secret ID is {id}."
#
#             agent = client.beta.agents.create(
#                 name=name,
#                 model="claude-haiku-5-5",
#                 system="avalon.md" + player_info + role_info,
#                 tools=[
#                     {
#                         "type": "agent_toolset_20260401",
#                         "configs": [
#                             {"name": "web_search", "enabled": False},
#                             {"name": "web_fetch", "enabled": False},
#                         ],
#                     },
#                 ],
#             )
#
#
#
#
#
# //    def discuss(agentID:str, initial:bool):
# //       if initial == True:
test()