"""A detective game: a webhook signature is refused, and there are six possible reasons.

uv run python scripts/mystery.py             # a random case
uv run python scripts/mystery.py --case 3    # the same case for two players
"""

import argparse
import hashlib
import hmac
import random
import time
from dataclasses import dataclass

SECRET = "blue-kettle-42"
BODY = '{"event":"order.paid","amount":4200}'

SUSPECTS = {
    "wrong secret": "the receiver uses the secret of another webhook",
    "copied space": "the secret was pasted with a space at the end",
    "rewritten body": "a proxy parsed the JSON and wrote it again",
    "lost header": "a proxy removed the signature header",
    "old delivery": "the request is an hour old, perhaps replayed",
    "all fine": "nothing is wrong, the signature is valid",
}


@dataclass
class Case:
    answer: str
    headers: dict[str, str]
    body: str
    configured_secret: str
    age: int

    def clues(self) -> dict[str, str]:
        header = self.headers.get("X-Signature", "")
        signed = f"{self.headers['X-Timestamp']}.{self.body}".encode()
        expected = hmac.new(self.configured_secret.encode(), signed, hashlib.sha256).hexdigest()
        return {
            "Read the headers": "\n".join(f"{k}: {v[:24]}" for k, v in self.headers.items()),
            "Compare the signatures": f"sent       {header[:24] or '(none)'}\nexpected   {expected[:24]}",
            "Look at the raw body": f"{self.body}\n{len(self.body)} bytes",
            "Ask the sender what was signed": f"{BODY}\n{len(BODY)} bytes",
            "Look at the configured secret": f"[{self.configured_secret}]",
            "Ask the sender for the secret": f"[{SECRET}]",
            "Look at the clock": f"the request was signed {self.age} seconds ago",
        }


def make_case(number: int) -> Case:
    answer = random.Random(number).choice(list(SUSPECTS))
    age = 3600 if answer == "old delivery" else 2
    timestamp = str(int(time.time()) - age)
    signed = f"{timestamp}.{BODY}".encode()
    signature = hmac.new(SECRET.encode(), signed, hashlib.sha256).hexdigest()
    headers = {"Content-Type": "application/json", "X-Timestamp": timestamp}
    if answer != "lost header":
        headers["X-Signature"] = signature
    body = BODY.replace(":", ": ").replace(",", ", ") if answer == "rewritten body" else BODY
    secret = {"wrong secret": "red-teapot-17", "copied space": SECRET + " "}.get(answer, SECRET)
    return Case(answer, headers, body, secret, age)


def choose(options: list[str], prompt: str) -> int | None:
    for number, option in enumerate(options, 1):
        print(f"  {number}  {option}")
    reply = input(prompt).strip()
    return int(reply) - 1 if reply.isdigit() and 0 < int(reply) <= len(options) else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", type=int, default=random.randrange(1000))
    case = make_case(parser.parse_args().case)
    clues = case.clues()
    names = [*clues, "I know what it is"]
    used = 0
    print('\nSomebody calls: "Your endpoint refuses our webhook. Can you have a look?"\n')
    while True:
        choice = choose(names, "> ")
        if choice is None:
            continue
        if choice == len(clues):
            break
        used += 1
        print(f"\n{clues[names[choice]]}\n")
    guess = choose([f"{name}: {why}" for name, why in SUSPECTS.items()], "What is it? ")
    right = guess is not None and list(SUSPECTS)[guess] == case.answer
    print(f"\n{'Right' if right else 'Not this time'}. It was '{case.answer}'. Clues used: {used}")


if __name__ == "__main__":
    main()
