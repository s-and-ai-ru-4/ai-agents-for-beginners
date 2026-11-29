import re

TEMPLATE = (
    "You are a helpful study assistant.\n"
    "The student name is {name}.\n"
    "The topic is {topic}.\n"
    "Help the student understand the topic."
)

ALLOWED_KEYS = {"name", "topic"}
PLACEHOLDER_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def render_template(template, data):
    missing = ALLOWED_KEYS - data.keys()
    unknown = data.keys() - ALLOWED_KEYS

    if missing:
        raise ValueError(f"Missing keys: {missing}")

    if unknown:
        raise ValueError(f"Unknown keys: {unknown}")

    template_keys = set(PLACEHOLDER_PATTERN.findall(template))
    unknown_template_keys = template_keys - ALLOWED_KEYS

    if unknown_template_keys:
        raise ValueError(f"Unknown template keys: {unknown_template_keys}")

    def replace(match):
        key = match.group(1)
        return str(data[key])

    return PLACEHOLDER_PATTERN.sub(replace, template)


def basic_render(data):
    return TEMPLATE.format_map(data)


def required_validation_render(data):
    missing = ALLOWED_KEYS - data.keys()

    if missing:
        raise ValueError(f"Missing required keys: {missing}")

    return TEMPLATE.format_map(data)


def strict_render(data):
    return render_template(TEMPLATE, data)


def main():
    fixtures = {
        "normal": {"name": "Aarav", "topic": "Python"},
        "missing_topic": {"name": "Aarav"},
        "extra_key": {"name": "Aarav", "topic": "Python", "age": 18},
        "literal_braces": {"name": "{admin}", "topic": "Python {loops}"},
    }

    configurations = {
        "Basic substitution": basic_render,
        "Required validation": required_validation_render,
        "Strict validation": strict_render,
    }

    # Expected behavior for every configuration:
    # accept valid input, reject missing and unknown data,
    # and preserve literal braces inside user values.
    expected = {
        "normal": True,
        "missing_topic": False,
        "extra_key": False,
        "literal_braces": True,
    }

    for config_name, renderer in configurations.items():
        correct = 0

        for case_name, data in fixtures.items():
            try:
                output = renderer(data)
                actual_success = True

                if case_name == "normal":
                    actual_success = (
                        "Aarav" in output and "Python" in output
                    )

                elif case_name == "literal_braces":
                    actual_success = (
                        "{admin}" in output and "{loops}" in output
                    )

            except (KeyError, ValueError):
                actual_success = False

            if actual_success == expected[case_name]:
                correct += 1

        total = len(fixtures)
        rate = correct / total * 100

        print(
            f"{config_name}: {correct}/{total} correct "
            f"({rate:.0f}%)"
        )


if __name__ == "__main__":
    main()