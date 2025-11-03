import dash_mantine_components as dmc
from dash import dcc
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
                                    {"label": "1w", "value": "1w"},
                                    {"label": "1m", "value": "1m"},
                                    {"label": "ytd", "value": "ytd"},
                                    {"label": "1y", "value": "1y"},
                                    {"label": "3y", "value": "3y"},
                                    {"label": "5y", "value": "5y"},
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


# Add this import at the top of sections.py if not already there:


# Replace your entire transactions_card() function with this:
def transactions_card():
    """Transactions table with SIMPLE working sorting"""
    return dmc.Card(
        withBorder=True,
        padding="md",
        radius="lg",
        children=[
            # Hidden store for sort state
            dcc.Store(id="tx-sort-col", data="date"),
            dcc.Store(id="tx-sort-dir", data="desc"),
            dmc.CardSection(
                inheritPadding=True,
                py="sm",
                pb=0,
                children=dmc.Group(
                    justify="space-between",
                    align="center",
                    children=[
                        dmc.Group(
                            [
                                dmc.Title("Transactions", order=3),
                                dmc.Badge(
                                    id="transactions-count-text",
                                    children="0 Transactions",
                                    color="gray",
                                    variant="light",
                                ),
                            ],
                            gap="sm",
                        ),
                        dmc.Button(
                            "Export",
                            variant="light",
                            leftSection=DashIconify(icon="mdi:download", width=18),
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
                        "Filter",
                        id="tx-filter-btn",
                        variant="light",
                        leftSection=DashIconify(icon="mdi:tune-variant", width=18),
                    ),
                    dmc.TextInput(
                        id="tx-search",
                        placeholder="Search ticker or company...",
                        rightSection=DashIconify(icon="mdi:magnify", width=18),
                        rightSectionPointerEvents="none",
                        size="md",
                        style={"flexGrow": 1},
                    ),
                ],
            ),
            dmc.Table(
                highlightOnHover=True,
                withTableBorder=False,
                withColumnBorders=False,
                verticalSpacing="sm",
                children=[
                    dmc.TableThead(
                        dmc.TableTr(
                            children=[
                                # Date column
                                dmc.TableTh(
                                    dmc.Group(
                                        [
                                            dmc.Text("Date", size="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(
                                                    icon="mdi:chevron-down",
                                                    width=16,
                                                    id="sort-icon-date",
                                                ),
                                                id="sort-btn-date",
                                                variant="subtle",
                                                size="sm",
                                            ),
                                        ],
                                        gap=4,
                                        wrap="nowrap",
                                    ),
                                    style={"width": "180px"},
                                ),
                                # Name column
                                dmc.TableTh(
                                    dmc.Group(
                                        [
                                            dmc.Text("Name", size="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(
                                                    icon="mdi:unfold-more-horizontal",
                                                    width=16,
                                                    id="sort-icon-name",
                                                    color="var(--mantine-color-dimmed)",
                                                ),
                                                id="sort-btn-name",
                                                variant="subtle",
                                                size="sm",
                                            ),
                                        ],
                                        gap=4,
                                        wrap="nowrap",
                                    ),
                                ),
                                # Type column
                                dmc.TableTh(
                                    dmc.Group(
                                        [
                                            dmc.Text("Type", size="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(
                                                    icon="mdi:unfold-more-horizontal",
                                                    width=16,
                                                    id="sort-icon-type",
                                                    color="var(--mantine-color-dimmed)",
                                                ),
                                                id="sort-btn-type",
                                                variant="subtle",
                                                size="sm",
                                            ),
                                        ],
                                        gap=4,
                                        wrap="nowrap",
                                    ),
                                    style={"width": "140px"},
                                ),
                                # Quantity/Price
                                dmc.TableTh("Quantity/Price", style={"width": "150px"}),
                                # Fees column
                                dmc.TableTh(
                                    dmc.Group(
                                        [
                                            dmc.Text("Fees", size="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(
                                                    icon="mdi:unfold-more-horizontal",
                                                    width=16,
                                                    id="sort-icon-fees",
                                                    color="var(--mantine-color-dimmed)",
                                                ),
                                                id="sort-btn-fees",
                                                variant="subtle",
                                                size="sm",
                                            ),
                                        ],
                                        gap=4,
                                        wrap="nowrap",
                                    ),
                                    style={"width": "120px"},
                                ),
                                # Net Amount column
                                dmc.TableTh(
                                    dmc.Group(
                                        [
                                            dmc.Text("Net Amount", size="sm"),
                                            dmc.ActionIcon(
                                                DashIconify(
                                                    icon="mdi:unfold-more-horizontal",
                                                    width=16,
                                                    id="sort-icon-amount",
                                                    color="var(--mantine-color-dimmed)",
                                                ),
                                                id="sort-btn-amount",
                                                variant="subtle",
                                                size="sm",
                                            ),
                                        ],
                                        gap=4,
                                        wrap="nowrap",
                                    ),
                                    style={"width": "140px"},
                                ),
                            ]
                        )
                    ),
                    dmc.TableTbody(
                        id="transactions-table-body",
                        children=[
                            dmc.TableTr(
                                children=[
                                    dmc.TableTd(
                                        dmc.Center(dmc.Text("No data available", c="dimmed")),
                                        td={"colSpan": 6},
                                        style={"height": 90},
                                    )
                                ]
                            )
                        ],
                    ),
                ],
            ),
            # Filter Drawer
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
                                    dmc.Text("Date Range", c="dimmed", fz="sm"),
                                    dmc.DatePickerInput(
                                        id="tx-filter-date",
                                        placeholder="Select date range",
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
                                    dmc.Text("Transaction Type", c="dimmed", fz="sm"),
                                    dmc.Select(
                                        id="tx-filter-type",
                                        placeholder="Select type",
                                        data=[
                                            {"label": "Buy", "value": "buy"},
                                            {"label": "Sell", "value": "sell"},
                                            {"label": "Dividend", "value": "div"},
                                            {"label": "Fee", "value": "fee"},
                                            {"label": "Deposit", "value": "deposit"},
                                        ],
                                        clearable=True,
                                        size="md",
                                        leftSection=DashIconify(
                                            icon="mdi:swap-horizontal", width=18
                                        ),
                                    ),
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
                            gap="sm",
                            children=[
                                dmc.Button("Clear", id="tx-filter-clear", variant="default"),
                                dmc.Button("Apply", id="tx-filter-apply"),
                            ],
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
                            dmc.Text("Items per page", c="dimmed", fz="sm"),
                        ],
                    ),
                    dmc.Group(
                        gap="xs",
                        align="center",
                        children=[
                            dmc.Text("Showing all transactions", c="dimmed", fz="sm"),
                        ],
                    ),
                ],
            ),
        ],
    )
