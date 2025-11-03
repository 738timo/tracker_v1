import dash_mantine_components as dmc
from dash_iconify import DashIconify


def header_default():
    return dmc.Group(
        [
            dmc.Group(
                [
                    dmc.ThemeIcon(
                        DashIconify(icon="mdi:chart-areaspline", width=20),
                        radius="xl",
                        variant="light",
                    ),
                    dmc.Text("Portfolio Dashboard", fw=600),
                ],
                gap="xs",
            )
        ],
        justify="space-between",
        align="center",
        h=56,
        px="md",
    )


def header_investments():
    return dmc.Group(
        justify="space-between",
        align="center",
        wrap="wrap",
        px="md",
        style={"height": 88},
        children=[
            dmc.Group(
                gap="lg",
                align="center",
                children=[
                    dmc.Title("Investments", order=2),
                    dmc.Tabs(
                        id="invest-tabs",
                        value="overview",
                        children=[
                            dmc.TabsList(
                                [
                                    dmc.TabsTab("Overview", value="overview"),
                                    dmc.TabsTab("Transactions", value="tx"),
                                ]
                            )
                        ],
                    ),
                ],
            ),
            dmc.Group(
                gap="sm",
                align="center",
                children=[
                    dmc.Select(
                        id="portfolio-select",
                        placeholder="Keine Portfolios",
                        data=[
                            {"label": "Portfolio A", "value": "a"},
                            {"label": "Portfolio B", "value": "b"},
                        ],
                        w=260,
                        size="sm",
                    ),
                    dmc.Button(
                        "New",
                        id="btn-new-portfolio",
                        leftSection=DashIconify(icon="mdi:folder-plus", width=18),
                        variant="light",
                        size="md",
                    ),
                    dmc.Button(
                        "Upload",
                        id="btn-add-asset",
                        leftSection=DashIconify(icon="mdi:plus", width=18),
                        size="md",
                    ),
                ],
            ),
        ],
    )
