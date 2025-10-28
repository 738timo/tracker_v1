import dash_mantine_components as dmc
from dash_iconify import DashIconify

from .drawers import columns_drawer


def _th_sortable(label: str):
    return dmc.Group(
        gap=6,
        align="center",
        wrap=False,
        children=[
            dmc.Text(label),
            DashIconify(icon="mdi:swap-vertical", width=16, color="var(--mantine-color-dimmed)"),
        ],
    )


def sold_table_placeholder(rows: int = 5):
    head = dmc.TableThead(dmc.TableTr([dmc.TableTh("Name"), dmc.TableTh("Transaktionen")]))
    body = dmc.TableTbody(
        [
            dmc.TableTr(
                [
                    dmc.TableTd(dmc.Skeleton(height=28, radius="sm", animate=False)),
                    dmc.TableTd(dmc.Skeleton(height=28, radius="sm", animate=False)),
                ]
            )
            for _ in range(rows)
        ]
    )
    return dmc.Table(
        highlightOnHover=False,
        withTableBorder=False,
        withColumnBorders=False,
        verticalSpacing="sm",
        children=[head, body],
    )


# Column presets (UI only)
ASSET_COLS = [
    {"value": "curr", "label": "Aktueller Wert", "checked": True},
    {"value": "cost", "label": "Einstandswert", "checked": True},
    {"value": "chg", "label": "Kursgewinn", "checked": True},
    {"value": "real", "label": "Realisiert €", "checked": True},
    {"value": "tx", "label": "Transaktionen", "checked": True},
    {"value": "alloc", "label": "Allokation", "checked": True},
    {"value": "div", "label": "Dividende", "checked": True},
    {"value": "price", "label": "Aktueller Kurs", "checked": False},
    {"value": "twr", "label": "TWROR", "checked": False, "locked": True},
    {"value": "twr_d", "label": "TWROR Δ", "checked": False, "locked": True},
]
SOLD_COLS = [
    {"value": "name", "label": "Name", "checked": True},
    {"value": "tx", "label": "Transaktionen", "checked": True},
]


def overview_card():
    return dmc.Card(
        withBorder=True,
        padding="md",
        children=[
            dmc.Stack(
                id="kpi-block",
                gap=8,
                mb="sm",
                children=[
                    dmc.Stack(gap=2, children=[dmc.Text("0,00 CHF", fw=600, fz=34)]),
                    dmc.Stack(
                        gap=2, children=[dmc.Text("Einstandswert: 0,00 CHF", c="dimmed", fz="sm")]
                    ),
                ],
            ),
            dmc.Group(
                justify="space-between",
                align="center",
                mb="sm",
                wrap="wrap",
                children=[
                    dmc.Group(
                        gap="sm",
                        children=[
                            dmc.SegmentedControl(
                                id="perf-currency-mode",
                                data=[
                                    {"label": "CHF", "value": "chf"},
                                    {"label": "%", "value": "pct"},
                                ],
                                value="chf",
                                size="sm",
                            ),
                            dmc.Select(
                                id="perf-benchmark",
                                placeholder="Benchmark",
                                data=[
                                    {"label": "Index, ISIN/WKN, Asset", "value": "placeholder"},
                                    {"label": "S&P 500 (SPX)", "value": "spx"},
                                    {"label": "MSCI World", "value": "msci"},
                                ],
                                value="placeholder",
                                w=240,
                                size="sm",
                            ),
                        ],
                    ),
                    dmc.Group(
                        gap="sm",
                        align="center",
                        children=[
                            dmc.SegmentedControl(
                                id="perf-range",
                                data=[
                                    {"label": "1W", "value": "1w"},
                                    {"label": "1M", "value": "1m"},
                                    {"label": "YTD", "value": "ytd"},
                                    {"label": "1J", "value": "1y"},
                                    {"label": "3J", "value": "3y"},
                                    {"label": "5J", "value": "5y"},
                                    {"label": "All-time", "value": "all"},
                                ],
                                value="all",
                                size="sm",
                            ),
                            dmc.ActionIcon(
                                DashIconify(icon="mdi:calendar-month-outline", width=18),
                                variant="light",
                                radius="xl",
                                size="lg",
                            ),
                        ],
                    ),
                ],
            ),
            dmc.Paper(
                withBorder=True,
                p="xl",
                style={
                    "height": 320,
                    "borderStyle": "dashed",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "background": "var(--mantine-color-default-hover)",
                },
                children=dmc.Text("Chart placeholder — wire up later", c="dimmed"),
            ),
        ],
    )


