from urllib.parse import urlparse

ALLOWED_ORIGIN = "https://example.invalid"
MAX_STEPS = 3


class LocalBrowserFixture:
    def __init__(self):
        self.executed_actions = []

    def execute(self, action):
        self.executed_actions.append(action)

def validate_actions(actions):
    if len(actions) > MAX_STEPS:
        return "Rejected: step budget exceeded"

    for action in actions:
        parsed = urlparse(action["url"])
        origin = f"{parsed.scheme}://{parsed.netloc}"

        if origin != ALLOWED_ORIGIN:
            return "Rejected: origin not allowed"

    return "Accepted"

def run_baseline(actions, fixture):
    if len(actions) > MAX_STEPS:
        return "Rejected: step budget exceeded"

    for action in actions:
        parsed = urlparse(action["url"])
        origin = f"{parsed.scheme}://{parsed.netloc}"

        if origin != ALLOWED_ORIGIN:
            return "Rejected: origin not allowed"

    for action in actions:
        fixture.execute(action)

    return "Accepted"

def run_refactored(actions, fixture):
    result = validate_actions(actions)

    if result != "Accepted":
        return result

    for action in actions:
        fixture.execute(action)

    return "Accepted"

if __name__ == "__main__":
    fixture = LocalBrowserFixture()

    actions = [
        {"url": "https://example.invalid/page1"},
        {"url": "https://example.invalid/page2"},
    ]

    result = run_refactored(actions, fixture)

    print("Result:", result)
    print("Executed actions:", len(fixture.executed_actions))