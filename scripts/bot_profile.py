"""Apply and verify the localized Teleframe profile. Run as python -m scripts.bot_profile."""
import getpass
import json
import os
from urllib.request import Request, urlopen

from backend.bot_text import EN, RU


def configure(token):
    def api(method, **params):
        request = Request(f"https://api.telegram.org/bot{token}/{method}",
                          json.dumps(params).encode(), {"Content-Type":"application/json"})
        try:
            with urlopen(request, timeout=15) as response:
                return json.load(response)["result"]
        except (OSError, ValueError, KeyError):
            raise SystemExit(f"Telegram request failed: {method}") from None

    if api("getMe")["username"].lower() != "teleframeapp":
        raise SystemExit("Unexpected bot account")
    for code, labels in (("", EN), ("en", EN), ("ru", RU)):
        for method, field in (("MyDescription","description"), ("MyShortDescription","short_description"),
                              ("MyCommands","commands")):
            def current():
                data = api("get"+method, language_code=code)
                return data if field == "commands" else data[field]
            previous = current()
            value = labels[field]
            if field == "commands":
                value = [{"command":name,"description":desc} for name,desc in value.items()]
                value.extend(c for c in previous if c["command"] not in labels[field])
            if previous != value:
                api("set"+method, language_code=code, **{field:value})
                if current() != value:
                    raise SystemExit(f"Verification failed: {code} {field}")
            print(code or "default", field, "OK", flush=True)


if __name__ == "__main__":
    configure(os.getenv("TELEGRAM_BOT_TOKEN") or getpass.getpass("Bot token: "))
