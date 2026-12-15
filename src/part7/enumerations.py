"""Enumerations shared by the part7 modules."""

from enum import StrEnum


class Command(StrEnum):
    HELP = "help"
    EXIT = "exit"
    SHOW = "show"
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    STATS = "stats"
    COUNT = "count"
