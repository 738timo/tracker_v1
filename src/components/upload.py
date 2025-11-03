import dash_mantine_components as dmc
from dash import dcc, html
from dash_iconify import DashIconify


def new_portfolio_modal():
    return dmc.Modal(
        id="new-portfolio-modal",
        opened=False,
        centered=True,
        size="md",
        withCloseButton=True,
        title=dmc.Group(
            [DashIconify(icon="mdi:folder-plus", width=20), dmc.Text("Create portfolio", fw=600)],
            gap="xs",
        ),
        children=dmc.Stack(
            [
                dmc.TextInput(id="new-portfolio-name", placeholder="e.g. Swissquote_Main", w=320),
                dmc.Group(
                    justify="flex-end",
                    children=[
                        dmc.Button("Cancel", id="new-portfolio-cancel", variant="default"),
                        dmc.Button("Create", id="new-portfolio-create", variant="filled"),
                    ],
                ),
            ],
            gap="md",
        ),
    )


def upload_modal():
    return dmc.Modal(
        id="csv-upload-modal",
        opened=False,
        centered=True,
        size="lg",
        withCloseButton=True,
        title=dmc.Group(
            [
                DashIconify(icon="mdi:tray-arrow-up", width=20),
                dmc.Text("Import transactions (CSV)", fw=600),
            ],
            gap="xs",
        ),
        children=dmc.Stack(
            [
                dmc.Alert(
                    id="upload-tip",
                    color="gray",
                    variant="light",
                    children="Select a portfolio first, then drop a CSV. Rows will be stored exactly as in the file.",
                ),
                dcc.Upload(
                    id="csv-upload",
                    multiple=False,
                    accept=".csv,text/csv",
                    children=html.Div(
                        [
                            DashIconify(icon="mdi:file-upload-outline", width=22),
                            html.Span(" Drag & drop or click to select a CSV"),
                        ],
                        style={
                            "display": "flex",
                            "gap": 8,
                            "alignItems": "center",
                            "justifyContent": "center",
                        },
                    ),
                    style={
                        "width": "100%",
                        "padding": 24,
                        "textAlign": "center",
                        "borderWidth": 1,
                        "borderStyle": "dashed",
                        "borderRadius": 12,
                    },
                ),
                dmc.Alert(
                    id="upload-status-modal",
                    title="Status",
                    color="gray",
                    variant="light",
                    children="Waiting for file...",
                ),
                dmc.Group(
                    justify="flex-end",
                    children=[dmc.Button("Close", id="csv-upload-cancel", variant="default")],
                ),
            ],
            gap="md",
        ),
    )
