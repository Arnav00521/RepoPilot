import os 
def find_edit_lines(content, old_text):
    position = content.index(old_text)
    first_line = content.count("\n", 0, position) + 1
    last_line = content.count("\n", 0, position + len(old_text.rstrip("\n"))) + 1
    return first_line, last_line

def check_edit_scope(edit, content, suspect):
    """Check that the edit's old text is within the suspect lines of the file content."""
    if os.path.normpath(edit["file_path"]) != os.path.normpath(suspect["file_path"]):
        raise ValueError("The edit is in a different file than the suspect")
    first_line, last_line = find_edit_lines(content, edit["old_text"])
    if first_line < suspect["lineno"] or last_line > suspect["end_lineno"]:
        raise ValueError(
            f"The edit's old text is outside the suspect lines {suspect}. "
            f"It is on lines {first_line}-{last_line}."
        )