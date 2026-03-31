import re


def normalize_text(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_line(line: str) -> str:
    return " ".join(line.strip().split())


def normalize_amount(raw_value: str | None) -> float | None:
    if not raw_value:
        return None

    clean_value = re.sub(r"[^0-9,.\-]", "", raw_value)
    if not clean_value:
        return None

    if clean_value.count(",") > 1 and "." not in clean_value:
        clean_value = clean_value.replace(",", "")

    if clean_value.count(".") > 1 and "," not in clean_value:
        clean_value = clean_value.replace(".", "")

    if "," in clean_value and "." in clean_value:
        if clean_value.rfind(",") > clean_value.rfind("."):
            clean_value = clean_value.replace(".", "").replace(",", ".")
        else:
            clean_value = clean_value.replace(",", "")
    elif "," in clean_value:
        if clean_value.count(",") == 1 and len(clean_value.split(",")[-1]) in {1, 2}:
            clean_value = clean_value.replace(",", ".")
        else:
            clean_value = clean_value.replace(",", "")
    elif "." in clean_value and clean_value.count(".") == 1 and len(clean_value.split(".")[-1]) > 2:
        clean_value = clean_value.replace(".", "")

    if "." not in clean_value and clean_value.isdigit() and len(clean_value) > 2:
        clean_value = f"{clean_value[:-2]}.{clean_value[-2:]}"

    try:
        return round(float(clean_value), 2)
    except ValueError:
        return None
