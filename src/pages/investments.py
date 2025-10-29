import dash_mantine_components as dmc

from src.components.sections import (
    assets_section_card,
    overview_card,
    sold_investments_card,
)


def investments_overview_ui():
    return dmc.Container(
        [
            dmc.Stack(
                id="invest-body",
                gap="md",
                children=[overview_card(), assets_section_card(), sold_investments_card()],
            )
        ],
        size="lg",
        pt=0,
    )


def page_for(pathname: str):
    if pathname in ("/investments", "/investments/"):
        return investments_overview_ui()
    # fallback placeholder for unknown under /investments/*
    title = pathname.strip("/").replace("/", " • ").title()
    return dmc.Container(
        [
            dmc.Title(title or "Investments", order=2),
            dmc.Text("This is placeholder content. Wire up real functionality later."),
        ],
        size="lg",
        pt="md",
    )
