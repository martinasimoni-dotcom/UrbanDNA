"""Rules about which grid cells exist, written once and published in the manifest.

The manifest carries these as data and the Method dialog renders them from it, so the
text a reader sees is the text the pipeline applies. Kept free of heavy imports: both
the indicator code and the exporter read it.
"""

from __future__ import annotations

CELL_RULES: list[dict[str, str]] = [
    {
        "id": "cells-without-land",
        "title": "Cells without land",
        "text": (
            "A 250 m cell whose classified pixels inside the perimeter are all water has no land "
            "to measure. What happens to it is set per city. Where the perimeter includes open sea "
            "(Singapore, Jakarta) such cells are not applicable: they are not drawn, not published "
            "and not counted in the city totals, so the sea does not inflate water cover or add "
            "tens of thousands of empty cells. In every other city they stay published: water "
            "cover is 100% there, and tree cover, vegetation cover and patch density are marked "
            "not applicable, not missing. Rivers, lakes and reservoirs therefore stay on the map "
            "and in the water cover."
        ),
    },
    {
        "id": "cells-with-some-land",
        "title": "Cells with any land stay published",
        "text": (
            "A cell with even a little land is published. Tree cover, vegetation cover and patch "
            "density are computed on the land of that cell, so a cell that is mostly water is "
            "measured on its land, not on its whole area. Water cover keeps its catalogue "
            "definition: water over the valid area of the cell."
        ),
    },
    {
        "id": "cells-in-gap",
        "title": "Gaps are not exclusions",
        "text": (
            "A cell that is not classified well enough (under 80% of its pixels inside the "
            "perimeter) or that is only a sliver of the perimeter is a gap, shown hatched with the "
            "reason. A gap is missing data. A cell with no land is not applicable. They are "
            "counted separately."
        ),
    },
]
