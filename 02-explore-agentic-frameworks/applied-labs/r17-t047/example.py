def support_handler(request):
    return "Support handler selected."


def calculator_handler(request):
    return "Calculator handler selected."


def fallback_handler(request):
    return "Fallback handler selected."


handlers = {
    "support": support_handler,
    "calculator": calculator_handler,
    "fallback": fallback_handler
}

def route_request(request):
    if not isinstance(request, str) or request.strip() == "":
        raise ValueError("Request must not be empty.")

    request = request.lower()

    if "help" in request:
        handler_name = "support"
        rule = "help_keyword"

    elif "calculate" in request:
        handler_name = "calculator"
        rule = "calculate_keyword"

    else:
        handler_name = "fallback"
        rule = "fallback_rule"

    result = handlers[handler_name](request)

    return {
        "request": request,
        "handler": handler_name,
        "rule": rule,
        "result": result
    }

def main():
    requests = [
        None,
        "help me",
        "calculate 2 + 3",
        "help me calculate",
        "weather today"
    ]

    for request in requests:
        print("Input:", request)

        try:
            decision = route_request(request)

            print("Handler:", decision["handler"])
            print("Rule:", decision["rule"])
            print("Result:", decision["result"])

        except ValueError as error:
            print("Error:", error)

        print("-" * 30)


if __name__ == "__main__":
    main()