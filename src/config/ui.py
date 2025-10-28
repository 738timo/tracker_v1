DEFAULT_COLOR_SCHEME = "dark"

TOKENS = {
    "colors": {
        "brand": [
            "#eef2ff",
            "#e0e7ff",
            "#c7d2fe",
            "#a5b4fc",
            "#818cf8",
            "#7C82FF",
            "#6f74f0",
            "#6469de",
            "#575cc8",
            "#4a4fb2",
        ],
        "gray": [
            "#0b0f14",
            "#11161d",
            "#151c24",
            "#1b242e",
            "#223042",
            "#2a3b50",
            "#33485f",
            "#3f5873",
            "#4a6684",
            "#597a9f",
        ],
    },
    "radius": {"sm": 8, "md": 12, "lg": 16},
    "spacing": {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24},
    "fontFamily": "Inter, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif",
    "shadows": {
        "sm": "0 1px 3px rgba(0,0,0,.08)",
        "md": "0 4px 12px rgba(0,0,0,.10)",
        "lg": "0 10px 25px rgba(0,0,0,.12)",
    },
}


def mantine_theme(scheme: str = DEFAULT_COLOR_SCHEME) -> dict:
    return {
        "colorScheme": scheme,
        "fontFamily": TOKENS["fontFamily"],
        "primaryColor": "brand",
        "primaryShade": 5,
        "colors": TOKENS["colors"],
        "defaultRadius": "lg",
        "headings": {
            "sizes": {
                "h1": {"fontSize": "32px", "fontWeight": 700, "lineHeight": 1.2},
                "h2": {"fontSize": "26px", "fontWeight": 700, "lineHeight": 1.25},
                "h3": {"fontSize": "22px", "fontWeight": 600, "lineHeight": 1.3},
            }
        },
        "components": {
            "Button": {"defaultProps": {"size": "md"}},
            "Paper": {"defaultProps": {"shadow": "sm", "radius": "lg"}},
            "Card": {"defaultProps": {"shadow": "sm", "radius": "lg", "withBorder": True}},
            "Container": {"defaultProps": {"size": "xl"}},
        },
    }
