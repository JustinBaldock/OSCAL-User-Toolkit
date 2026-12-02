"""
tab_utils.py — Small shared helpers for tab widgets.

is_tab_active() is used by every tab's mousewheel-scroll guard
(bind_all("<MouseWheel>") fires regardless of which tab is visible, so
each tab checks whether it's the active one before scrolling).

app.py groups several tabs under an outer Notebook tab that itself
contains an inner Notebook (Data / System Overview / Audit — see
_build_notebook()), so "is this tab visible" now means walking up through
however many levels of nested ttk.Notebook exist, not just checking one
immediate parent's selection.

Tooltip is a small hover-label helper — see usability_review.md §2/§6/§10
(recognition rather than recall): icon-only toolbar buttons like "📥" or
"🔄" don't self-explain, so attach_tooltip() lets a widget name what it
does without needing a permanently-visible label next to every icon.
"""

import tkinter as tk
from tkinter import ttk


def attach_tooltip(widget, text, colors=None, delay_ms=500):
    """
    Show `text` in a small popup near `widget` after the mouse hovers over
    it for `delay_ms`, and hide it on mouse-out or click.

    Parameters:
        widget   - Any tkinter/ttk widget (Button, Label, Entry, ...).
        text     - The tooltip text to show.
        colors   - Optional theme colors dict (see app.py's DARK_COLORS/
                   LIGHT_COLORS). If omitted, uses a plain black-on-pale-
                   yellow tooltip regardless of the app's current theme.
        delay_ms - Hover delay before the tooltip appears (default 500ms —
                   long enough that moving the mouse across the toolbar
                   doesn't flash a tooltip on every button it passes over).

    Usage:
        attach_tooltip(save_btn, "Save this component to the Library", COLORS)
    """
    state = {"after_id": None, "popup": None}

    def show():
        """Create and display the tooltip: a small borderless window just below the widget."""
        if state["popup"] is not None:
            return
        x = widget.winfo_rootx() + widget.winfo_width() // 2
        y = widget.winfo_rooty() + widget.winfo_height() + 4
        popup = tk.Toplevel(widget)
        popup.wm_overrideredirect(True)   # No title bar/border
        popup.wm_geometry(f"+{x}+{y}")
        bg = colors["HEADER_BG"] if colors else "#ffffe0"
        fg = colors["TEXT"]      if colors else "#000000"
        tk.Label(
            popup, text=text, bg=bg, fg=fg, font=("Helvetica", 9),
            padx=8, pady=4, relief="solid", borderwidth=1,
        ).pack()
        state["popup"] = popup

    def hide(_event=None):
        """Cancel any pending tooltip and close the tooltip window if it is showing."""
        if state["after_id"] is not None:
            widget.after_cancel(state["after_id"])
            state["after_id"] = None
        if state["popup"] is not None:
            state["popup"].destroy()
            state["popup"] = None

    def schedule(_event=None):
        """Start the hover timer; the tooltip appears after `delay_ms` unless the mouse leaves first."""
        hide()
        state["after_id"] = widget.after(delay_ms, show)

    widget.bind("<Enter>", schedule, add="+")
    widget.bind("<Leave>", hide, add="+")
    widget.bind("<ButtonPress>", hide, add="+")


def make_collapsible(parent, title, colors, start_expanded=True):
    """
    Build a collapsible section: a clickable header bar (▼/▶ + title) and
    a body frame that's shown/hidden by clicking it.

    Addresses usability_review.md #2/#8: sections with no visual cue that
    they're collapsible, and — for the metadata cards this was built for —
    reducing how much vertical space document-metadata fields (version,
    UUIDs, revision history, creator, links) take up by default, since
    they're consulted far less often than the fields below them.

    Parameters:
        parent         - Widget to pack this section into.
        title          - Header text, shown after the ▼/▶ arrow.
        colors         - The app's colour dict (COLORS/DARK_COLORS/etc.).
        start_expanded - Whether the body starts visible (default True,
                          so existing behaviour/layout doesn't change for
                          anyone who hasn't collapsed anything yet).

    Returns:
        The body Frame — pack whatever content belongs in this section
        into it, exactly as if it were `parent`.

    Usage:
        body = make_collapsible(parent, "Document Metadata", C)
        tk.Label(body, text="...").pack(...)
    """
    state = {"expanded": start_expanded}

    section = tk.Frame(parent, bg=colors["CARD_BG"], highlightthickness=1,
                        highlightbackground=colors["HEADER_BG"])
    section.pack(fill="x", padx=20, pady=(10, 4))

    header = tk.Frame(section, bg=colors["HEADER_BG"], cursor="hand2")
    header.pack(fill="x")
    arrow_lbl = tk.Label(
        header, text="▼" if start_expanded else "▶",
        bg=colors["HEADER_BG"], fg=colors["ACCENT"], font=("Helvetica", 10, "bold"),
    )
    arrow_lbl.pack(side="left", padx=(10, 4), pady=4)
    tk.Label(
        header, text=title, bg=colors["HEADER_BG"], fg=colors["ACCENT"],
        font=("Helvetica", 10, "bold"),
    ).pack(side="left", pady=4)

    body = tk.Frame(section, bg=colors["CARD_BG"])
    if start_expanded:
        body.pack(fill="x")

    def toggle(_event=None):
        """Click handler: expand or collapse the section, flipping the arrow (▼ open, ▶ closed)."""
        state["expanded"] = not state["expanded"]
        if state["expanded"]:
            body.pack(fill="x")
            arrow_lbl.config(text="▼")
        else:
            body.pack_forget()
            arrow_lbl.config(text="▶")

    header.bind("<Button-1>", toggle)
    for child in header.winfo_children():
        child.bind("<Button-1>", toggle)

    return body


