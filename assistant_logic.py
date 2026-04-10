import datetime
import random
import re
import subprocess
import threading
import time
import webbrowser
from urllib.parse import quote_plus

memory = {}
last_command = ""

personality_responses = [
    "Sure, I'm on it.",
    "Of course. Let me handle that.",
    "Right away.",
    "Consider it done.",
]

FALLBACK_RESPONSE = "I'm not sure how to help with that yet, but I'm learning new things every day."


def set_alarm(seconds):
    def alarm_worker():
        time.sleep(max(1, seconds))
        print("Alarm! Time's up!")

    thread = threading.Thread(target=alarm_worker, daemon=True)
    thread.start()


def _safe_calculate(expression):
    normalized = expression.replace("x", "*").strip()
    if not normalized or not re.fullmatch(r"[0-9+\-*/%.() ]+", normalized):
        raise ValueError("Unsupported expression")
    return eval(normalized, {"__builtins__": {}}, {})


def _run_process(command):
    try:
        subprocess.Popen(command)
        return True
    except Exception:
        return False


def add_personality(response):
    return f"{random.choice(personality_responses)} {response}"


def _remember_last_command(command_text):
    global last_command
    last_command = command_text


def _repeat_last_command():
    if not last_command:
        return add_personality("I do not have a previous command to repeat yet.")
    return assistant(last_command, from_repeat=True)


def assistant(text, from_repeat=False):
    if not isinstance(text, str) or not text.strip():
        return add_personality("Please enter a valid command.")

    text = text.lower().strip()

    try:
        if "do it again" in text:
            return _repeat_last_command()

        if not from_repeat:
            _remember_last_command(text)

        if "my name is" in text:
            name = text.split("my name is", 1)[-1].strip().title()
            if not name:
                return add_personality("I did not catch your name clearly.")
            memory["name"] = name
            return add_personality(f"Nice to meet you, {name}. I will remember that.")

        if "what is my name" in text or "what's my name" in text:
            name = memory.get("name", "unknown")
            return add_personality(f"Your name is {name}.")

        if "sad" in text:
            return add_personality("I'm here for you. Want me to play some music for you?")

        if "happy" in text:
            return add_personality("That's wonderful to hear.")

        if "tired" in text:
            return add_personality("You should take some rest. I can set an alarm if needed.")

        if "hello" in text or text == "hi" or text.startswith("hi "):
            name = memory.get("name", "")
            if name:
                return add_personality(f"Hello {name}! How can I assist you today?")
            return add_personality("Hello! How can I assist you today?")

        if "play music" in text or text.startswith("play "):
            try:
                import pywhatkit

                query = text.replace("play music", "", 1).strip()
                if not query:
                    query = text.replace("play", "", 1).strip() or "relaxing music"
                pywhatkit.playonyt(query)
                return add_personality(f"Playing {query} on YouTube for you. Let me know if you want something different.")
            except Exception:
                return add_personality("I could not play music right now, but I can try something else for you.")

        if "google" in text and "search" not in text:
            webbrowser.open("https://google.com")
            return add_personality("Opening Google for you. Let me know if you need anything else.")

        if "youtube" in text:
            webbrowser.open("https://youtube.com")
            return add_personality("Opening YouTube for you. I am ready for your next request.")

        if "notepad" in text or text == "note" or "open note" in text:
            if _run_process("notepad"):
                return add_personality("Opening Notepad for you. You can start writing whenever you're ready.")
            return add_personality("I could not open Notepad just now.")

        if "search" in text:
            query = text.replace("search", "", 1).strip() or text
            webbrowser.open(f"https://google.com/search?q={quote_plus(query)}")
            return add_personality(f"Searching Google for {query}. I hope this helps.")

        if "time" in text:
            return add_personality(f"The current time is {datetime.datetime.now().strftime('%H:%M')}.")

        if "date" in text:
            return add_personality(f"Today's date is {datetime.datetime.today().date()}.")

        if "calculate" in text:
            expr = text.replace("calculate", "", 1).strip()
            return add_personality(f"The answer is {_safe_calculate(expr)}.")

        if "alarm" in text:
            numbers = re.findall(r"\d+", text)
            if numbers:
                seconds = int(numbers[0]) * 60
                set_alarm(seconds)
                return add_personality(f"Alarm set for {numbers[0]} minutes. I will remind you when the time is up.")
            set_alarm(10)
            return add_personality("Alarm set for 10 seconds. I will remind you shortly.")

        if "shutdown" in text:
            if _run_process(["shutdown", "/s", "/t", "5"]):
                return add_personality("Shutting down the system for you. Please save anything important.")
            return add_personality("I could not start shutdown.")

        if "restart" in text:
            if _run_process(["shutdown", "/r", "/t", "5"]):
                return add_personality("Restarting the system for you. I will be ready again shortly.")
            return add_personality("I could not start restart.")

        return FALLBACK_RESPONSE
    except Exception:
        return FALLBACK_RESPONSE
