import asyncio
import uuid
from collections import defaultdict
from random import shuffle
from tkinter import Message

from anthropic import Anthropic
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    query,
)

from .messageBoard import MessageBoard
from .structured_outputs import (
    TEAM_SIZE_TO_MODEL,
    Assasinate,
    Discuss,
    RoundInfo,
    RoundResult,
    Vote,
)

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
        self.player_roles_reversed: dict[str, list[str]] = defaultdict(list)
        for player in self.players:
            self.player_roles_reversed[self.player_roles[player]].append(player)

        self.round_log = [
            RoundInfo(RoundResult.EMPTY, set(), i, 0, 0) for i in [3, 4, 4, 5, 5]
        ]
        self.round_num = 0

        self.mBoard = MessageBoard(self.player_ids)

    async def game_loop(self):
        captain_counter = 0
        for i, round in enumerate(self.round_log):
            captain = self.players[captain_counter]
            team = await self.choose_team(captain, round.player_count)
            await self.discuss(10, team)
            for team_choosing_attempt in range(3):
                result = await self.vote_on_team(captain, team)
                captain_counter += 1
                if result:
                    break
            else:
                print("You passed too many times: evil people win.")
                break

            await self.run_mission(team, i + 1)
            if len([r for r in self.round_log if r.result == RoundResult.PASS]) >= 3:
                print("Good guys win!")
                break
            if len([r for r in self.round_log if r.result == RoundResult.FAIL]) >= 3:
                print("Bad guys win :(")
                break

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

    async def initialize_player(self, prompt: str, name: str) -> str:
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
                    print(msg.result)
                    print("-" * 30)
                    return msg.session_id
        raise RuntimeError("Did not succeed in agent call on initialization.")

    async def run_mission(self, members: list[str], mission_number: int):
        async with asyncio.TaskGroup() as tg:
            tasks = {}
            for agent_name in members:
                tasks[agent_name] = tg.create_task(
                    self.vote("Vote negative if your name starts with R.", agent_name)
                )
        votes = {name: t.result() for name, t in tasks.items()}
        good_count = list(votes.values()).count(True)
        evil_count = list(votes.values()).count(False)
        self.round_log[mission_number - 1] = RoundInfo(
            RoundResult.PASS
            if evil_count <= (mission_number == 4)
            else RoundResult.FAIL,
            set(members),
            len(members),
            good_count,
            evil_count,
        )

    async def vote_on_team(self, captain: str, team: list[str]) -> bool:
        voters = [name for name in self.players if name != captain]
        async with asyncio.TaskGroup() as tg:
            tasks = {}
            for agent_name in voters:
                tasks[agent_name] = tg.create_task(
                    self.vote(
                        f"Vote to approve or deny this team: [{', '.join(team)}]",
                        agent_name,
                    )
                )
        votes = {name: t.result() for name, t in tasks.items()}
        ayes = list(votes.values()).count(True) + 1
        nays = list(votes.values()).count(False)

        return ayes >= nays

    async def vote(self, prompt: str, name: str) -> bool:
        opts = ClaudeAgentOptions(
            allowed_tools=["StructuredOutput"],
            resume=self.agent_sessions[name],
            output_format={
                "type": "json_schema",
                "schema": Vote.model_json_schema(),
            },
        )
        async with ClaudeSDKClient(opts) as client:
            await client.query(prompt=prompt)
            async for msg in client.receive_messages():
                if isinstance(msg, ResultMessage):
                    if msg.is_error or msg.structured_output is None:
                        raise RuntimeError(f"no structured output: {msg.subtype}")
                    return Vote.model_validate(msg.structured_output).affirmative
        raise RuntimeError("Did not succeed in agent call on vote.")

    async def choose_team(self, name: str, team_size: int) -> list[str]:
        ChooseTeamModel = TEAM_SIZE_TO_MODEL[team_size]
        opts = ClaudeAgentOptions(
            allowed_tools=["StructuredOutput"],
            resume=self.agent_sessions[name],
            output_format={
                "type": "json_schema",
                "schema": ChooseTeamModel.model_json_schema(),
            },
        )
        async with ClaudeSDKClient(opts) as client:
            await client.query(
                prompt=f"Choose a team of size {team_size} to go on the next mission. You may pick yourself."
            )
            async for msg in client.receive_messages():
                if isinstance(msg, ResultMessage):
                    if msg.is_error or msg.structured_output is None:
                        raise RuntimeError(f"no structured output: {msg.subtype}")
                    return ChooseTeamModel.model_validate(msg.structured_output).team  # type: ignore
        raise RuntimeError("Did not succeed in agent call on vote.")

    async def assasinate(self, name: str) -> str:
        opts = ClaudeAgentOptions(
            allowed_tools=["StructuredOutput"],
            resume=self.agent_sessions[name],
            output_format={
                "type": "json_schema",
                "schema": Assasinate.model_json_schema(),
            },
        )
        async with ClaudeSDKClient(opts) as client:
            await client.query(prompt="Choose who you pick as Merlin to assasinate.")
            async for msg in client.receive_messages():
                if isinstance(msg, ResultMessage):
                    if msg.is_error or msg.structured_output is None:
                        raise RuntimeError(f"no structured output: {msg.subtype}")
                    return Assasinate.model_validate(msg.structured_output).target
        raise RuntimeError("Did not succeed in agent call on vote.")

    async def discuss(self, turnMax: int, team: list[str]):
        # agents are already intialized, refer to them by session ID, give them the directive, and only let them respond in structured output
        transcripts = {}  # indexed by sessionID

        for i in range(turnMax):
            self.mBoard.clear()
            prompt = f"This is turn {i} of {turnMax} of the discussion, respond with your message that you wish all the players to hear, or you can elect to pass by filling out the done_speaking portion to True in the given tool. Your personal transcript with your secret key (player ID) as your delimiter of what everyone said last round. This rounds team is [{', '.join(team)}]"
            async with asyncio.TaskGroup() as tg:
                for pID in [*self.player_ids]:
                    sessionID = self.agent_sessions[self.player_ids[pID]]
                    if i == 0:
                        tg.create_task(
                            self.discussionQuery(
                                prompt + "None yet: this is the first round.",
                                sessionID,
                                pID,
                            )
                        )
                    else:
                        tg.create_task(
                            self.discussionQuery(
                                prompt + transcripts[pID], sessionID, pID
                            )
                        )

            counter = 0
            for pID in self.player_ids:
                if self.mBoard.dSpeaking[pID] == True:
                    counter += 1
            if counter == self.num_players:
                break

            for pID in self.player_ids:
                transcripts[pID] = self.mBoard.compileTranscript(pID)
            print(list(transcripts.values())[0])

    async def discussionQuery(self, prompt: str, session_id: str, playerID):
        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                resume=session_id,
                allowed_tools=["StructuredOutput"],
                output_format={
                    "type": "json_schema",
                    "schema": Discuss.model_json_schema(),
                },
            ),
        ):
            if isinstance(message, ResultMessage):
                if message.is_error or message.structured_output is None:
                    raise RuntimeError(f"no structured output: {message.subtype}")

                self.mBoard.uploadMessage(
                    playerID, Discuss.model_validate(message.structured_output)
                )


async def main():
    cd = Conductor(4)
    await cd.setup_players()
    print("*" * 30)
    print(cd.players)
    print("\n\n\n")
    await cd.game_loop()


if __name__ == "__main__":
    asyncio.run(main())