def is_tab_active(widget):
    """
    Return True if `widget` is currently visible: it is the selected tab
    of its immediate parent Notebook, that parent is itself the selected
    tab of ITS parent Notebook, and so on up to the window.

    Works for any nesting depth (including zero — a tab with no Notebook
    ancestor at all is trivially "active"), unlike checking only the
    immediate parent's .select(), which is resilient to tab reordering
    but not to nesting.
    """
    current = widget
    parent = widget.master
    while parent is not None:
        if hasattr(parent, "select") and parent.select() != str(current):
            return False
        current = parent
        parent = getattr(parent, "master", None)
    return True


def style_ttk(root, colors):
    """
    Apply custom colours and fonts to ttk (themed) widgets.

    ttk widgets (Treeview, Combobox, Scrollbar, Notebook, etc.) have a
    separate styling system from plain tk widgets. Overrides the default
    'clam' theme with the app's colour palette.

    Parameters:
        root   - Any live Tk widget (usually the app's root window) —
                 ttk.Style() needs a widget to attach to, but doesn't care
                 which one; styles apply application-wide either way.
        colors - The active colour dict (COLORS from app.py, or a copy) —
                 passed explicitly rather than imported, since this function
                 has no other reason to depend on app.py.

    Called once at startup and again by app.py's set_theme() whenever the
    dark/light palette changes, so ttk widgets pick up the new colours
    immediately (plain tk widgets are handled separately — see set_theme()'s
    own docstring for why).
    """
    C = colors
    s = ttk.Style(root)
    s.theme_use("clam")   # 'clam' is a clean theme that accepts overrides

    # Treeview (the table/list widget used in both tabs)
    s.configure(
        "Treeview",
        background=C["SIDEBAR_BG"], foreground=C["TEXT"],
        fieldbackground=C["SIDEBAR_BG"],
        borderwidth=0, font=("Helvetica", 11), rowheight=26,
    )
    s.configure(
        "Treeview.Heading",   # Column header row
        background=C["HEADER_BG"], foreground=C["ACCENT"],
        font=("Helvetica", 11, "bold"), relief="flat",
    )
    # Change selected row colour
    s.map("Treeview",
          background=[("selected", C["ACCENT"])],
          foreground=[("selected", C["BG"])])

    # Scrollbars (both vertical and horizontal)
    for orient in ("Vertical", "Horizontal"):
        s.configure(
            f"{orient}.TScrollbar",
            background=C["HEADER_BG"], troughcolor=C["SIDEBAR_BG"],
            borderwidth=0, arrowcolor=C["SUBTEXT"],
        )

    # Combobox (dropdown)
    s.configure(
        "TCombobox",
        fieldbackground=C["HEADER_BG"], background=C["HEADER_BG"],
        foreground=C["TEXT"], selectbackground=C["ACCENT"],
        selectforeground=C["BG"],
    )
    s.map("TCombobox",
          fieldbackground=[("readonly", C["HEADER_BG"])],
          foreground=[("readonly", C["TEXT"])])

    # Notebook (the tabbed container)
    s.configure("TNotebook", background=C["BG"], borderwidth=0)
    s.configure(
        "TNotebook.Tab",   # Individual tab labels
        background=C["HEADER_BG"], foreground=C["SUBTEXT"],
        padding=[14, 6], font=("Helvetica", 11),
    )
    # Active tab gets a different colour
    s.map("TNotebook.Tab",
          background=[("selected", C["CARD_BG"])],
          foreground=[("selected", C["ACCENT"])])


# Tracks the Tcl command name behind whichever tab most recently bound the
# The handler bind_mousewheel()'s single, permanent Tcl-level dispatcher
# currently forwards <MouseWheel> events to — see bind_mousewheel() for why
# this indirection exists rather than each tab calling bind_all() directly.
_active_mousewheel_handler = None
_mousewheel_dispatcher_bound = False


