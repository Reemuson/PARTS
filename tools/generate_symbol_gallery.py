"""Generate the deterministic typed-symbol review gallery."""

from pathlib import Path

from src.drawing.replay import render_pdf
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import (
    capacitor_function_t,
    capacitor_polarisation_t,
    channel_t,
    directionality_t,
    fet_mode_t,
    polarity_t,
)
from src.symbols.resolution import (
    resolve_capacitor_symbol,
    resolve_diode_symbol,
    resolve_transistor_symbol,
    resolve_resistor_symbol,
)


def _requests():
    return (
        resolve_diode_symbol("standard"),
        resolve_diode_symbol("dual_series"),
        resolve_diode_symbol("zener"),
        resolve_diode_symbol("schottky"),
        resolve_diode_symbol("led"),
        resolve_diode_symbol("photodiode"),
        resolve_diode_symbol("varactor"),
        resolve_diode_symbol("tvs", directionality_t.BIDIRECTIONAL),
        resolve_diode_symbol("tunnel"),
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN),
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP),
        resolve_transistor_symbol("darlington", polarity=polarity_t.NPN),
        resolve_transistor_symbol("darlington", polarity=polarity_t.PNP),
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, base_count=2),
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, collector_count=2),
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, emitter_count=3),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol(
            "mosfet",
            channel=channel_t.N,
            mode=fet_mode_t.ENHANCEMENT,
            gate_count=2,
        ),
        resolve_transistor_symbol(
            "mosfet",
            channel=channel_t.N,
            mode=fet_mode_t.ENHANCEMENT,
            gate_count=3,
        ),
        resolve_transistor_symbol("jfet", channel=channel_t.N),
        resolve_transistor_symbol("jfet", channel=channel_t.P),
        resolve_transistor_symbol("igbt", channel=channel_t.N),
        resolve_transistor_symbol("igbt", channel=channel_t.P),
        resolve_transistor_symbol("scr"),
        resolve_transistor_symbol("triac"),
        resolve_capacitor_symbol(
            capacitor_function_t.FIXED, capacitor_polarisation_t.NON_POLARISED
        ),
        resolve_capacitor_symbol(
            capacitor_function_t.FIXED, capacitor_polarisation_t.POLARISED
        ),
        resolve_capacitor_symbol(
            capacitor_function_t.VARIABLE, capacitor_polarisation_t.NON_POLARISED
        ),
        resolve_capacitor_symbol(
            capacitor_function_t.TRIMMER, capacitor_polarisation_t.NON_POLARISED
        ),
        resolve_resistor_symbol("fixed"),
        resolve_resistor_symbol("adjustable"),
        resolve_resistor_symbol("preset"),
        resolve_resistor_symbol("potentiometer"),
        resolve_resistor_symbol("trimmer_potentiometer"),
    )


def build_gallery() -> job_plan_t:
    requests = _requests()
    columns = 7
    rows = (len(requests) + columns - 1) // columns
    page_height = rows * 75.0
    labels = []
    for index, request in enumerate(requests):
        column, row = index % columns, rows - 1 - index // columns
        cell = rect_t(column * 90.0, row * 75.0, 90.0, 75.0)
        bounds = rect_t(cell.left + 10.0, cell.bottom + 8.0, 70.0, 59.0)
        composer = SYMBOL_COMPOSERS.resolve(request.composer_id)
        labels.append(
            label_plan_t(
                cell, cell, illustrations=(composer(request.parameters, bounds),)
            )
        )
    return job_plan_t(
        "PARTS Symbol Gallery",
        (page_plan_t(630.0, page_height, tuple(labels)),),
    )


if __name__ == "__main__":
    destination = Path("out/review/symbols.pdf")
    destination.parent.mkdir(parents=True, exist_ok=True)
    render_pdf(destination, build_gallery())
    print(destination)
