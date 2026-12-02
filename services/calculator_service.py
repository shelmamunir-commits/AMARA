from services.security_manager import AmaraSessionController


class DisguisedCalculatorService:
    """Engine kalkulator samaran yang merutekan input matematika vs PIN rahasia."""

    def __init__(self, controller: AmaraSessionController):
        self.controller = controller

    def evaluate_input(self, expression: str) -> dict:
        cleaned = expression.strip()

        # Cek apakah input merupakan 6 digit angka (potensi PIN)
        if cleaned.isdigit() and len(cleaned) == 6:
            auth_status = self.controller.process_pin_entry(cleaned)
            if auth_status == "PRIMARY_ACCESS":
                return {"mode": "AMARA_HOME", "display": "0"}
            elif auth_status == "DURESS_TRIGGERED":
                # Tetap tampilkan hasil kalkulator normal agar pelaku tidak curiga
                return {"mode": "DURESS_SILENT", "display": cleaned}

        # Jalankan kalkulasi matematika biasa jika bukan PIN
        try:
            allowed_chars = set("0123456789+-*/.() ")
            if not set(cleaned).issubset(allowed_chars):
                return {"mode": "CALCULATOR", "display": "Error"}
            result = eval(cleaned, {"__builtins__": None}, {})
            return {"mode": "CALCULATOR", "display": str(result)}
        except Exception:
            return {"mode": "CALCULATOR", "display": "Error"}