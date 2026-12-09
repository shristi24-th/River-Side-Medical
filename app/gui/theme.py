from tkinter import ttk

PALETTE = {
    "bg": "#F7F8FA",
    "surface": "#FFFFFF",
    "surface_alt": "#F8FAFC",
    "border": "#E2E8F0",
    "text": "#0F172A",
    "muted": "#64748B",
    "accent": "#0F766E",
    "accent_hover": "#115E59",
    "accent_soft": "#CCFBF1",
    "danger": "#B91C1C",
    "danger_soft": "#FEE2E2",
    "table_header": "#F1F5F9",
}

FONT_FAMILY = "Segoe UI"


def apply_minimal_theme(root):
    """Configure a clean, minimalist light theme across all ttk widgets."""
    root.configure(bg=PALETTE["bg"])

    style = ttk.Style(root)
    style.theme_use("clam")

    # Base frames and labels
    style.configure("TFrame", background=PALETTE["bg"])
    style.configure("Surface.TFrame", background=PALETTE["surface"])
    style.configure(
        "Card.TFrame",
        background=PALETTE["surface"],
        borderwidth=1,
        relief="solid",
    )
    style.configure(
        "Divider.TFrame",
        background=PALETTE["border"],
    )

    style.configure(
        "TLabel",
        background=PALETTE["bg"],
        foreground=PALETTE["text"],
        font=(FONT_FAMILY, 10),
    )
    style.configure(
        "Surface.TLabel",
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        font=(FONT_FAMILY, 10),
    )
    style.configure(
        "Muted.TLabel",
        background=PALETTE["bg"],
        foreground=PALETTE["muted"],
        font=(FONT_FAMILY, 9),
    )
    style.configure(
        "SurfaceMuted.TLabel",
        background=PALETTE["surface"],
        foreground=PALETTE["muted"],
        font=(FONT_FAMILY, 9),
    )
    style.configure(
        "Title.TLabel",
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        font=(FONT_FAMILY, 15, "bold"),
    )
    style.configure(
        "KpiLabel.TLabel",
        background=PALETTE["surface"],
        foreground=PALETTE["muted"],
        font=(FONT_FAMILY, 9),
    )
    style.configure(
        "KpiValue.TLabel",
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        font=(FONT_FAMILY, 14, "bold"),
    )

    # LabelFrames (cards)
    style.configure(
        "TLabelframe",
        background=PALETTE["surface"],
        bordercolor=PALETTE["border"],
        borderwidth=1,
        relief="solid",
    )
    style.configure(
        "TLabelframe.Label",
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        font=(FONT_FAMILY, 10, "bold"),
    )

    # Inputs
    style.configure(
        "TEntry",
        fieldbackground=PALETTE["surface"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["border"],
        darkcolor=PALETTE["border"],
        padding=(8, 5),
        font=(FONT_FAMILY, 10),
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", PALETTE["accent"])],
        lightcolor=[("focus", PALETTE["accent"])],
        fieldbackground=[("readonly", PALETTE["surface_alt"])],
    )

    style.configure(
        "TCombobox",
        fieldbackground=PALETTE["surface"],
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        arrowcolor=PALETTE["muted"],
        padding=(8, 4),
        font=(FONT_FAMILY, 10),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", PALETTE["surface"])],
        bordercolor=[("focus", PALETTE["accent"])],
    )

    style.configure(
        "TSpinbox",
        fieldbackground=PALETTE["surface"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        padding=(6, 4),
        font=(FONT_FAMILY, 10),
    )

    # Buttons
    style.configure(
        "TButton",
        background=PALETTE["surface"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["surface"],
        darkcolor=PALETTE["border"],
        padding=(12, 6),
        font=(FONT_FAMILY, 9, "bold"),
        relief="flat",
    )
    style.map(
        "TButton",
        background=[("active", PALETTE["table_header"]), ("pressed", PALETTE["border"])],
    )

    style.configure(
        "Accent.TButton",
        background=PALETTE["accent"],
        foreground="#FFFFFF",
        bordercolor=PALETTE["accent"],
        lightcolor=PALETTE["accent"],
        darkcolor=PALETTE["accent"],
        padding=(14, 6),
        font=(FONT_FAMILY, 9, "bold"),
        relief="flat",
    )
    style.map(
        "Accent.TButton",
        background=[("active", PALETTE["accent_hover"]), ("pressed", PALETTE["accent_hover"])],
    )

    style.configure(
        "Danger.TButton",
        background=PALETTE["surface"],
        foreground=PALETTE["danger"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["surface"],
        darkcolor=PALETTE["border"],
        padding=(12, 6),
        font=(FONT_FAMILY, 9, "bold"),
        relief="flat",
    )
    style.map(
        "Danger.TButton",
        background=[("active", PALETTE["danger_soft"]), ("pressed", PALETTE["danger_soft"])],
    )

    # Notebook tabs
    style.configure(
        "TNotebook",
        background=PALETTE["bg"],
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "TNotebook.Tab",
        background=PALETTE["bg"],
        foreground=PALETTE["muted"],
        padding=(14, 8),
        font=(FONT_FAMILY, 9, "bold"),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", PALETTE["surface"]), ("active", PALETTE["table_header"])],
        foreground=[("selected", PALETTE["accent"]), ("active", PALETTE["text"])],
        expand=[("selected", (0, 0, 0, 2))],
    )

    # Treeview tables
    style.configure(
        "Treeview",
        background=PALETTE["surface"],
        fieldbackground=PALETTE["surface"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        rowheight=28,
        font=(FONT_FAMILY, 9),
    )
    style.configure(
        "Treeview.Heading",
        background=PALETTE["table_header"],
        foreground=PALETTE["text"],
        bordercolor=PALETTE["border"],
        relief="flat",
        padding=(8, 6),
        font=(FONT_FAMILY, 9, "bold"),
    )
    style.map(
        "Treeview.Heading",
        background=[("active", PALETTE["border"])],
    )
    style.map(
        "Treeview",
        background=[("selected", PALETTE["accent_soft"])],
        foreground=[("selected", PALETTE["text"])],
    )

    # Scrollbars
    style.configure(
        "TScrollbar",
        background=PALETTE["table_header"],
        troughcolor=PALETTE["bg"],
        bordercolor=PALETTE["bg"],
        arrowcolor=PALETTE["muted"],
        relief="flat",
    )
