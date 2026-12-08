def find_edit_lines(content, old_text):
    position = content.index(old_text)
    first_line = content.count("\n", 0, position) + 1
    last_line = content.count("\n", 0, position + len(old_text.rstrip("\n"))) + 1
    return first_line, last_line