def _skeleton_cell():
    return dmc.Skeleton(height=28, radius="sm", animate=False)


def assets_table_placeholder():
    thead = dmc.TableThead(
        dmc.TableTr(
            children=[
                dmc.TableTh("Name"),
                dmc.TableTh("Aktueller Wert"),
                dmc.TableTh("Einstandswert"),
                dmc.TableTh("Kursgewinn"),
                dmc.TableTh("Transaktionen"),
                dmc.TableTh("Allokation"),
                dmc.TableTh("Dividende"),
            ]
        )
    )
    tbody = dmc.TableTbody(
        [dmc.TableTr(children=[dmc.TableTd(_skeleton_cell()) for _ in range(7)]) for _ in range(6)]
    )
    return dmc.Table(
        highlightOnHover=False,
        withTableBorder=False,
        withColumnBorders=False,
        verticalSpacing="sm",
        children=[thead, tbody],
    )


def assets_section_card():
    return dmc.Card(
        withBorder=True,
        padding="md",
        radius="lg",
        children=[
            dmc.Tabs(
                id="assets-tabs",
                value="assets",
                children=[
                    dmc.CardSection(
                        inheritPadding=True,
                        py="sm",
                        pb=0,
                        children=dmc.Box(
                            style={
                                "display": "grid",
                                "gridTemplateColumns": "1fr auto 1fr",
                                "alignItems": "center",
                            },
                            children=[
                                dmc.Text("Investments", fw=700, style={"justifySelf": "start"}),
                                dmc.TabsList(
                                    [
                                        dmc.TabsTab("Assets", value="assets"),
                                        dmc.TabsTab("Assetklassen", value="classes"),
                                    ],
                                    mb=0,
                                    style={"justifySelf": "center"},
                                ),
                                dmc.Box(),
                            ],
                        ),
                    ),
                    dmc.TabsPanel(
                        value="assets",
                        children=[
                            dmc.Group(
                                justify="space-between",
                                align="center",
                                mt="sm",
                                mb="sm",
                                children=[
                                    dmc.Select(
                                        id="assets-filter",
                                        placeholder="Assetklassen filtern",
                                        data=[],
                                        w=340,
                                        size="sm",
                                    ),
                                    dmc.Group(
                                        gap="sm",
                                        children=[
                                            dmc.Button(
                                                "Export",
                                                variant="light",
                                                leftSection=DashIconify(
                                                    icon="mdi:lock-outline", width=18
                                                ),
                                            ),
                                            dmc.Button(
                                                "Spalten",
                                                id="assets-cols-btn",
                                                variant="light",
                                                leftSection=DashIconify(
                                                    icon="mdi:view-column-outline", width=18
                                                ),
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            assets_table_placeholder(),
                            dmc.Group(
                                justify="space-between",
                                align="center",
                                mt="md",
                                children=[
                                    dmc.SegmentedControl(
                                        id="assets-page-size",
                                        value="25",
                                        data=[
                                            {"label": "25", "value": "25"},
                                            {"label": "50", "value": "50"},
                                            {"label": "100", "value": "100"},
                                        ],
                                        size="xs",
                                    ),
                                    dmc.Group(
                                        gap="xs",
                                        children=[
                                            dmc.Text("1–0 von 0", c="dimmed", fz="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(icon="mdi:chevron-left", width=20),
                                                variant="light",
                                            ),
                                            dmc.ActionIcon(
                                                DashIconify(icon="mdi:chevron-right", width=20),
                                                variant="light",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            columns_drawer("assets", ASSET_COLS),
                        ],
                    ),
                    dmc.TabsPanel(
                        value="classes",
                        children=dmc.Paper(
                            withBorder=True,
                            p="xl",
                            style={
                                "height": 240,
                                "borderStyle": "dashed",
                                "display": "flex",
                                "alignItems": "center",
                                "justifyContent": "center",
                            },
                            children=dmc.Text("Assetklassen — placeholder", c="dimmed"),
                        ),
                    ),
                ],
            ),
        ],
    )


def sold_investments_card():
    return dmc.Card(
        withBorder=True,
        padding="md",
        radius="lg",
        children=[
            dmc.CardSection(
                inheritPadding=True,
                py="sm",
                pb=0,
                children=dmc.Group(
                    justify="space-between",
                    align="center",
                    children=[
                        dmc.Text("Verkaufte Investments", fw=700),
                        dmc.Button(
                            "Spalten",
                            id="sold-cols-btn",
                            variant="light",
                            leftSection=DashIconify(icon="mdi:view-column-outline", width=18),
                        ),
                    ],
                ),
            ),
            dmc.Stack(
                gap="sm",
                mt="sm",
                children=[
                    dmc.Select(
                        id="sold-filter",
                        placeholder="Assetklassen filtern",
                        data=[],
                        w=340,
                        size="sm",
                    ),
                    sold_table_placeholder(rows=6),
                    columns_drawer("sold", SOLD_COLS),
                ],
            ),
        ],
    )


def transactions_card():
    return dmc.Card(
        withBorder=True,
        padding="md",
        radius="lg",
        children=[
            dmc.CardSection(
                inheritPadding=True,
                py="sm",
                pb=0,
                children=dmc.Group(
                    justify="space-between",
                    align="center",
                    children=[
                        dmc.Title("Transaktionen", order=3),
                        dmc.Button(
                            "Export",
                            variant="light",
                            leftSection=DashIconify(icon="mdi:lock-outline", width=18),
                        ),
                    ],
                ),
            ),
            dmc.Group(
                mt="sm",
                mb="sm",
                align="center",
                gap="sm",
                children=[
                    dmc.Button(
                        "Filtern",
                        id="tx-filter-btn",
                        variant="light",
                        leftSection=DashIconify(icon="mdi:tune-variant", width=18),
                    ),
                    dmc.TextInput(
                        id="tx-search",
                        placeholder="Buchungen durchsuchen...",
                        rightSection=DashIconify(icon="mdi:magnify", width=18),
                        rightSectionPointerEvents="none",
                        size="md",
                        style={"flexGrow": 1},
                    ),
                ],
            ),
            dmc.Table(
                highlightOnHover=False,
                withTableBorder=False,
                withColumnBorders=False,
                verticalSpacing="sm",
                children=[
                    dmc.TableThead(
                        dmc.TableTr(
                            children=[
                                dmc.TableTh(_th_sortable("Datum")),
                                dmc.TableTh(_th_sortable("Name")),
                                dmc.TableTh(_th_sortable("Depot")),
                                dmc.TableTh(_th_sortable("Kurs")),
                                dmc.TableTh(_th_sortable("Steuern")),
                                dmc.TableTh(_th_sortable("Gesamtbetrag")),
                            ]
                        )
                    ),
                    dmc.TableTbody(
                        [
                            dmc.TableTr(
                                children=[
                                    dmc.TableTd(
                                        dmc.Center(dmc.Text("Keine Daten verfügbar", c="dimmed")),
                                        td={"colSpan": 6},
                                        style={"height": 90},
                                    )
                                ]
                            )
                        ]
                    ),
                ],
            ),
            dmc.Drawer(
                id="tx-filter-drawer",
                title="Filter",
                position="right",
                size=420,
                padding="md",
                opened=False,
                children=[
                    dmc.Stack(
                        gap="lg",
                        children=[
                            dmc.Stack(
                                gap=6,
                                children=[
                                    dmc.Text("Konten", c="dimmed", fz="sm"),
                                    dmc.Select(
                                        id="tx-filter-accounts",
                                        placeholder="Keine Konten",
                                        data=[],
                                        clearable=True,
                                        size="md",
                                        leftSection=DashIconify(
                                            icon="mdi:layers-outline", width=18
                                        ),
                                    ),
                                ],
                            ),
                            dmc.Stack(
                                gap=6,
                                children=[
                                    dmc.Text("Zeitraum", c="dimmed", fz="sm"),
                                    dmc.DatePickerInput(
                                        id="tx-filter-date",
                                        placeholder="Zeitraum auswählen",
                                        type="range",
                                        size="md",
                                        leftSection=DashIconify(
                                            icon="mdi:calendar-month-outline", width=18
                                        ),
                                    ),
                                ],
                            ),
                            dmc.Stack(
                                gap=6,
                                children=[
                                    dmc.Text("Assetklasse", c="dimmed", fz="sm"),
                                    dmc.Select(
                                        id="tx-filter-assetclass",
                                        placeholder="Assetklasse auswählen",
                                        data=[],
                                        clearable=True,
                                        size="md",
                                        leftSection=DashIconify(icon="mdi:shape-outline", width=18),
                                    ),
                                ],
                            ),
                            dmc.Stack(
                                gap=6,
                                children=[
                                    dmc.Text("Transaktionsart", c="dimmed", fz="sm"),
                                    dmc.Select(
                                        id="tx-filter-type",
                                        placeholder="Transaktionsart auswählen",
                                        data=[
                                            {"label": "Kauf", "value": "buy"},
                                            {"label": "Verkauf", "value": "sell"},
                                            {"label": "Dividende", "value": "div"},
                                            {"label": "Gebühren", "value": "fee"},
                                            {"label": "Übertrag", "value": "trf"},
                                        ],
                                        clearable=True,
                                        size="md",
                                        leftSection=DashIconify(
                                            icon="mdi:swap-horizontal", width=18
                                        ),
                                    ),
                                ],
                            ),
                            dmc.RadioGroup(
                                id="tx-reconcile-mode",
                                value="none",
                                children=[
                                    dmc.Radio("Nur Ausgleichsbuchungen anzeigen", value="only"),
                                    dmc.Radio("Keine Ausgleichsbuchungen anzeigen", value="none"),
                                ],
                            ),
                        ],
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
                            children=[dmc.Button("Ergebnisse anzeigen", id="tx-filter-apply")],
                        ),
                    ),
                ],
            ),
            dmc.Group(
                justify="space-between",
                align="center",
                mt="md",
                children=[
                    dmc.Group(
                        gap="sm",
                        align="center",
                        children=[
                            dmc.SegmentedControl(
                                id="tx-page-size",
                                value="25",
                                data=[
                                    {"label": "25", "value": "25"},
                                    {"label": "50", "value": "50"},
                                    {"label": "100", "value": "100"},
                                ],
                                size="xs",
                            ),
                            dmc.Text("Elemente pro Seite", c="dimmed"),
                        ],
                    ),
                    dmc.Group(
                        gap="xs",
                        align="center",
                        children=[
                            dmc.Text("1–0 von 0", c="dimmed"),
                            dmc.ActionIcon(
                                DashIconify(icon="mdi:chevron-left", width=20),
                                variant="light",
                                radius="xl",
                            ),
                            dmc.ActionIcon(
                                DashIconify(icon="mdi:chevron-right", width=20),
                                variant="light",
                                radius="xl",
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )
