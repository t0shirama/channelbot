import json
import os

STORAGE_FILE = "channels.json"


class Storage:
    def __init__(self):
        self._load()

    def _load(self):
        if os.path.exists(STORAGE_FILE):
            with open(STORAGE_FILE, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        else:
            self.data = {"channels": []}

    def _save(self):
        with open(STORAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def add_channel(self, username: str) -> bool:
        username = username.lower().lstrip("@")
        if username in self.data["channels"]:
            return False
        self.data["channels"].append(username)
        self._save()
        return True

    def remove_channel(self, username: str) -> bool:
        username = username.lower().lstrip("@")
        if username not in self.data["channels"]:
            return False
        self.data["channels"].remove(username)
        self._save()
        return True

    def get_channels(self) -> list:
        return self.data["channels"]
