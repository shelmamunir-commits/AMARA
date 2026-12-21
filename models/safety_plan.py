from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from exceptions.amara_exceptions import SafetyPlanValidationError
from models.base_report import BaseReport


@dataclass
class TrustedContact:
    name: str
    phone: str
    relation: str = ""
    is_primary: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "phone": self.phone,
            "relation": self.relation,
            "is_primary": self.is_primary,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrustedContact":
        return cls(
            name=str(data.get("name", "")),
            phone=str(data.get("phone", "")),
            relation=str(data.get("relation", "")),
            is_primary=bool(data.get("is_primary", False)),
        )

    def label(self) -> str:
        suffix = f" ({self.relation})" if self.relation else ""
        return f"{self.name}{suffix} - {self.phone}"


@dataclass
class SafetyPlan:
    contacts: List[TrustedContact] = field(default_factory=list)
    safe_places: List[str] = field(default_factory=list)
    documents: List[str] = field(default_factory=list)
    code_word: str = ""
    notes: str = ""
    updated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def is_complete(self) -> bool:
        return bool(self.contacts or self.safe_places or self.documents or self.code_word or self.notes)

    def validate(self) -> bool:
        if not self.is_complete():
            raise SafetyPlanValidationError()
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contacts": [contact.to_dict() for contact in self.contacts],
            "safe_places": list(self.safe_places),
            "documents": list(self.documents),
            "code_word": self.code_word,
            "notes": self.notes,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SafetyPlan":
        contacts = [
            TrustedContact.from_dict(item)
            for item in data.get("contacts", [])
            if isinstance(item, dict)
        ]
        safe_places = [str(item) for item in data.get("safe_places", []) if str(item).strip()]
        documents = [str(item) for item in data.get("documents", []) if str(item).strip()]
        return cls(
            contacts=contacts,
            safe_places=safe_places,
            documents=documents,
            code_word=str(data.get("code_word", "")),
            notes=str(data.get("notes", "")),
            updated_at=str(data.get("updated_at", "")),
        )

    def summary(self) -> str:
        return "{} kontak, {} tempat aman, {} dokumen".format(
            len(self.contacts),
            len(self.safe_places),
            len(self.documents),
        )


class SafetyPlanReport(BaseReport):
    def __init__(self, plan: SafetyPlan):
        super().__init__(reporter_alias="RENCANA_AMAN")
        self.plan = plan

    def validate(self) -> bool:
        return self.plan.validate()

    def execute_protocol(self) -> dict:
        self.validate()
        self.mark_as_encrypted()
        return {
            "report_id": self.report_id,
            "type": "SAFETY_PLAN",
            "timestamp": self.created_at,
            "plan": self.plan.to_dict(),
            "encrypted": self.is_encrypted,
        }
