from datetime import datetime

import dash
import dash_mantine_components as dmc
from dash import Input, Output, State, ctx, dcc

from src.components.headers import header_default, header_investments
from src.components.nav import NAV, make_navlink, sidebar
from src.components.upload import new_portfolio_modal, upload_modal
from src.config.settings import DASH_DEBUG, HOST, PORT
from src.config.ui import DEFAULT_COLOR_SCHEME, mantine_theme
from src.modules.bootstrap import ensure_schema
from src.modules.ingest import ingest_csv_to_portfolio
from src.modules.models import TransactionType
from src.modules.portfolio_store import (
    create_portfolio,
    get_transactions,
    list_portfolios,
)
from src.pages import dashboard as dash_page
from src.pages import investments as inv

app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    title="Portfolio Dashboard",
)
server = app.server

# Create tables at startup
ensure_schema()

# --- Layout (AppShell expects header/navbar/main as children) ---

app.layout = dmc.MantineProvider(
    theme=mantine_theme(),
    forceColorScheme=DEFAULT_COLOR_SCHEME,
    children=[
        dcc.Location(id="url"),
        dcc.Store(id="portfolios-refresh", data=0),
        dcc.Store(id="tx-sort-state", data={}),  # ← ADD THIS LINE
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
        # Global modals
        new_portfolio_modal(),
        upload_modal(),
    ],
)
# =============================================================================
# ALL CALLBACKS - Replace everything after app.layout with this
# =============================================================================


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


# Sidebar active state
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
        from src.components.sections import (
            assets_section_card,
            overview_card,
            sold_investments_card,
        )

        return [overview_card(), assets_section_card(), sold_investments_card()]
    from src.components.sections import transactions_card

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


# --- New portfolio modal: single callback owner ---
@app.callback(
    Output("new-portfolio-modal", "opened"),
    Input("btn-new-portfolio", "n_clicks"),
    Input("new-portfolio-cancel", "n_clicks"),
    Input("new-portfolio-create", "n_clicks"),
    State("new-portfolio-modal", "opened"),
    prevent_initial_call=True,
)
def control_new_portfolio_modal(n_open, n_cancel, n_create, opened):
    if not ctx.triggered_id:
        raise dash.exceptions.PreventUpdate
    trig = ctx.triggered_id
    if trig == "btn-new-portfolio" and n_open:
        return True
    if trig in ("new-portfolio-cancel", "new-portfolio-create"):
        return False
    raise dash.exceptions.PreventUpdate


# Create portfolio → refresh lists + select it + clear input
@app.callback(
    Output("portfolios-refresh", "data"),
    Output("portfolio-select", "value"),
    Output("new-portfolio-name", "value"),
    Input("new-portfolio-create", "n_clicks"),
    State("new-portfolio-name", "value"),
    State("portfolios-refresh", "data"),
    prevent_initial_call=True,
)
def create_portfolio_cb(n, name, tick):
    if not n:
        raise dash.exceptions.PreventUpdate
    nm = (name or "").strip()
    if not nm:
        raise dash.exceptions.PreventUpdate
    p = create_portfolio(nm)
    return ((tick or 0) + 1, str(p["id"]), "")


# Load portfolios into header select
@app.callback(
    Output("portfolio-select", "data"),
    Input("portfolios-refresh", "data"),
)
def load_portfolios_cb(_):
    return list_portfolios()


# --- Upload modal: single callback owner ---
@app.callback(
    Output("csv-upload-modal", "opened"),
    Input("btn-add-asset", "n_clicks"),
    Input("csv-upload-cancel", "n_clicks"),
    State("csv-upload-modal", "opened"),
    prevent_initial_call=True,
)
def control_upload_modal(n_open, n_cancel, opened):
    if not ctx.triggered_id:
        raise dash.exceptions.PreventUpdate
    trig = ctx.triggered_id
    if trig == "btn-add-asset" and n_open:
        return True
    if trig == "csv-upload-cancel":
        return False
    raise dash.exceptions.PreventUpdate


