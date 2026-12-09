from datetime import date, datetime


KEYWORDS = [
    "ecv",
    "vistoria",
    "empresa credenciada de vistoria veicular",
]


DATE = date.today().isoformat()


def date_as_br(value: str = DATE) -> str:
    return datetime.fromisoformat(value).strftime("%d/%m/%Y")


def date_parts_br(value: str = DATE) -> tuple[str, str, str]:
    return tuple(date_as_br(value).split("/"))
