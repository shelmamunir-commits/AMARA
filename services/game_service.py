from typing import Any, Dict, Optional

from content.game_content import (
    QUEST_REQUIREMENTS,
    QUEST_REWARD_COINS,
    QUEST_REWARD_XP,
)
from models.emergency_report import SilentEmergencyAlert
from models.support_partner import LocationCoordinate
from services.security_manager import AmaraSessionController
from services.storage_handler import GameSaveStore


class GameState:
    def __init__(self):
        self.map_name: str = "village"
        self.player_x: float = 900.0
        self.player_y: float = 720.0
        self.inventory: Dict[str, int] = {"milk": 0, "wheat": 0, "bread": 1}
        self.coins: int = 120
        self.gems: int = 3
        self.level: int = 1
        self.xp: int = 0
        self.day: int = 1
        self.quest_stage: str = "not_started"
        self.npc_trust: Dict[str, int] = {"pak_rt": 0, "bu_warung": 0, "sari": 0}
        self.flags: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "map_name": self.map_name,
            "player_x": self.player_x,
            "player_y": self.player_y,
            "inventory": dict(self.inventory),
            "coins": self.coins,
            "gems": self.gems,
            "level": self.level,
            "xp": self.xp,
            "day": self.day,
            "quest_stage": self.quest_stage,
            "npc_trust": dict(self.npc_trust),
            "flags": dict(self.flags),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameState":
        state = cls()
        state.map_name = str(data.get("map_name", "village"))
        state.player_x = float(data.get("player_x", 900.0))
        state.player_y = float(data.get("player_y", 720.0))
        inventory = data.get("inventory", {})
        if isinstance(inventory, dict):
            state.inventory = {
                "milk": int(inventory.get("milk", 0)),
                "wheat": int(inventory.get("wheat", 0)),
                "bread": int(inventory.get("bread", 1)),
            }
        state.coins = int(data.get("coins", 120))
        state.gems = int(data.get("gems", 3))
        state.level = int(data.get("level", 1))
        state.xp = int(data.get("xp", 0))
        state.day = int(data.get("day", 1))
        state.quest_stage = str(data.get("quest_stage", "not_started"))
        trust = data.get("npc_trust", {})
        if isinstance(trust, dict):
            state.npc_trust = {
                "pak_rt": int(trust.get("pak_rt", 0)),
                "bu_warung": int(trust.get("bu_warung", 0)),
                "sari": int(trust.get("sari", 0)),
            }
        flags = data.get("flags", {})
        if isinstance(flags, dict):
            state.flags = dict(flags)
        return state


class DisguisedGameService:
    def __init__(self, controller: AmaraSessionController, storage_dir: str = "data"):
        self.controller = controller
        self.save_store = GameSaveStore(storage_dir)
        self.state = GameState()

    def new_game(self) -> GameState:
        self.state = GameState()
        return self.state

    def has_save(self) -> bool:
        return self.save_store.exists()

    def save(self) -> None:
        self.save_store.save(self.state.to_dict())

    def load(self) -> bool:
        data = self.save_store.load()
        if not data:
            return False
        self.state = GameState.from_dict(data)
        return True

    def add_progress(self, coins_gain: int = 0, xp_gain: int = 0) -> bool:
        self.state.coins += coins_gain
        self.state.xp += xp_gain
        leveled_up = False
        while self.state.xp >= 100:
            self.state.xp -= 100
            self.state.level += 1
            self.state.gems += 3
            leveled_up = True
        return leveled_up

    def collect_milk(self, amount: int = 1) -> int:
        self.state.inventory["milk"] += amount
        return self.state.inventory["milk"]

    def collect_wheat(self, amount: int = 1) -> int:
        self.state.inventory["wheat"] += amount
        return self.state.inventory["wheat"]

    def start_quest(self) -> bool:
        if self.state.quest_stage == "not_started":
            self.state.quest_stage = "started"
            self.state.npc_trust["pak_rt"] += 1
            return True
        return False

    def quest_ready(self) -> bool:
        if self.state.quest_stage != "started":
            return False
        return all(
            self.state.inventory.get(item, 0) >= amount
            for item, amount in QUEST_REQUIREMENTS.items()
        )

    def complete_quest(self) -> Optional[Dict[str, int]]:
        if not self.quest_ready():
            return None
        for item, amount in QUEST_REQUIREMENTS.items():
            self.state.inventory[item] -= amount
        self.state.quest_stage = "completed"
        self.state.npc_trust["bu_warung"] += 1
        self.add_progress(coins_gain=QUEST_REWARD_COINS, xp_gain=QUEST_REWARD_XP)
        self.save()
        return {"coins": QUEST_REWARD_COINS, "xp": QUEST_REWARD_XP}

    def advance_day(self) -> int:
        self.state.day += 1
        return self.state.day

    def authenticate_journal(self, pin: str) -> Dict[str, str]:
        status = self.controller.process_pin_entry(pin)
        if status == "PRIMARY_ACCESS":
            return {"mode": "SAFE_ROOM", "status": status}
        if status == "DURESS_TRIGGERED":
            return {"mode": "DECOY", "status": status}
        return {"mode": "INVALID", "status": status}

    def simulate_sos(self) -> Dict[str, Any]:
        alert = SilentEmergencyAlert(
            location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
            simulated=True,
        )
        return self.controller.submit_report(alert)

    def quest_status_text(self) -> str:
        if self.state.quest_stage == "not_started":
            return "Cari Pak RT di balai desa."
        if self.state.quest_stage == "completed":
            return "Selesai: pasar desa kembali hidup."
        wheat = self.state.inventory.get("wheat", 0)
        milk = self.state.inventory.get("milk", 0)
        return "Kumpulkan {}/{} gandum dan {}/{} susu.".format(
            min(wheat, QUEST_REQUIREMENTS["wheat"]),
            QUEST_REQUIREMENTS["wheat"],
            min(milk, QUEST_REQUIREMENTS["milk"]),
            QUEST_REQUIREMENTS["milk"],
        )

    def inventory_text(self) -> str:
        inventory = self.state.inventory
        return "Tas: {} susu | {} gandum | {} roti".format(
            inventory.get("milk", 0),
            inventory.get("wheat", 0),
            inventory.get("bread", 0),
        )
