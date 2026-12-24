"""Thyristor (SCR and TRIAC) family handler.

Thyristors use the same planning as transistors: a typed symbol from
``families/thyristor`` semantics plus a captioned leaded package. Only the
family identity, accepted subtypes and visible ratings differ.
"""

from src.families.transistor.models import transistor_label_t
from src.families.api import family_label_t
from src.families.contract import THYRISTOR_SUBTYPES
from src.families.transistor.handler import transistor_family_handler_t
from src.presentation.models import label_content_t


class thyristor_family_handler_t(transistor_family_handler_t):
    family_id = "thyristor"

    def present(self, label: family_label_t) -> label_content_t:
        if (
            not isinstance(label, transistor_label_t)
            or label.subtype not in THYRISTOR_SUBTYPES
        ):
            raise TypeError("thyristor handler requires an SCR or TRIAC label")
        return super().present(label)


THYRISTOR_FAMILY = thyristor_family_handler_t()
