import dash_mantine_components as dmc
from dash_iconify import DashIconify

NAV = [
    {"path": "/", "label": "Dashboard", "icon": "mdi:view-dashboard"},
    {
        "path": "/investments",
        "label": "Investments",
        "icon": "mdi:chart-line",
        "children": [
            {"path": "/investments/analysis", "label": "Analysis", "icon": "mdi:magnify"},
            {"path": "/investments/dividends", "label": "Dividends", "icon": "mdi:cash-multiple"},
            {
                "path": "/investments/fees",
                "label": "Fees & Others",
                "icon": "mdi:receipt-text-outline",
            },
        ],
    },
]


def is_active(pathname: str, item_path: str) -> bool:
    if item_path == "/":
        return pathname == "/"
    return pathname == item_path or pathname.startswith(item_path + "/")


def any_child_active(pathname: str, children: list) -> bool:
    return any(is_active(pathname, c["path"]) for c in (children or []))


def make_navlink(item: dict, pathname: str):
    return dmc.NavLink(
        className="navlink",
        label=item["label"],
        href=item["path"],
        leftSection=DashIconify(icon=item["icon"], width=20),
        active=is_active(pathname, item["path"]),
        opened=any_child_active(pathname, item.get("children", [])),
        children=(
            [
                dmc.NavLink(
                    className="navlink",
                    label=child["label"],
                    href=child["path"],
                    leftSection=DashIconify(icon=child["icon"], width=18),
                    active=is_active(pathname, child["path"]),
                )
                for child in item.get("children", [])
            ]
            if item.get("children")
            else None
        ),
    )


def sidebar(pathname: str = "/"):
    return dmc.AppShellNavbar(
        id="navbar",
        className="sidebar",
        children=[
            dmc.Box(
                dmc.Group(), style={"borderBottom": "1px solid var(--mantine-color-default-border)"}
            ),
            dmc.ScrollArea(
                dmc.Stack(
                    id="nav-items", gap=4, children=[make_navlink(item, pathname) for item in NAV]
                ),
                type="hover",
                style={"flex": 1, "padding": "6px"},
            ),
            dmc.Box(
                dmc.Group(
                    [
                        dmc.Tooltip(
                            label="Settings",
                            position="right",
                            children=dmc.ActionIcon(
                                DashIconify(icon="mdi:cog-outline", width=20),
                                variant="light",
                                radius="xl",
                            ),
                        ),
                        dmc.Tooltip(
                            label="Profile",
                            position="right",
                            children=dmc.ActionIcon(
                                DashIconify(icon="mdi:account-circle-outline", width=20),
                                variant="light",
                                radius="xl",
                            ),
                        ),
                    ],
                    justify="center",
                    gap="md",
                    px="md",
                    py="sm",
                ),
                style={"borderTop": "1px solid var(--mantine-color-default-border)"},
            ),
        ],
    )
