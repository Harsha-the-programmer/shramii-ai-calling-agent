"""A pretend phone line. It replaces real telephony and keeps the transcript."""


class Phone:
    """Plays a list of prepared customer replies. None means silence (no answer)."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.transcript = []

    def say(self, text):
        print(f"  SYSTEM:   {text}")
        self.transcript.append({"speaker": "system", "text": text})

    def listen(self):
        reply = self.get_reply()
        print(f"  CUSTOMER: {reply if reply is not None else '(no answer)'}")
        self.transcript.append({"speaker": "customer", "text": reply})
        return reply

    def get_reply(self):
        return self.replies.pop(0) if self.replies else None


class KeyboardPhone(Phone):
    """You type the customer's replies. Press Enter on an empty line for no answer."""

    def __init__(self):
        super().__init__([])

    def get_reply(self):
        return input("  (type the customer's reply) > ").strip() or None
