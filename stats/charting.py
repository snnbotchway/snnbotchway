from enum import StrEnum


class Theme(StrEnum):
    LIGHT = "light"
    DARK = "dark"


class Size(StrEnum):
    S = "s"
    M = "m"
    L = "l"
    XL = "xl"


class Anchor(StrEnum):
    START = "start"
    MIDDLE = "middle"
    END = "end"
