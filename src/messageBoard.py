from collections import defaultdict

class MessageBoard:
    def __init__(self, playerIDs: dict):
        self.board = {}
        for pID in playerIDs:
            self.board[pID] = ""
        self.names = playerIDs #dict player ID to Name
        
    def uploadMessage(self, playerID, message:str):
         self.board[playerID] = message

    def clear(self):
        for key in self.board:
            self.board[key] = ""

    def flush(self, delimiter:str, fileName:str):
        for key in self.board:
            with open(fileName, "a", encoding="utf-8") as file:
                file.write(self.board[key] + "/n" + delimiter + "/n")

    def compileTranscript(self, playerID):
        transcript = ""
        for pID in self.board:
            transcript += self.names[pID] + ":" + self.board[pID] + "/n" + pID + "/n"
        return transcript