def bind_mousewheel(widget, handler):
    """
    Make `handler` the function that responds to the global <MouseWheel>
    sequence, without leaking a new Tcl command every time this is called.

    Every scrollable tab calls this once per _build_canvas(), and
    theme_refresh() (the dark/light toggle) destroys and rebuilds every
    tab's widgets — including re-calling this — each time the theme
    changes. Calling widget.bind_all() directly on every rebuild leaks:
    tkinter's bind_all() never releases the Tcl command behind a previous
    binding when called again, so each theme toggle would leak one
    Tcl-level command holding a live reference to the OLD tab instance's
    bound method — keeping that entire old tab (and everything it
    references: loaded SSPs, components, capabilities, all of it)
    permanently unreachable to Python's garbage collector, for the life
    of the process. (An earlier version of this function tried tracking
    bind_all()'s returned funcid and calling deletecommand() on the
    previous one before creating a new one — that also fixed the leak,
    but raises a TclError later whenever the ORIGINAL widget that
    registered the now-manually-deleted command is itself destroyed,
    since tkinter's own per-widget cleanup tries to delete the same
    command a second time. Confirmed by exercising both approaches with a
    weakref test before settling on this one.)

    Instead, bind_all() is called exactly ONCE for the lifetime of the
    process, wiring a single, permanent dispatcher function to the Tcl
    <MouseWheel> event. Every call to this function after the first just
    reassigns which Python handler that dispatcher forwards to — a plain
    module-level variable reassignment, not a new Tcl command — so the
    previous handler (and whatever tab instance it was bound to) has no
    remaining reference from the Tcl layer and is free to be garbage
    collected normally, and no widget's own command bookkeeping is ever
    touched by code outside itself.

    Parameters:
        widget  - Any live widget to bind against on the very first call
                  (bind_all() is global, so which widget doesn't matter).
                  Ignored on every call after the first.
        handler - The mousewheel event handler that should now receive
                  <MouseWheel> events.
    """
    global _active_mousewheel_handler, _mousewheel_dispatcher_bound
    _active_mousewheel_handler = handler
    if not _mousewheel_dispatcher_bound:
        def _dispatch_mousewheel(event):
            """
            The one permanent mouse-wheel listener: forward each event to whichever tab's
            handler is currently registered.
            """
            if _active_mousewheel_handler is not None:
                _active_mousewheel_handler(event)
        widget.bind_all("<MouseWheel>", _dispatch_mousewheel)
        _mousewheel_dispatcher_bound = True


# =============================================================================
# SHARED TAB BEHAVIOUR ("mixins")
#
# Several tabs (AP, AR, POA&M, SSP, Capability, Component) used to each carry
# their OWN identical copy of the methods below. Keeping six copies of the
# same code means a bug fix has to be remembered six times, so the code now
# lives here once.
#
# WHAT IS A MIXIN?
# A mixin is a small class that is never used on its own. Instead, a tab
# "inherits" from it, e.g.
#       class APTab(DialogFieldsMixin, MousewheelScrollMixin, tk.Frame):
# and automatically gains every method the mixin defines, as if the tab had
# written them itself. A tab can still replace (override) any inherited
# method by defining one with the same name.
#
# Every mixin below expects the tab to provide `self._colors` (the shared
# theme dictionary) — that is the only thing they need from the tab.
# =============================================================================

class MousewheelScrollMixin:
    """Adds the mouse-wheel handler used by every scrollable tab form."""

    def _on_mousewheel(self, event):
        """
        Scroll the tab's form canvas when the mouse wheel moves — but only
        if this tab is the one currently visible (the wheel event is global,
        so every tab hears it; see is_tab_active()).

        Requires the tab to have set `self._canvas` to its scroll canvas.
        """
        try:
            if is_tab_active(self):
                self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except tk.TclError:
            pass   # Canvas destroyed/not ready — see SECURE_CODING.md #2


