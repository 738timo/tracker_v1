import dash
import dash_mantine_components as dmc
from dash import Input, Output, State, ctx, dcc

from src.components.headers import header_default, header_investments
from src.components.nav import NAV, make_navlink, sidebar
from src.config.settings import DASH_DEBUG, HOST, PORT
from src.config.ui import DEFAULT_COLOR_SCHEME, mantine_theme
from src.pages import dashboard as dash_page
from src.pages import investments as inv

app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    title="Portfolio Dashboard",
)
server = app.server


# --- Layout (AppShell expects header/navbar/main as children) ---
# --- Layout (AppShell expects header/navbar/main as children) ---
app.layout = dmc.MantineProvider(
    theme=mantine_theme(),
    forceColorScheme=DEFAULT_COLOR_SCHEME,
    children=[
        dcc.Location(id="url"),
        dmc.AppShell(
            id="appshell",
            layout="alt",
            header={"height": 56},
            navbar={"width": 260},
            padding="md",
            children=[
                dmc.AppShellHeader(
                    dmc.Box(
                        id="app-header-slot",
                        style={"borderBottom": "1px solid var(--mantine-color-default-border)"},
                    )
                ),
                sidebar("/"),
                dmc.AppShellMain(id="page-content", children=dash_page.page()),
            ],
        ),
    ],
)


# --- Callbacks: swap header by route ---
@app.callback(
    Output("app-header-slot", "children"),
    Output("appshell", "header"),
    Input("url", "pathname"),
)
def swap_header(pathname):
    pathname = pathname or "/"
    if pathname.startswith("/investments"):
        return header_investments(), {"height": 88}
    return header_default(), {"height": 56}


# Render sidebar links active state
@app.callback(
    Output("nav-items", "children"),
    Input("url", "pathname"),
)
def render_nav(pathname):
    pathname = pathname or "/"
    return [make_navlink(item, pathname) for item in NAV]


# Router → main content
@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
)
def route(pathname):
    p = pathname or "/"
    if p in ("/", "/dashboard"):
        return dash_page.page()
    if p.startswith("/investments"):
        return inv.page_for(p)
    return dmc.Center(dmc.Text("Not found", c="gray.6"), mih="60vh")


# Tabs inside investments header → swap body
@app.callback(
    Output("invest-body", "children"),
    Input("url", "pathname"),
    Input("invest-tabs", "value"),
    prevent_initial_call=True,
)
def update_invest_body(pathname, tab):
    if not (pathname and pathname.startswith("/investments")):
        raise dash.exceptions.PreventUpdate
    if tab in (None, "overview"):
        from components.sections import (
            assets_section_card,
            overview_card,
            sold_investments_card,
        )

        return [overview_card(), assets_section_card(), sold_investments_card()]
    from components.sections import transactions_card

    return [transactions_card()]


# Drawers (columns + tx filter)
@app.callback(
    Output("tx-filter-drawer", "opened"),
    Input("tx-filter-btn", "n_clicks"),
    Input("tx-filter-apply", "n_clicks"),
    State("tx-filter-drawer", "opened"),
    prevent_initial_call=True,
)
def _toggle_tx_filter(n_open, n_apply, opened):
    trig = ctx.triggered_id
    if trig == "tx-filter-btn":
        return True
    if trig == "tx-filter-apply":
        return False
    return opened


@app.callback(
    Output("assets-cols-drawer", "opened"),
    Output("sold-cols-drawer", "opened"),
    Input("assets-cols-btn", "n_clicks"),
    Input("sold-cols-btn", "n_clicks"),
    Input("assets-cols-save", "n_clicks"),
    Input("sold-cols-save", "n_clicks"),
    State("assets-cols-drawer", "opened"),
    State("sold-cols-drawer", "opened"),
    prevent_initial_call=True,
)
def toggle_columns_drawers(n_a_btn, n_s_btn, n_a_save, n_s_save, a_open, s_open):
    trig = ctx.triggered_id
    if trig == "assets-cols-btn":
        return True, False
    if trig == "sold-cols-btn":
        return False, True
    if trig == "assets-cols-save":
        return False, s_open
    if trig == "sold-cols-save":
        return a_open, False
    return a_open, s_open


if __name__ == "__main__":
    app.run(
        host=HOST,
        port=PORT,
        debug=DASH_DEBUG,
    )
