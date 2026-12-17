import ctypes

from rxcascade.gui import main

if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # Windows'ta net yazı
    except Exception:  # noqa: BLE001
        pass
    main()
