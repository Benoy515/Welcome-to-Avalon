import asyncio
from tkinter import Message
import uuid
from collections import defaultdict
from random import shuffle

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    query,
)

from .structured_outputs import RoundInfo, RoundResult
from anthropic import Anthropic
from .messageBoard import MessageBoard

# def test():
#     cond = Conductor(8)
#     testID = list(cond.player_ids.keys())[0]
#     cond.mBoard.uploadMessage(testID, "miguel")
#     print(cond.mBoard.board[testID])
#     cond.mBoard.clear()
#     print(cond.mBoard.board[testID])

class Conductor:
    def __init__(self, num_players: int):
        self.num_players = num_players
        example_names = [
            "Abhay",
            "Rith",
            "Soham",
            "Sahej",
            "Arnav",
            "Hassan",
            "Aneesh",
            "Bora",
            "Aashay",
        ]
        self.player_ids = {
            uuid.uuid4(): example_names[i - 1] for i in range(1, num_players + 1)
        }
        self.players = list(self.player_ids.values())
        roles = [
            "Mordred",
            "Morgana",
            "Assassin",
            "Merlin",
            "Percival",
            "Loyal Servant",
            "Loyal Servant",
            "Loyal Servant",
        ]
        shuffle(self.players)
        shuffle(roles)

        self.player_roles = {player: role for player, role in zip(self.players, roles)}
        self.player_roles_reversed: dict[str, list[str]]= defaultdict(list)
        for player in self.players:
            self.player_roles_reversed[self.player_roles[player]].append(player)

        self.round_log = [
            RoundInfo(RoundResult.EMPTY, set(), i, 0, 0) for i in [3, 4, 4, 5, 5]
        ]
        self.round_num = 0
        
        self.mBoard = MessageBoard(self.player_ids)

    async def setup_players(self):
        async with asyncio.TaskGroup() as tg:
            tasks = {}
            for id, name in self.player_ids.items():
                # template  + your role + your role info + player name,id
                role_info = ""
                match self.player_roles[name]:
                    case "Merlin":
                        role_info = f"You are Merlin. {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Assassin']} are evil."
                    case "Percival":
                        role_info = f"You are Percival. You can see {self.player_roles_reversed['Merlin']} and {self.player_roles_reversed['Morgana']}"
                    case "Mordred":
                        role_info = f"You are Mordred, you are invisible to Merlin. Your evil teammates are {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Assassin']}"
                    case "Morgana":
                        role_info = f"You are Morgana, Percival sees you and Merlin but doesn't know who is each. Your evil teammates are {self.player_roles_reversed['Mordred']} and {self.player_roles_reversed['Assassin']}"
                    case "Assassin":
                        role_info = f"You are the Assassin, you have the final say on who to assasinate as Merlin if the good people win. Your evil teammates are {self.player_roles_reversed['Morgana']} and {self.player_roles_reversed['Mordred']}"
                    case "Loyal Servant":
                        role_info = "You are a Loyal Servant for the good team."
                    case unexpected:
                        raise RuntimeError(
                            f"Invalid role in game state. Saw {unexpected}"
                        )

                player_info = f"Your name is {name}."  # and your secret ID is {id}."
                tasks[name] = tg.create_task(
                    self.initialize_player(player_info + role_info, name)
                )

        self.agent_sessions = {name: t.result() for name, t in tasks.items()}
    
    async def initialize_player(self, prompt: str, name: str):
        opts = ClaudeAgentOptions(
            tools=[],  # Removes all built-in tools (Bash, Read, Write, etc.)
            allowed_tools=["StructuredOutput"],  # Auto-approves only schema validation
            permission_mode="dontAsk",  # Auto-denies any other tool calls
            mcp_servers={},  # Ensures no external MCP tools are attached
            setting_sources=[],
        )
        async with ClaudeSDKClient(opts) as client:
            await client.query(prompt=prompt)
            async for msg in client.receive_response():
                if isinstance(msg, ResultMessage):
                    print("-" * 30)
                    print("Name")
                    print()
                    print(msg.result)
                    print("-" * 30)
                    return msg.session_id


    async def discuss(self, turnMax: int):
        # agents are already intialized, refer to them by session ID, give them the directive, and only let them respond in structured output
        transcripts = {} #indexed by sessionID

        for i in range(turnMax):
            self.mBoard.clear()
            prompt = f"This is turn {i} of {turnMax} of the discussion, respond with your message that you wish all the agents to hear, or you can elect to pass by filling out the done_speaking portion to True in the given tool. Your personal transcript with your secret key (player ID) as your delimiter of what everyone said last round:"
            async with asyncio.TaskGroup() as tg:
                for pID in [*self.player_ids]:
                    sessionID = self.agent_sessions[self.player_ids[pID]]
                    if i == 0:
                        tg.create_task(self.discussionQuery(prompt + "None yet: this is the first round.", sessionID, pID))
                    else:  
                        tg.create_task(self.discussionQuery(prompt + transcripts[pID], sessionID, pID))

            for pID in self.player_ids:
                counter = 0
                if self.mBoard.dSpeaking[pID] == True:
                    counter += 1
            if counter == self.num_players:
                break
                
            for pID in self.player_ids:
                transcripts[pID] = self.mBoard.compileTranscript(pID)
            print(list(transcripts.values())[0])  
    
    async def discussionQuery(self, prompt: str, session_id: str, playerID: str):
        async for message in query(
            prompt=prompt,
                    options=ClaudeAgentOptions(
                        resume = session_id,
                        allowed_tools=["StructuredOutput"],
                    ),
        ):
            if isinstance(message, ResultMessage) and message.subtype == "success":
                self.mBoard.uploadMessage(playerID, Discuss.model_validate(message.structured_output))




        
async def main():
    cd = Conductor(3)
    await cd.setup_players()
    await cd.discuss(4)
    


if __name__ == "__main__":
    asyncio.run(main())
