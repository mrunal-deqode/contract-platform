"""Fill a contract template with values.

Handbook Stage 0, issue #3: "Create the first contract template and a
script that fills in names." This is the simplest version that works:
Python built-in str.format_map replaces {placeholders} with values.

A missing value raises a clear error instead of leaving {placeholder}
in the output (handbook Page 10: an empty answer is better than a wrong one).
"""

from typing import Mapping


class MissingTemplateValue(KeyError):
    """Raised when the template needs a value that was not supplied."""


def fill_template(template: str, values: Mapping[str, object]) -> str:
    """Return ``template`` with every {placeholder} replaced by its value.

    Raises MissingTemplateValue if the template has a placeholder that is
    not present in ``values``. Extra keys in ``values`` are ignored.
    """
    try:
        return template.format_map(values)
    except KeyError as exc:
        missing = exc.args[0]
        raise MissingTemplateValue(f"template needs value for {{{missing}}}") from exc
