import dash_mantine_components as dmc

def page():
    return dmc.Container([
        dmc.Title("Dashboard", order=2),
        dmc.Text("Dashboard – coming soon.")
    ], size="lg", pt="md")
