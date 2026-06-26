"""Shared phone-number parsing helpers."""

NUMBER_COLUMN_NAMES = {
    "numero", "telefono", "phone", "number", "msisdn", "tel", "celular", "movil"
}


def normalize_phone_number(value: object) -> str | None:
    """Return the last ten digits from a supported phone-number value."""
    original = str(value).strip()
    if not original or original.lower() in NUMBER_COLUMN_NAMES:
        return None

    digits = "".join(character for character in original if character.isdigit())
    if len(digits) < 10:
        return None
    return digits[-10:]