# Upload CSV into the selected portfolio
@app.callback(
    Output("upload-status-modal", "children"),
    Output("upload-status-modal", "color"),
    Output("upload-status-modal", "title"),
    Input("csv-upload", "contents"),
    State("portfolio-select", "value"),
    prevent_initial_call=True,
)
def handle_csv_upload(contents, selected_pid):
    if not contents:
        raise dash.exceptions.PreventUpdate
    if not selected_pid:
        return ("Please select or create a portfolio first.", "yellow", "No portfolio selected")
    try:
        n = ingest_csv_to_portfolio(contents, int(selected_pid))
        return (
            f"Imported {n} rows into portfolio ID {selected_pid}.",
            "green",
            "Import successful",
        )
    except Exception as e:
        return (str(e), "red", "Import failed")


# =============================================================================
# BULLETPROOF DMC TABLE SORTING
# =============================================================================


# 1. Update sort state when buttons clicked
@app.callback(
    Output("tx-sort-col", "data"),
    Output("tx-sort-dir", "data"),
    Output("sort-icon-date", "icon"),
    Output("sort-icon-name", "icon"),
    Output("sort-icon-type", "icon"),
    Output("sort-icon-fees", "icon"),
    Output("sort-icon-amount", "icon"),
    Output("sort-icon-date", "color"),
    Output("sort-icon-name", "color"),
    Output("sort-icon-type", "color"),
    Output("sort-icon-fees", "color"),
    Output("sort-icon-amount", "color"),
    Input("sort-btn-date", "n_clicks"),
    Input("sort-btn-name", "n_clicks"),
    Input("sort-btn-type", "n_clicks"),
    Input("sort-btn-fees", "n_clicks"),
    Input("sort-btn-amount", "n_clicks"),
    State("tx-sort-col", "data"),
    State("tx-sort-dir", "data"),
    prevent_initial_call=True,
)
def update_sort(n_date, n_name, n_type, n_fees, n_amount, current_col, current_dir):
    """Update sort when any sort button is clicked"""

    triggered = ctx.triggered_id
    if not triggered:
        raise dash.exceptions.PreventUpdate

    # Map button ID to column name
    col_map = {
        "sort-btn-date": "date",
        "sort-btn-name": "name",
        "sort-btn-type": "type",
        "sort-btn-fees": "fees",
        "sort-btn-amount": "amount",
    }

    clicked_col = col_map.get(triggered)
    if not clicked_col:
        raise dash.exceptions.PreventUpdate

    # Toggle direction if same column, else default to desc
    if clicked_col == current_col:
        new_dir = "asc" if current_dir == "desc" else "desc"
    else:
        new_dir = "desc"

    # Update icons
    inactive_icon = "mdi:unfold-more-horizontal"
    inactive_color = "var(--mantine-color-dimmed)"
    active_color = "var(--mantine-color-text)"

    icons = {
        "date": inactive_icon,
        "name": inactive_icon,
        "type": inactive_icon,
        "fees": inactive_icon,
        "amount": inactive_icon,
    }

    colors = {
        "date": inactive_color,
        "name": inactive_color,
        "type": inactive_color,
        "fees": inactive_color,
        "amount": inactive_color,
    }

    # Set active column icon
    icons[clicked_col] = "mdi:chevron-down" if new_dir == "desc" else "mdi:chevron-up"
    colors[clicked_col] = active_color

    return (
        clicked_col,
        new_dir,
        icons["date"],
        icons["name"],
        icons["type"],
        icons["fees"],
        icons["amount"],
        colors["date"],
        colors["name"],
        colors["type"],
        colors["fees"],
        colors["amount"],
    )


