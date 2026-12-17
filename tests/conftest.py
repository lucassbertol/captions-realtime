import os

# GUI tests never open windows on the user's screen (and don't depend on a window manager)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
