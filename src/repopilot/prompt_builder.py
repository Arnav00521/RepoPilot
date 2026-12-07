def build_prompt(bug_report,results):
    blocks = []

    for number, result in enumerate(results, start=1):
        block = "[" + str(number) + "] " + result["qualname"] + "\n" + result["source"]
        blocks.append(block)

    intro = "Bug report:\n" + bug_report + "\n\nCandidate functions:\n"
    text = "\n\n".join(blocks)
    question = (
        "\n\nWhich function most likely contains the bug, and why?\n"
        "Answer in exactly this format, with nothing else:\n"
        "SUSPECT: <function name>\n"
        "REASON: <one or two sentences>"
    )
    return intro+text+question 
