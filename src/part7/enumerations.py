from enum import StrEnum


class Command(StrEnum):
    COUNT = "count"
    HELP = "help"
    EXIT = "exit"
    SHOW = "show"
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    STATS = "stats"
