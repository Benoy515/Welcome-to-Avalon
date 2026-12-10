from collections import defaultdict

from src.structured_outputs import Discuss


class MessageBoard:
    def __init__(self, playerIDs: dict):
        self.board = {}
        self.dSpeaking = {}
        for pID in playerIDs:
            self.board[pID] = ""
            self.dSpeaking[pID] = False
        self.names = playerIDs  # dict player ID to Name

    def uploadMessage(self, playerID, message: Discuss):
        if message.done_speaking == True:
            self.dSpeaking[playerID] = True
        else:
            self.board[playerID] = message.contribution

    def clear(self):
        for key in self.board:
            self.board[key] = ""
            self.dSpeaking[key] = False

    def flush(self, delimiter: str, fileName: str):
        for key in self.board:
            with open(fileName, "a", encoding="utf-8") as file:
                file.write(self.board[key] + "\n" + delimiter + "\n")

    def compileTranscript(self, playerID):
        transcript = ""
        for pID in self.board:
            transcript += (
                self.names[pID] + ":" + self.board[pID] + "\n" + str(pID) + "\n"
            )
        return transcript
