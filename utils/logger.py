from pathlib import Path
from datetime import datetime


class Logger:
    def __init__(self, logfile="auto", script="partial_auth_atomicity_test"):
        if logfile == "auto":
            folder = Path("logs") / script
            folder.mkdir(parents=True, exist_ok=True)
            logfile = folder / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.log"
        self.logfile = Path(logfile)
        self.logfile.parent.mkdir(parents=True, exist_ok=True)

    def log(self, state, action, req, resp, result):
        line = f"{state} | {action} | REQ: {req} | RESP: {resp} | RESULT: {result}\n"
        with self.logfile.open("a", encoding="utf-8") as f:
            f.write(line)