class ScrollableFormMixin(MousewheelScrollMixin):
    """Adds the standard "scrollable form" skeleton used by AP/AR/POA&M."""

    def _build_canvas(self):
        """
        Build a vertically-scrollable area that fills the tab, then ask the
        tab's own `_build_form(form)` to put its widgets inside it.

        Tkinter frames cannot scroll by themselves, so the usual trick is:
        a Canvas (which CAN scroll) holds a Frame (the "form") as a single
        embedded window, and a Scrollbar drives the Canvas.
        """
        C      = self._colors
        canvas = tk.Canvas(self, bg=C["BG"], highlightthickness=0)
        vsb    = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        form = tk.Frame(canvas, bg=C["BG"])
        win  = canvas.create_window((0, 0), window=form, anchor="nw")
        # Whenever the form's size changes, tell the canvas how far it may scroll.
        form.bind("<Configure>",
                  lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        # Keep the form exactly as wide as the canvas so it fills the window.
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        self._canvas = canvas
        bind_mousewheel(canvas, self._on_mousewheel)
        self._build_form(form)


class ModalDialogMixin:
    """Adds the shared pop-up dialog skeleton used by every editor tab."""

    # Smallest width (in pixels) a dialog may have. A tab whose dialogs need
    # a different width just sets its own value, e.g. `_DIALOG_MIN_WIDTH = 420`.
    _DIALOG_MIN_WIDTH = 480

    def _make_dialog(self, title, width=None):
        """
        Create and return a modal pop-up window (a "dialog").

        transient() keeps the dialog stacked above the main window.
        grab_set() makes it modal — all keyboard and mouse events go to this
        dialog until it is closed, so the user cannot click behind it.
        The caller adds content widgets and then calls
        self.wait_window(dlg) to pause until the dialog closes.

        Parameters:
            title - Dialog window title
            width - Minimum window width in pixels (default: the tab's
                    `_DIALOG_MIN_WIDTH`). Height shrinks/grows to fit content.

        Returns:
            A configured tk.Toplevel ready to receive content widgets.
        """
        if width is None:
            width = self._DIALOG_MIN_WIDTH
        C   = self._colors
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.configure(bg=C["BG"])
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        dlg.minsize(width, 10)
        # usability_review.md — Escape always means Cancel.
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        return dlg


class DialogFieldsMixin(ModalDialogMixin):
    """
    Adds the label+input row builders and OK/Cancel buttons used by the
    Assessment Plan, Assessment Results and POA&M dialogs. Each field helper
    places a label in column 0 and its input in column 1 of a grid row.
    """

    def _dlg_field(self, parent, label, row_idx, width=36, default=""):
        """Add a label + single-line text box. Returns its StringVar."""
        C = self._colors
        tk.Label(parent, text=label, bg=C["BG"], fg=C["SUBTEXT"],
                 font=("Helvetica", 10), anchor="w",
                 ).grid(row=row_idx, column=0, sticky="w", padx=12, pady=4)
        v = tk.StringVar(value=default)
        tk.Entry(parent, textvariable=v,
                 bg=C["CARD_BG"], fg=C["TEXT"], insertbackground=C["TEXT"],
                 relief="flat", font=("Helvetica", 10), width=width,
                 highlightthickness=1, highlightbackground=C["HEADER_BG"],
                 ).grid(row=row_idx, column=1, sticky="ew", padx=(0, 12), pady=4)
        return v

    def _dlg_combo(self, parent, label, row_idx, values, default=""):
        """Add a label + drop-down list (pick-only). Returns its StringVar."""
        C = self._colors
        tk.Label(parent, text=label, bg=C["BG"], fg=C["SUBTEXT"],
                 font=("Helvetica", 10), anchor="w",
                 ).grid(row=row_idx, column=0, sticky="w", padx=12, pady=4)
        v = tk.StringVar(value=default)
        ttk.Combobox(parent, textvariable=v, values=values,
                     state="readonly", width=30,
                     ).grid(row=row_idx, column=1, sticky="w",
                            padx=(0, 12), pady=4)
        return v

    def _dlg_text(self, parent, label, row_idx, height=3):
        """Add a label + multi-line text box. Returns the Text widget itself."""
        C = self._colors
        tk.Label(parent, text=label, bg=C["BG"], fg=C["SUBTEXT"],
                 font=("Helvetica", 10), anchor="nw",
                 ).grid(row=row_idx, column=0, sticky="nw", padx=12, pady=4)
        t = tk.Text(parent,
                    bg=C["CARD_BG"], fg=C["TEXT"], insertbackground=C["TEXT"],
                    relief="flat", font=("Helvetica", 10), height=height,
                    wrap="word", padx=6, pady=4,
                    highlightthickness=1, highlightbackground=C["HEADER_BG"])
        t.grid(row=row_idx, column=1, sticky="ew", padx=(0, 12), pady=4)
        return t

    def _ok_cancel(self, dlg, ok_cmd):
        """Add the OK / Cancel button row to the bottom of a dialog."""
        C    = self._colors
        brow = tk.Frame(dlg, bg=C["BG"])
        brow.pack(fill="x", pady=(4, 12), padx=12)
        tk.Button(brow, text="OK", command=ok_cmd,
                  bg=C["GREEN_BG"], fg=C["BUTTON_TEXT"], font=("Helvetica", 10),
                  relief="flat", padx=16, pady=4, cursor="hand2",
                  ).pack(side="left")
        tk.Button(brow, text="Cancel", command=dlg.destroy,
                  bg=C["SECONDARY_BG"], fg=C["BUTTON_TEXT"], font=("Helvetica", 10),
                  relief="flat", padx=12, pady=4, cursor="hand2",
                  ).pack(side="left", padx=8)
