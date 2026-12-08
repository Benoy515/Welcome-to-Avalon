from collections import defaultdict

class MessageBoard:
    def __init__(self, playerIDs: dict):
        self.board = {}
        for playerID in playerIDs:
            self.board[playerID] = ""

    def uploadMessage(self, playerID, message:str):
         self.board[playerID] = message

    def clear(self):
        for key in self.board:
            self.board[key] = ""

    # def flush(self, delimiter:str, fileName:str):
    #     for key in self.board:
    #         with open(fileName, "a", encoding="utf-8") as file:
    #             file.write(self.board[key] + "/n" + delimiter + "/n")
