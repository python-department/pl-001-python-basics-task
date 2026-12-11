"""Enumerations shared by the part7 modules."""

from enum import StrEnum


class Command(StrEnum):
    """A command of the admin console.

    The value of a member is the word typed at the prompt to run the command.
    Each member is also a ``str`` equal to its value.
    """

    HELP = "help"
    EXIT = "exit"
    SHOW = "show"
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    STATS = "stats"
    COUNT = "count"
    