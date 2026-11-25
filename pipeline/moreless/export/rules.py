"""Rules about which grid cells exist, written once and published in the manifest.

The manifest carries these as data and the Method dialog renders them from it, so the
text a reader sees is the text the pipeline applies. Kept free of heavy imports: both
the indicator code and the exporter read it.
"""

from __future__ import annotations

CELL_RULES: list[dict[str, str]] = [
    {
        "id": "cells-without-land",
        "title": "Cells without land are not applicable",
        "text": (
            "A 250 m cell whose classified pixels inside the perimeter are all water has no "
            "land to measure. It is marked not_applicable: it is not drawn, not published, "
            "and not part of the city totals. This keeps open sea, which some administrative "
            "perimeters include, from inflating water cover and from adding tens of thousands "
            "of empty cells. The rule applies to every city, so river and lake cells with no "
            "land are left out too, and the number of excluded cells is reported per city."
        ),
    },
    {
        "id": "cells-with-some-land",
        "title": "Cells with any land stay published",
        "text": (
            "A cell with even a little land is published. Tree cover, vegetation cover and "
            "patch density are computed on the land of that cell, so a cell that is mostly "
            "water is measured on its land, not on its whole area. Water cover keeps its "
            "definition: water over the valid area of the cell."
        ),
    },
    {
        "id": "cells-in-gap",
        "title": "Gaps are not exclusions",
        "text": (
            "A cell that is not classified well enough (under 80% of its pixels inside the "
            "perimeter) or that is only a sliver of the perimeter is a gap, shown hatched with "
            "the reason. A gap is missing data. An excluded cell is not applicable. They are "
            "counted separately."
        ),
    },
]
