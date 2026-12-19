import re
from datetime import date

_MONTHS = {
    alias: number
    for number, aliases in enumerate(
        (
            "jan january janeiro",
            "feb february fev fevereiro",
            "mar march março",
            "apr april abr abril",
            "may mai maio",
            "jun june junho",
            "jul july julho",
            "aug august ago agosto",
            "sep sept september set setembro",
            "oct october out outubro",
            "nov november novembro",
            "dec december dez dezembro",
        ),
        start=1,
    )
    for alias in aliases.split()
}
_MONTH_QUESTION = re.compile(
    r"\b(?P<pt>diferen[cç]a em meses|quantos meses (?:separam|entre|se passaram))"
    r"\b|\b(?:difference in months|how many months (?:separate|apart|between|elapsed|passed))\b",
    re.IGNORECASE,
)


def month_language(question: str) -> str | None:
    match = _MONTH_QUESTION.search(question)
    if match is None:
        return None
    return "pt" if match["pt"] else "en"


def month_index(label: str) -> int | None:
    label = label.strip().casefold()
    if re.fullmatch(r"\d{4}-\d{2}(?:-\d{2})?", label):
        try:
            value = date.fromisoformat(label + "-01" if len(label) == 7 else label)
        except ValueError:
            return None
        return value.year * 12 + value.month
    match = re.fullmatch(r"([^\W\d_]+)\.?\s+(?:de\s+)?([1-9]\d{3})", label)
    if match and (month := _MONTHS.get(match[1])):
        return int(match[2]) * 12 + month
    return None


def format_month_difference(distance: int, language: str) -> str:
    if language == "pt":
        return f"{distance} {'mês' if distance == 1 else 'meses'}"
    return f"{distance} {'month' if distance == 1 else 'months'}"
