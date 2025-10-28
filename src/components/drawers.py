import dash_mantine_components as dmc
from dash_iconify import DashIconify


def columns_drawer(id_prefix: str, columns: list):
    def _label(col):
        if col.get("locked"):
            return dmc.Group(
                gap=8,
                children=[dmc.Text(col["label"]), DashIconify(icon="mdi:lock-outline", width=14)],
            )
        return col["label"]

    return dmc.Drawer(
        id=f"{id_prefix}-cols-drawer",
        title="Spalten",
        position="right",
        size=420,
        padding="md",
        opened=False,
        children=[
            dmc.ScrollArea(
                dmc.Stack(
                    gap="md",
                    children=[
                        dmc.Checkbox(
                            id=f"{id_prefix}-col-all", label="Alle auswählen", checked=True
                        ),
                        *[
                            dmc.Group(
                                justify="space-between",
                                align="center",
                                children=[
                                    dmc.Checkbox(
                                        id=f"{id_prefix}-col-{c['value']}",
                                        label=_label(c),
                                        checked=c.get("checked", True),
                                        disabled=c.get("locked", False),
                                    ),
                                    dmc.ActionIcon(
                                        DashIconify(icon="mdi:dots-vertical", width=18),
                                        variant="subtle",
                                    ),
                                ],
                            )
                            for c in columns
                        ],
                    ],
                ),
                style={"height": "calc(100vh - 160px)"},
            ),
            dmc.Box(
                style={
                    "position": "sticky",
                    "bottom": 0,
                    "marginTop": "16px",
                    "padding": "12px",
                    "background": "var(--mantine-color-body)",
                    "borderTop": "1px solid var(--mantine-color-default-border)",
                    "zIndex": 1,
                },
                children=dmc.Group(
                    justify="flex-end",
                    children=[dmc.Button("Speichern", id=f"{id_prefix}-cols-save")],
                ),
            ),
        ],
    )
