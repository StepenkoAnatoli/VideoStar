"""A file that gets its name only when it is whole: a run that dies while writing never leaves half of it under that name."""
import os


def whole(path, write):
    """write(p) writes the file to p."""
    write(path + ".part")
    os.replace(path + ".part", path)