# 2. Load transactions with sorting and filtering
@app.callback(
    Output("transactions-table-body", "children"),
    Output("transactions-count-text", "children"),
    Input("portfolio-select", "value"),
    Input("invest-tabs", "value"),
    Input("tx-sort-col", "data"),
    Input("tx-sort-dir", "data"),
    Input("tx-search", "value"),
    Input("tx-filter-apply", "n_clicks"),
    State("tx-filter-date", "value"),
    State("tx-filter-type", "value"),
    prevent_initial_call=False,
)
def load_transactions_sorted(
    portfolio_id, active_tab, sort_col, sort_dir, search_text, filter_apply, date_range, filter_type
):
    """Load and display transactions with sorting and filtering"""

    # Only load when on transactions tab
    if active_tab != "tx":
        raise dash.exceptions.PreventUpdate

    if not portfolio_id:
        return (
            [
                dmc.TableTr(
                    [
                        dmc.TableTd(
                            dmc.Center(dmc.Text("Please select a portfolio", c="dimmed")),
                            td={"colSpan": 6},
                            style={"height": 90},
                        )
                    ]
                )
            ],
            "0 Transactions",
        )

    try:
        # Get all transactions
        transactions = get_transactions(int(portfolio_id))

        if not transactions:
            return (
                [
                    dmc.TableTr(
                        [
                            dmc.TableTd(
                                dmc.Center(dmc.Text("No transactions available", c="dimmed")),
                                td={"colSpan": 6},
                                style={"height": 90},
                            )
                        ]
                    )
                ],
                "0 Transactions",
            )

        # --- FILTERING ---

        # Search filter (ticker AND company name)
        if search_text and search_text.strip():
            search_lower = search_text.lower().strip()
            transactions = [
                txn
                for txn in transactions
                if (txn.symbol and search_lower in txn.symbol.lower())
                or (txn.name and search_lower in txn.name.lower())
            ]

        # Date range filter
        if ctx.triggered_id == "tx-filter-apply" and date_range and len(date_range) == 2:
            start_date, end_date = date_range
            if start_date:
                start_dt = datetime.combine(start_date, datetime.min.time())
                transactions = [txn for txn in transactions if txn.date >= start_dt]
            if end_date:
                end_dt = datetime.combine(end_date, datetime.max.time())
                transactions = [txn for txn in transactions if txn.date <= end_dt]

        # Type filter
        if ctx.triggered_id == "tx-filter-apply" and filter_type:
            type_mapping = {
                "buy": TransactionType.BUY,
                "sell": TransactionType.SELL,
                "div": TransactionType.DIVIDEND,
                "fee": TransactionType.FEE,
                "deposit": TransactionType.PAYMENT,
            }
            filter_txn_type = type_mapping.get(filter_type)
            if filter_txn_type:
                transactions = [
                    txn for txn in transactions if txn.transaction_type == filter_txn_type
                ]

        # --- SORTING ---

        reverse = sort_dir == "desc"

        if sort_col == "date":
            transactions.sort(key=lambda t: t.date, reverse=reverse)
        elif sort_col == "name":
            transactions.sort(key=lambda t: (t.symbol or "").lower(), reverse=reverse)
        elif sort_col == "type":
            transactions.sort(key=lambda t: t.transaction_type.value, reverse=reverse)
        elif sort_col == "fees":
            transactions.sort(key=lambda t: t.costs, reverse=reverse)
        elif sort_col == "amount":
            transactions.sort(key=lambda t: t.net_amount, reverse=reverse)
        else:
            transactions.sort(key=lambda t: t.date, reverse=True)

        # --- BUILD TABLE ---

        rows = []
        for txn in transactions:
            type_display = {
                TransactionType.BUY: "Buy",
                TransactionType.SELL: "Sell",
                TransactionType.DIVIDEND: "Dividend",
                TransactionType.FEE: "Fee",
                TransactionType.INTEREST: "Interest",
                TransactionType.PAYMENT: "Deposit",
                TransactionType.MERGER: "Merger",
                TransactionType.FX_CREDIT: "FX Credit",
                TransactionType.FX_DEBIT: "FX Debit",
                TransactionType.EXCHANGE_FEE_RECTIF: "Fee Adjustment",
                TransactionType.TWINT: "Twint",
                TransactionType.UNKNOWN: "Unknown",
            }.get(txn.transaction_type, txn.transaction_type.value)

            type_color = {
                TransactionType.BUY: "blue",
                TransactionType.SELL: "orange",
                TransactionType.DIVIDEND: "green",
                TransactionType.FEE: "red",
                TransactionType.INTEREST: "teal",
                TransactionType.PAYMENT: "grape",
                TransactionType.MERGER: "violet",
                TransactionType.FX_CREDIT: "cyan",
                TransactionType.FX_DEBIT: "pink",
                TransactionType.EXCHANGE_FEE_RECTIF: "lime",
                TransactionType.TWINT: "indigo",
                TransactionType.UNKNOWN: "gray",
            }.get(txn.transaction_type, "gray")

            row = dmc.TableTr(
                [
                    dmc.TableTd(dmc.Text(txn.date.strftime("%d.%m.%Y %H:%M"), size="sm")),
                    dmc.TableTd(
                        dmc.Stack(
                            [
                                dmc.Text(txn.symbol or "-", fw=500, size="sm"),
                                (
                                    dmc.Text(txn.name or "-", size="xs", c="dimmed", lineClamp=1)
                                    if txn.name
                                    else None
                                ),
                            ],
                            gap=2,
                        )
                        if txn.symbol
                        else dmc.Text("-", c="dimmed")
                    ),
                    dmc.TableTd(
                        dmc.Badge(type_display, color=type_color, variant="light", size="sm")
                    ),
                    dmc.TableTd(
                        dmc.Stack(
                            [
                                (
                                    dmc.Text(f"{txn.quantity:,.4f}", size="sm")
                                    if txn.quantity != 0
                                    else dmc.Text("-", c="dimmed")
                                ),
                                (
                                    dmc.Text(
                                        f"@ {txn.unit_price:,.2f} {txn.currency}",
                                        size="xs",
                                        c="dimmed",
                                    )
                                    if txn.unit_price != 0
                                    else None
                                ),
                            ],
                            gap=2,
                        )
                        if txn.quantity != 0 or txn.unit_price != 0
                        else dmc.Text("-", c="dimmed")
                    ),
                    dmc.TableTd(
                        dmc.Text(f"{txn.costs:,.2f} {txn.currency}", size="sm", c="red")
                        if txn.costs != 0
                        else dmc.Text("-", c="dimmed")
                    ),
                    dmc.TableTd(
                        dmc.Text(
                            f"{txn.net_amount:+,.2f} {txn.currency}",
                            size="sm",
                            fw=500,
                            c=(
                                "green"
                                if txn.net_amount > 0
                                else "red" if txn.net_amount < 0 else "dimmed"
                            ),
                        )
                    ),
                ]
            )
            rows.append(row)

        count_text = f"{len(transactions)} Transaction{'s' if len(transactions) != 1 else ''}"
        return rows, count_text

    except Exception as e:
        print(f"Error loading transactions: {e}")
        import traceback

        traceback.print_exc()
        return (
            [
                dmc.TableTr(
                    [
                        dmc.TableTd(
                            dmc.Alert(f"Error: {str(e)}", color="red"),
                            td={"colSpan": 6},
                        )
                    ]
                )
            ],
            "Error",
        )


# 3. Clear filters
@app.callback(
    Output("tx-filter-date", "value"),
    Output("tx-filter-type", "value"),
    Input("tx-filter-clear", "n_clicks"),
    prevent_initial_call=True,
)
def clear_filters(n_clicks):
    """Clear all filters"""
    return None, None


if __name__ == "__main__":
    app.run(
        host=HOST,
        port=PORT,
        debug=DASH_DEBUG,
    )
