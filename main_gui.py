from services.security_manager import AmaraSessionController
from gui.village_gui import AmaraVillageApp


def main():
    controller = AmaraSessionController(primary_pin="250826", duress_pin="911911")
    app = AmaraVillageApp(controller)
    app.mainloop()


if __name__ == "__main__":
    main()