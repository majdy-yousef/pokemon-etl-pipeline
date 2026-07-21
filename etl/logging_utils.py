import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


class Logger(logging.Logger):
    def __init__(self, name, log_file):
        self.name = name
        self.log_file = log_file
        # Initialize the base Logger class with a name and default logging level
        super().__init__(name, logging.INFO)

        if not self.handlers:
            # Define a common log message format
            formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

            # Ensure the log directory exists in fresh environments such as CI runners.
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)

            # File handler: logs all messages (DEBUG and above) to the log file
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            self.addHandler(file_handler)

        # Set timestamp to Berlin timezone for all log entries
        berlin = ZoneInfo("Europe/Berlin")
        logging.Formatter.converter = lambda *args: datetime.now(berlin).timetuple()

    def separator(self):
        # Write a visual separator line to improve readability in log files
        self.info("_" * 100)
