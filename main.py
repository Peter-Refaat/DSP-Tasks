import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from tkinter import ttk
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from DSP_Task_TEST_functions import ReadSignalFile

from dsp_functions import (
    Signal,
    add_signals,
    multiply_signal_by_const,
    subtract_signals,
    shift_signal,
    reverse_signal,
    moving_average,
    first_derivative,
    second_derivative,
    convolute,
    generate_sinusoidal_signal,
    quantize_signal,
    discrete_fourier_transform,
    inverse_discrete_fourier_transform,
    get_frequency_bins,
    direct_correlation,
    calculate_time_delay,
    classify_by_correlation,
    design_fir_filter,
    fast_convolute
)


class DSPApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DSP Studio")
        self.root.geometry("1480x900")
        self.root.minsize(1180, 760)
        self.root.configure(bg="#0b1220")

        self._configure_styles()

        # Loaded signals
        self.signals: list[Signal] = []
        self.selection_order: list[int] = []
        self.signal_vars: list[tk.BooleanVar] = []
        self.display_mode = tk.StringVar(value="discrete")
        self.current_plot_signals: list[Signal] = []
        self.current_plot_titles: list[str] = []
        self.status_text = tk.StringVar(
            value="Ready. Load or generate a signal to begin."
        )
        self.selection_summary = tk.StringVar(
            value="0 signals loaded · 0 selected"
        )
        self.plot_title = tk.StringVar(value="No signal displayed")

        # ====================================================
        # MAIN FRAMES
        # ====================================================

        self.main_frame = ttk.Frame(root, padding=(22, 18))
        self.main_frame.pack(
            fill=tk.BOTH,
            expand=True
        )
        self.main_frame.columnconfigure(1, weight=1)
        self.main_frame.rowconfigure(1, weight=1)

        self.header_frame = ttk.Frame(self.main_frame)
        self.header_frame.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 18)
        )
        self.header_frame.columnconfigure(0, weight=1)

        ttk.Label(
            self.header_frame,
            text="DSP Studio",
            style="Title.TLabel"
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self.header_frame,
            text="Load, generate, visualize, and process discrete-time signals",
            style="Subtitle.TLabel"
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        ttk.Label(
            self.header_frame,
            textvariable=self.status_text,
            style="Status.TLabel"
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        self.sidebar_frame = ttk.Frame(
            self.main_frame,
            style="Sidebar.TFrame",
        )
        self.sidebar_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 18)
        )
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.configure(width=380)
        self.sidebar_frame.columnconfigure(0, weight=1)
        self.sidebar_frame.rowconfigure(0, weight=1)
        self.control_frame = ttk.Frame(
            self.sidebar_frame,
            style="SidebarContent.TFrame",
            padding=(14, 12)
        )
        self.control_frame.grid(row=0, column=0, sticky="nsew")
        self.control_frame.rowconfigure(1, weight=1)
        self.control_frame.columnconfigure(0, weight=1)

        self.tabs = ttk.Notebook(self.control_frame)
        self.tabs.pack(fill=tk.BOTH, expand=True)
        self.generate_tab = ttk.Frame(self.tabs, padding=12)
        self.process_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.generate_tab, text="Generate")
        self.tabs.add(self.process_tab, text="Process")
        self.process_tab.rowconfigure(0, weight=1)
        self.process_tab.columnconfigure(0, weight=1)

        self.process_canvas = tk.Canvas(
            self.process_tab,
            background="#111c30",
            highlightthickness=0,
            borderwidth=0
        )
        self.process_canvas.grid(row=0, column=0, sticky="nsew")
        process_scrollbar = ttk.Scrollbar(
            self.process_tab,
            orient=tk.VERTICAL,
            command=self.process_canvas.yview
        )
        process_scrollbar.grid(row=0, column=1, sticky="ns")
        self.process_canvas.configure(
            yscrollcommand=process_scrollbar.set
        )
        self.process_content = ttk.Frame(
            self.process_canvas,
            style="SidebarContent.TFrame",
            padding=(12, 12, 10, 12)
        )
        self.process_window = self.process_canvas.create_window(
            (0, 0),
            window=self.process_content,
            anchor="nw"
        )
        self.process_content.bind(
            "<Configure>",
            lambda _event: self.process_canvas.configure(
                scrollregion=self.process_canvas.bbox("all")
            )
        )
        self.process_canvas.bind(
            "<Configure>",
            lambda event: self.process_canvas.itemconfigure(
                self.process_window,
                width=event.width
            )
        )
        self.process_canvas.bind("<Enter>", self._enable_process_scrolling)
        self.process_canvas.bind("<Leave>", self._disable_process_scrolling)

        self.plot_frame = ttk.Frame(
            self.main_frame,
            style="PlotPanel.TFrame",
            padding=18
        )
        self.plot_frame.grid(
            row=1,
            column=1,
            sticky="nsew"
        )
        self.plot_frame.rowconfigure(1, weight=1)
        self.plot_frame.columnconfigure(0, weight=1)

        # ====================================================
        # SIGNAL MANAGEMENT
        # ====================================================

        signals_section = ttk.LabelFrame(
            self.control_frame,
            text="Signal library",
            padding=12
        )
        signals_section.pack(fill=tk.X, pady=(0, 10), before=self.tabs)

        ttk.Button(
            signals_section,
            text="Load from text file",
            command=self.load_signal,
            style="Accent.TButton"
        ).pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            signals_section,
            textvariable=self.selection_summary,
            style="Hint.TLabel"
        ).pack(anchor=tk.W)

        list_frame = ttk.Frame(signals_section)
        list_frame.pack(fill=tk.X, pady=(4, 0))
        list_frame.columnconfigure(0, weight=1)

        self.signal_checks_canvas = tk.Canvas(
            list_frame,
            height=96,
            background="#111c30",
            highlightthickness=0,
            borderwidth=0
        )
        self.signal_checks_canvas.grid(row=0, column=0, sticky="ew")
        signal_scrollbar = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=self.signal_checks_canvas.yview
        )
        self.signal_scrollbar = signal_scrollbar
        signal_scrollbar.grid(row=0, column=1, sticky="ns")
        self.signal_checks_canvas.configure(
            yscrollcommand=signal_scrollbar.set
        )
        self.signal_checks_frame = ttk.Frame(
            self.signal_checks_canvas,
            style="SidebarContent.TFrame"
        )
        self.signal_checks_window = self.signal_checks_canvas.create_window(
            (0, 0),
            window=self.signal_checks_frame,
            anchor="nw"
        )
        self.signal_checks_frame.bind(
            "<Configure>",
            lambda _event: self.signal_checks_canvas.configure(
                scrollregion=self.signal_checks_canvas.bbox("all")
            )
        )
        self.signal_checks_canvas.bind(
            "<Configure>",
            lambda event: self.signal_checks_canvas.itemconfigure(
                self.signal_checks_window,
                width=event.width
            )
        )

        ttk.Label(
            signals_section,
            text=(
                "Select signals to plot or process. Selection order matters "
                "for two-signal operations."
            ),
            style="Hint.TLabel",
            wraplength=310
        ).pack(anchor=tk.W, pady=(7, 0))
        selection_buttons = ttk.Frame(signals_section)
        selection_buttons.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(
            selection_buttons,
            text="Select all",
            command=lambda: self.set_all_selection(True)
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        ttk.Button(
            selection_buttons,
            text="Clear",
            command=lambda: self.set_all_selection(False)
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0))
        self.refresh_signal_checkboxes()

        # ====================================================
        # SIGNAL GENERATION
        # ====================================================

        generation_section = ttk.LabelFrame(
            self.generate_tab,
            text="  Signal Generation  ",
            padding=10
        )
        generation_section.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            generation_section,
            text="Create a sampled sine or cosine wave",
            style="Hint.TLabel"
        ).pack(anchor=tk.W)

        generation_buttons = ttk.Frame(generation_section)
        generation_buttons.pack(fill=tk.X, pady=(7, 6))
        generation_buttons.columnconfigure(0, weight=1)
        generation_buttons.columnconfigure(1, weight=1)

        ttk.Button(
            generation_buttons,
            text="＋  Sine wave",
            command=lambda: self.generate_signal(False),
            style="Wave.TButton"
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(
            generation_buttons,
            text="＋  Cosine wave",
            command=lambda: self.generate_signal(True),
            style="Wave.TButton"
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        ttk.Label(
            generation_section,
            text="Choose A, phase, f, Fs, and sample count. "
                 "Fs must be greater than 2f.",
            style="Hint.TLabel",
            wraplength=245
        ).pack(anchor=tk.W)

        # ====================================================
        # DISPLAY
        # ====================================================

        display_section = ttk.LabelFrame(
            self.process_content,
            text="Plot",
            padding=10
        )
        display_section.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            display_section,
            text="Representation",
            style="Hint.TLabel"
        ).pack(anchor=tk.W)
        mode_frame = ttk.Frame(display_section)
        mode_frame.pack(fill=tk.X, pady=(3, 7))
        ttk.Radiobutton(
            mode_frame,
            text="Discrete",
            variable=self.display_mode,
            value="discrete",
            command=self.refresh_plot
        ).pack(side=tk.LEFT, padx=(0, 18))
        ttk.Radiobutton(
            mode_frame,
            text="Continuous",
            variable=self.display_mode,
            value="continuous",
            command=self.refresh_plot
        ).pack(side=tk.LEFT)

        plot_buttons = ttk.Frame(display_section)
        plot_buttons.pack(fill=tk.X, pady=(6, 0))
        plot_buttons.columnconfigure(0, weight=1)
        plot_buttons.columnconfigure(1, weight=1)
        ttk.Button(
            plot_buttons,
            text="Plot selection",
            command=self.display_selected_signals,
            style="Accent.TButton"
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(
            plot_buttons,
            text="Clear plot",
            command=self.clear_plot
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # ====================================================
        # OPERATIONS
        # ====================================================

        operation_groups = [
            (
                "Combine & transform",
                [
                    ("Add signals", self.add_signals_gui),
                    ("Subtract signals", self.subtract_signals_gui),
                    ("Scale signal", self.multiply_selected_signal),
                    ("Shift signal", self.shift_selected_signal),
                    ("Reverse signal", self.reverse_selected_signal),
                ]
            ),
            (
                "Filter & convolve",
                [
                    ("Moving average", self.moving_average_selected_signal),
                    ("First derivative", self.first_derivative_selected_signal),
                    ("Second derivative", self.second_derivative_selected_signal),
                    ("Convolve signals", self.convolve_selected_signals),
                    ("FIR filter", self.design_and_apply_fir_filter),
                ]
            ),
            (
                "Analyze",
                [
                    ("Quantize", self.quantize_selected_signal),
                    ("DFT", self.dft_selected_signal),
                    ("IDFT", self.idft_selected_signal),
                    ("Correlation", self.direct_correlation_selected_signals),
                    ("Time delay", self.calculate_time_delay_selected_signals),
                    ("Classify", self.classify_selected_signal),
                ]
            ),
        ]
        for group_title, actions in operation_groups:
            group = ttk.LabelFrame(
                self.process_content,
                text=group_title,
                padding=8
            )
            group.pack(fill=tk.X, pady=(0, 8))
            group.columnconfigure(0, weight=1)
            group.columnconfigure(1, weight=1)
            for action_index, (label, command) in enumerate(actions):
                row, column = divmod(action_index, 2)
                ttk.Button(
                    group,
                    text=label,
                    command=command,
                    style="Action.TButton"
                ).grid(
                    row=row,
                    column=column,
                    sticky="ew",
                    padx=(0, 4) if column == 0 else (4, 0),
                    pady=3
                )

        # ====================================================
        # PLOT PANEL
        # ====================================================

        plot_toolbar = ttk.Frame(
            self.plot_frame,
            style="PlotToolbar.TFrame"
        )
        plot_toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        plot_toolbar.columnconfigure(0, weight=1)
        ttk.Label(
            plot_toolbar,
            textvariable=self.plot_title,
            style="PlotTitle.TLabel"
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            plot_toolbar,
            text="Use the controls on the left to choose a signal",
            style="Hint.TLabel"
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.figure = Figure(figsize=(8, 6))
        self.ax = self.figure.add_subplot(111)
        self.figure.patch.set_facecolor("#0f1a2b")
        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=self.plot_frame
        )
        self.canvas.get_tk_widget().grid(
            row=1,
            column=0,
            sticky="nsew"
        )
        self.ax.set_facecolor("#0f1a2b")
        self.ax.tick_params(colors="#9aabc2")
        self.ax.xaxis.label.set_color("#cbd5e1")
        self.ax.yaxis.label.set_color("#cbd5e1")
        for spine in self.ax.spines.values():
            spine.set_color("#334760")
        self.ax.set_title("Select or generate a signal", color="#e2e8f0")
        self.ax.set_xlabel("Sample index (n)")
        self.ax.set_ylabel("Amplitude")
        self.ax.grid(True, alpha=0.8, color="#26364f")
        self.figure.tight_layout()
        self.canvas.draw()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def close(self):
        self.process_canvas.unbind_all("<MouseWheel>")
        self.canvas.get_tk_widget().destroy()
        self.figure.clear()
        self.root.destroy()

    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "TFrame",
            background="#0b1220"
        )
        style.configure(
            "Sidebar.TFrame",
            background="#111c30",
            relief="solid",
            borderwidth=1
        )
        style.configure(
            "SidebarContent.TFrame",
            background="#111c30"
        )
        style.configure(
            "PlotPanel.TFrame",
            background="#111c30",
            relief="solid",
            borderwidth=1
        )
        style.configure(
            "PlotToolbar.TFrame",
            background="#111c30",
            borderwidth=0
        )
        style.configure(
            "Title.TLabel",
            background="#0b1220",
            foreground="#f1f5f9",
            font=("Segoe UI", 25, "bold")
        )
        style.configure(
            "Subtitle.TLabel",
            background="#0b1220",
            foreground="#9aabc2",
            font=("Segoe UI", 10)
        )
        style.configure(
            "PlotTitle.TLabel",
            background="#111c30",
            foreground="#e6edf7",
            font=("Segoe UI", 15, "bold")
        )
        style.configure(
            "Status.TLabel",
            background="#1a2e4b",
            foreground="#9fc1ff",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 6)
        )
        style.configure(
            "Hint.TLabel",
            background="#111c30",
            foreground="#9aabc2",
            font=("Segoe UI", 9)
        )
        style.configure(
            "TLabelframe",
            background="#111c30",
            bordercolor="#293a55",
            relief="solid"
        )
        style.configure(
            "TLabelframe.Label",
            background="#111c30",
            foreground="#dbeafe",
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "TLabel",
            background="#111c30",
            foreground="#e2e8f0",
            font=("Segoe UI", 9)
        )
        style.configure(
            "TButton",
            padding=(9, 7),
            font=("Segoe UI", 9),
            background="#1b2b43",
            foreground="#dbe7f8",
            bordercolor="#334766",
            focusthickness=0
        )
        style.map(
            "TButton",
            background=[("active", "#263b5a")],
            foreground=[("active", "#ffffff")]
        )
        style.configure(
            "Action.TButton",
            padding=(8, 7),
            font=("Segoe UI", 9),
            background="#16243a",
            foreground="#cbd9ee",
            bordercolor="#273a56",
            focusthickness=0
        )
        style.map(
            "Action.TButton",
            background=[("active", "#223553")],
            foreground=[("active", "#bfdbfe")]
        )
        style.configure(
            "Accent.TButton",
            background="#3b82f6",
            foreground="#ffffff",
            padding=(9, 8),
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "Wave.TButton",
            background="#172b49",
            foreground="#9bc3ff",
            padding=(8, 8),
            font=("Segoe UI", 9, "bold")
        )
        style.map(
            "Wave.TButton",
            background=[("active", "#203c63")]
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#2563eb")],
            foreground=[("active", "#ffffff")]
        )
        style.configure(
            "TRadiobutton",
            background="#111c30",
            foreground="#cbd5e1",
            font=("Segoe UI", 9)
        )
        style.configure(
            "TNotebook",
            background="#111c30",
            borderwidth=0
        )
        style.configure(
            "TNotebook.Tab",
            background="#17263d",
            foreground="#9aabc2",
            padding=(14, 8),
            font=("Segoe UI", 9, "bold")
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#263d5e"), ("active", "#203553")],
            foreground=[("selected", "#bfdbfe"), ("active", "#bfdbfe")]
        )
        style.configure(
            "TCheckbutton",
            background="#111c30",
            foreground="#d2deed",
            font=("Segoe UI", 9),
            padding=(4, 4)
        )
        style.map(
            "TCheckbutton",
            background=[("active", "#1c2e49")],
            foreground=[("active", "#f1f5f9")]
        )
        style.configure(
            "TEntry",
            fieldbackground="#0b1526",
            foreground="#e2e8f0",
            insertcolor="#e2e8f0",
            bordercolor="#334766"
        )
        style.configure(
            "Treeview",
            background="#111c30",
            fieldbackground="#111c30",
            foreground="#d7e3f3",
            rowheight=30
        )
        style.map(
            "Treeview",
            background=[("selected", "#27456d")],
            foreground=[("selected", "#f8fafc")]
        )
        style.configure(
            "Treeview.Heading",
            background="#1a2a43",
            foreground="#dbeafe",
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "TScrollbar",
            background="#253650",
            troughcolor="#0f1a2b",
            bordercolor="#0f1a2b",
            arrowcolor="#94a3b8"
        )

    def _enable_process_scrolling(self, _event=None):
        self.process_canvas.bind_all(
            "<MouseWheel>",
            self._on_process_mousewheel
        )

    def _disable_process_scrolling(self, _event=None):
        self.process_canvas.unbind_all("<MouseWheel>")

    def _on_process_mousewheel(self, event):
        self.process_canvas.yview_scroll(
            int(-event.delta / 120),
            "units"
        )

    def get_selected_indices(self) -> list[int]:
        return [
            index for index in self.selection_order
            if index < len(self.signals) and self.signal_vars[index].get()
        ]

    # ========================================================
    # SIGNAL GENERATION
    # ========================================================

    def generate_signal(self, use_cosine: bool):
        wave_name = "Cosine" if use_cosine else "Sine"
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Generate {wave_name} Wave")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg="#111c30")

        fields = [
            ("Amplitude A:", "1.0"),
            ("Phase shift theta (radians):", "0.0"),
            ("Analog frequency f (Hz):", "1.0"),
            ("Sampling frequency Fs (Hz):", "10.0"),
            ("Number of samples N:", "100")
        ]
        entries: list[tk.Entry] = []
        for row, (label, default) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(
                row=row, column=0, padx=8, pady=5, sticky=tk.W
            )
            entry = ttk.Entry(dialog, width=18)
            entry.insert(0, default)
            entry.grid(row=row, column=1, padx=8, pady=5)
            entries.append(entry)

        def submit():
            try:
                amplitude = float(entries[0].get())
                phase = float(entries[1].get())
                analog_frequency = float(entries[2].get())
                sampling_frequency = float(entries[3].get())
                sample_count = int(entries[4].get())
                if sample_count != float(entries[4].get()):
                    raise ValueError("N must be a whole number.")
                signal = generate_sinusoidal_signal(
                    amplitude,
                    phase,
                    analog_frequency,
                    sampling_frequency,
                    sample_count,
                    use_cosine
                )
            except ValueError as error:
                messagebox.showerror(
                    "Invalid Signal Parameters",
                    str(error),
                    parent=dialog
                )
                return

            self.add_signal(
                signal,
                f"Generated {wave_name} {len(self.signals) + 1}"
            )
            dialog.destroy()

        ttk.Button(
            dialog,
            text="Generate",
            style="Accent.TButton",
            command=submit
        ).grid(row=len(fields), column=0, columnspan=2, pady=10)

    def add_signal(self, signal: Signal, signal_name: str):
        self.signals.append(signal)
        self.signal_vars.append(tk.BooleanVar(value=False))
        self.plot_signal(signal, signal_name)
        self.refresh_signal_checkboxes()
        self.status_text.set(
            f"{signal_name} added. {len(self.signals)} signal(s) available."
        )

    def refresh_signal_checkboxes(self):
        for widget in self.signal_checks_frame.winfo_children():
            widget.destroy()

        for index, variable in enumerate(self.signal_vars):
            ttk.Checkbutton(
                self.signal_checks_frame,
                text=f"Signal {index + 1}",
                variable=variable,
                command=lambda i=index: self.update_selection_order(i)
            ).pack(anchor=tk.W, fill=tk.X, pady=3)

        if not self.signal_vars:
            ttk.Label(
                self.signal_checks_frame,
                text="No signals loaded yet.",
                style="Hint.TLabel"
            ).pack(anchor=tk.W)
        visible_rows = min(max(len(self.signal_vars), 1), 3)
        self.signal_checks_canvas.configure(height=visible_rows * 28)
        if len(self.signal_vars) > 3:
            self.signal_scrollbar.grid()
        else:
            self.signal_scrollbar.grid_remove()
        self.update_selection_summary()

    def update_selection_order(self, index: int):
        if self.signal_vars[index].get():
            if index not in self.selection_order:
                self.selection_order.append(index)
        elif index in self.selection_order:
            self.selection_order.remove(index)
        self.update_selection_summary()

    def set_all_selection(self, selected: bool):
        self.selection_order = []
        for index, variable in enumerate(self.signal_vars):
            variable.set(selected)
            if selected:
                self.selection_order.append(index)
        self.update_selection_summary()

    def update_selection_summary(self):
        selected_count = len(self.get_selected_indices())
        self.selection_summary.set(
            f"{len(self.signals)} signals loaded · "
            f"{selected_count} selected"
        )

    # ========================================================
    # LOAD SIGNAL
    # ========================================================

    def load_signal(self):

        file_path = filedialog.askopenfilename(
            title="Select Signal File",
            filetypes=[
                ("Text Files", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if not file_path:
            return

        try:

            indices, samples = ReadSignalFile(
                file_path
            )
            if not samples:
                raise ValueError("The selected file contains no signal samples.")

            signal: Signal = (
                indices,
                samples
            )

            signal_number = len(self.signals) + 1
            self.add_signal(signal, f"Signal {signal_number}")

        except Exception as e:

            messagebox.showerror(
                "Error",
                f"Could not load signal:\n{e}"
            )
            self.status_text.set("Could not load the selected file.")

    # ========================================================
    # UPDATE SIGNAL MENUS
    # ========================================================

    def update_signal_menus(self):
        # Kept as a compatibility hook for callers that refresh signal state.
        return

    # ========================================================
    # GET SELECTED SIGNAL
    # ========================================================

    def get_selected_index(self):
        selected = self.get_selected_indices()

        if not selected:

            messagebox.showwarning(
                "No Signal Selected",
                "Please select a signal first."
            )

            return None

        return selected[0]

    # ========================================================
    # DISPLAY
    # ========================================================

    def display_selected_signals(self):
        selected = self.get_selected_indices()
        if not selected:
            messagebox.showwarning(
                "No Signal Selected",
                "Please select at least one signal first."
            )
            return

        if len(selected) > 2:
            messagebox.showwarning(
                "Too Many Signals",
                "Please select no more than two signals to display."
            )
            return

        self.plot_signals(
            [self.signals[index] for index in selected],
            [f"Signal {index + 1}" for index in selected]
        )
        self.status_text.set(
            f"Displaying {len(selected)} signal(s) in "
            f"{self.display_mode.get()} mode."
        )

    # ========================================================
    # ADD
    # ========================================================

    def add_signals_gui(self):
        selected = self.get_selected_indices()
        if len(selected) < 2:

            messagebox.showwarning(
                "Not Enough Signals",
                "Select at least two signals from the Signal Library."
            )

            return

        result = add_signals(
            [self.signals[index] for index in selected]
        )

        self.plot_signal(
            result,
            "Added Signals"
        )
        self.status_text.set(
            f"Displayed the sum of {len(selected)} selected signals."
        )

    # ========================================================
    # SUBTRACT
    # ========================================================

    def subtract_signals_gui(self):
        selected = self.get_selected_indices()
        if len(selected) != 2:

            messagebox.showwarning(
                "Not Enough Signals",
                "Select exactly two signals. The first selected is reduced by the second."
            )

            return

        first_index, second_index = selected
        signal1 = self.signals[first_index]
        signal2 = self.signals[second_index]
        first_name = f"Signal {first_index + 1}"
        second_name = f"Signal {second_index + 1}"

        result = subtract_signals(
            signal1,
            signal2
        )

        self.plot_signal(
            result,
            f"{first_name} - {second_name}"
        )
        self.status_text.set(
            f"Displayed {first_name} minus {second_name}."
        )

    # ========================================================
    # MULTIPLY
    # ========================================================

    def multiply_selected_signal(self):

        index = self.get_selected_index()

        if index is None:
            return

        const = simpledialog.askfloat(
            "Multiply Signal",
            "Enter the constant:"
        )

        if const is None:
            return

        signal = self.signals[index]

        result = multiply_signal_by_const(
            signal,
            const
        )

        self.plot_signal(
            result,
            f"Signal {index + 1} × {const}"
        )
        self.status_text.set(
            f"Displayed Signal {index + 1} multiplied by {const}."
        )

    # ========================================================
    # SHIFT
    # ========================================================

    def shift_selected_signal(self):

        index = self.get_selected_index()

        if index is None:
            return

        k = simpledialog.askinteger(
            "Shift Signal",
            "Enter k:\n\n"
            "Positive k → Advance\n"
            "Negative k → Delay"
        )

        if k is None:
            return

        signal = self.signals[index]

        result = shift_signal(
            signal,
            k
        )

        self.plot_signal(
            result,
            f"Shifted Signal {index + 1} (k={k})"
        )
        self.status_text.set(
            f"Displayed Signal {index + 1} shifted by k={k}."
        )

    # ========================================================
    # REVERSE
    # ========================================================

    def reverse_selected_signal(self):

        index = self.get_selected_index()

        if index is None:
            return

        signal = self.signals[index]

        result = reverse_signal(
            signal
        )

        self.plot_signal(
            result,
            f"Reversed Signal {index + 1}"
        )
        self.status_text.set(
            f"Displayed the reversed Signal {index + 1}."
        )

    # ========================================================
    # TASK 5 OPERATIONS
    # ========================================================

    def moving_average_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        window_size = simpledialog.askinteger(
            "Moving Average",
            "Enter the window size:",
            minvalue=1,
            parent=self.root
        )
        if window_size is None:
            return

        try:
            result = moving_average(self.signals[index], window_size)
        except ValueError as exception:
            messagebox.showerror("Moving Average Error", str(exception))
            return

        self.plot_signal(result, f"Moving Average Signal {index + 1}")
        self.status_text.set(
            f"Displayed moving average of Signal {index + 1} "
            f"with window size {window_size}."
        )

    def first_derivative_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        result = first_derivative(self.signals[index])
        self.plot_signal(result, f"First Derivative Signal {index + 1}")
        self.status_text.set(
            f"Displayed the first derivative of Signal {index + 1}."
        )

    def second_derivative_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        result = second_derivative(self.signals[index])
        self.plot_signal(result, f"Second Derivative Signal {index + 1}")
        self.status_text.set(
            f"Displayed the second derivative of Signal {index + 1}."
        )

    def convolve_selected_signals(self):
        selected = self.get_selected_indices()
        if len(selected) != 2:
            messagebox.showwarning(
                "Invalid Selection",
                "Select exactly two signals to convolve."
            )
            return

        first_index, second_index = selected
        result = convolute(
            self.signals[first_index],
            self.signals[second_index]
        )
        self.plot_signal(
            result,
            f"Convolution Signal {first_index + 1} * Signal {second_index + 1}"
        )
        self.status_text.set(
            f"Displayed the convolution of Signal {first_index + 1} "
            f"and Signal {second_index + 1}."
        )

    # =========================================================
    # FOURIER TRANSFORM
    # =========================================================

    def dft_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        sampling_frequency = simpledialog.askfloat(
            "Discrete Fourier Transform",
            "Enter the sampling frequency (Hz):",
            minvalue=0.000001,
            parent=self.root
        )
        if sampling_frequency is None:
            return

        amplitudes, phases = discrete_fourier_transform(
            self.signals[index],
            sampling_frequency
        )
        sample_count = len(amplitudes)
        frequencies = get_frequency_bins(
            sample_count,
            sampling_frequency
        )
        amplitude_signal: Signal = (frequencies, amplitudes)
        phase_signal: Signal = (frequencies, phases)

        self.plot_signals(
            [amplitude_signal, phase_signal],
            ["Amplitude spectrum", "Phase spectrum"]
        )
        self.status_text.set(
            f"Displayed DFT amplitude and phase spectra for "
            f"Signal {index + 1} at Fs={sampling_frequency:g} Hz."
        )

    def idft_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        amplitudes, phases = discrete_fourier_transform(
            self.signals[index]
        )
        reconstructed_samples = inverse_discrete_fourier_transform(
            amplitudes,
            phases
        )
        reconstructed_indices = list(range(len(reconstructed_samples)))
        reconstructed: Signal = (
            reconstructed_indices,
            reconstructed_samples
        )

        self.plot_signals(
            [self.signals[index], reconstructed],
            [
                f"Original Signal {index + 1}",
                f"IDFT Reconstruction Signal {index + 1}"
            ]
        )
        self.status_text.set(
            f"Reconstructed Signal {index + 1} using DFT followed by IDFT."
        )

    # =========================================================
    # CORRELATION AND FIR FILTERING
    # =========================================================

    def direct_correlation_selected_signals(self):
        selected = self.get_selected_indices()
        if len(selected) != 2:
            messagebox.showwarning(
                "Invalid Selection",
                "Select exactly two signals to calculate correlation."
            )
            return

        try:
            lags, correlation_samples = direct_correlation(
                self.signals[selected[0]],
                self.signals[selected[1]],
                True
            )
        except ValueError as exception:
            messagebox.showerror("Correlation Error", str(exception), parent=self.root)
            return

        correlation: Signal = (lags, correlation_samples)
        self.plot_signal(correlation, "Periodic Direct Correlation")
        self.status_text.set(
            "Displayed periodic normalized direct correlation."
        )

    def calculate_time_delay_selected_signals(self):
        selected = self.get_selected_indices()
        if len(selected) != 2:
            messagebox.showwarning(
                "Invalid Selection",
                "Select exactly two signals to calculate time delay."
            )
            return

        sampling_frequency = simpledialog.askfloat(
            "Time Delay",
            "Enter the sampling frequency (Hz):",
            minvalue=0.000001,
            parent=self.root
        )
        if sampling_frequency is None:
            return

        try:
            lags, correlation_samples = direct_correlation(
                self.signals[selected[0]],
                self.signals[selected[1]],
                True
            )
            time_delay = calculate_time_delay(
                (lags, correlation_samples),
                sampling_frequency
            )
        except ValueError as exception:
            messagebox.showerror("Time Delay Error", str(exception), parent=self.root)
            return

        self.plot_signal(
            (lags, correlation_samples),
            "Correlation Used for Time Delay"
        )
        messagebox.showinfo(
            "Time Delay",
            f"Estimated time delay = {time_delay:g} seconds",
            parent=self.root
        )
        self.status_text.set(
            f"Estimated time delay: {time_delay:g} seconds."
        )

    def read_correlation_templates(self, folder: str) -> list[Signal]:
        templates = []
        folder_path = Path(folder)
        for file_path in sorted(folder_path.glob("*.txt")):
            samples = []
            for line in file_path.read_text().splitlines():
                values = line.split()
                if len(values) == 2:
                    try:
                        samples.append(float(values[1]))
                    except ValueError:
                        continue
                elif len(values) == 1:
                    try:
                        samples.append(float(values[0]))
                    except ValueError:
                        continue
            if samples:
                templates.append((list(range(len(samples))), samples))
        return templates

    def classify_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        class_a_folder = filedialog.askdirectory(
            title="Select Class A Template Folder"
        )
        if not class_a_folder:
            return
        class_b_folder = filedialog.askdirectory(
            title="Select Class B Template Folder"
        )
        if not class_b_folder:
            return

        class_a_templates = self.read_correlation_templates(class_a_folder)
        class_b_templates = self.read_correlation_templates(class_b_folder)
        if not class_a_templates or not class_b_templates:
            messagebox.showerror(
                "Template Error",
                "Each class folder must contain at least one text signal.",
                parent=self.root
            )
            return

        try:
            classification, class_a_average, class_b_average = (
                classify_by_correlation(
                    self.signals[index],
                    class_a_templates,
                    class_b_templates,
                    True
                )
            )
        except ValueError as exception:
            messagebox.showerror("Classification Error", str(exception), parent=self.root)
            return

        messagebox.showinfo(
            "Correlation Classification",
            f"{classification}\n"
            f"Class A average maximum correlation: {class_a_average:.6g}\n"
            f"Class B average maximum correlation: {class_b_average:.6g}",
            parent=self.root
        )
        self.status_text.set(
            f"Selected signal classified as {classification}."
        )

    def design_and_apply_fir_filter(self):
        filter_type = simpledialog.askstring(
            "FIR Filter",
            "Enter filter type: low, high, band pass, or band stop",
            parent=self.root
        )
        if filter_type is None:
            return
        filter_type = filter_type.strip().lower()

        sampling_frequency = simpledialog.askfloat(
            "FIR Filter",
            "Enter sampling frequency (Hz):",
            minvalue=0.000001,
            parent=self.root
        )
        if sampling_frequency is None:
            return

        attenuation = simpledialog.askfloat(
            "FIR Filter",
            "Enter stop-band attenuation (dB):",
            minvalue=0.0,
            parent=self.root
        )
        if attenuation is None:
            return

        transition_width = simpledialog.askfloat(
            "FIR Filter",
            "Enter transition width (Hz):",
            minvalue=0.000001,
            parent=self.root
        )
        if transition_width is None:
            return

        cutoff1 = simpledialog.askfloat(
            "FIR Filter",
            "Enter cutoff frequency F1 (Hz):",
            minvalue=0.0,
            parent=self.root
        )
        if cutoff1 is None:
            return

        cutoff2 = None
        if filter_type in ("band pass", "bandpass", "band", "band stop", "bandstop"):
            cutoff2 = simpledialog.askfloat(
                "FIR Filter",
                "Enter cutoff frequency F2 (Hz):",
                minvalue=0.0,
                parent=self.root
            )
            if cutoff2 is None:
                return

        try:
            coefficients, N, window_name = design_fir_filter(
                filter_type,
                sampling_frequency,
                attenuation,
                transition_width,
                cutoff1,
                cutoff2
            )
        except ValueError as exception:
            messagebox.showerror("FIR Filter Error", str(exception), parent=self.root)
            return

        save_path = filedialog.asksaveasfilename(
            title="Save FIR Coefficients",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")]
        )
        if save_path:
            with open(save_path, "w") as coefficient_file:
                coefficient_file.write("0\n0\n")
                coefficient_file.write(f"{N}\n")
                for index, coefficient in zip(
                    coefficients[0],
                    coefficients[1]
                ):
                    coefficient_file.write(f"{index} {coefficient:.10g}\n")

        selected = self.get_selected_indices()
        if selected:
            direct_result = convolute(
                self.signals[selected[0]],
                coefficients
            )
            fast_result = fast_convolute(
                self.signals[selected[0]],
                coefficients
            )
            self.plot_signals(
                [direct_result, fast_result],
                [
                    "Direct FIR Convolution",
                    "FFT/DFT FIR Convolution"
                ]
            )
            filtered_save_path = filedialog.asksaveasfilename(
                title="Save Filtered Signal",
                initialfile="filtered_signal.txt",
                defaultextension=".txt",
                filetypes=[("Text Files", "*.txt")]
            )
            if filtered_save_path:
                try:
                    with open(filtered_save_path, "w") as filtered_file:
                        filtered_file.write("0\n0\n")
                        filtered_file.write(
                            f"{len(direct_result[1])}\n"
                        )
                        for sample_index, sample in zip(
                            direct_result[0],
                            direct_result[1]
                        ):
                            filtered_file.write(
                                f"{sample_index} {sample:.10g}\n"
                            )
                except OSError as exception:
                    messagebox.showerror(
                        "Save Filtered Signal Error",
                        f"Could not save the filtered signal:\n{exception}",
                        parent=self.root
                    )
        else:
            self.plot_signal(
                coefficients,
                f"{filter_type.title()} FIR Coefficients"
            )

        self.status_text.set(
            f"Designed {N}-tap {window_name} "
            f"{filter_type.title()} FIR filter."
        )

    # ========================================================
    # QUANTIZATION
    # ========================================================

    def quantize_selected_signal(self):
        index = self.get_selected_index()
        if index is None:
            return

        choice = simpledialog.askstring(
            "Quantize Signal",
            "Enter 'L' to provide levels or 'B' to provide bits:",
            parent=self.root
        )
        if choice is None:
            return

        choice = choice.strip().lower()
        if choice not in ("l", "b"):
            messagebox.showerror(
                "Invalid Quantization Input",
                "Please enter L for levels or B for bits.",
                parent=self.root
            )
            return

        value = simpledialog.askinteger(
            "Quantize Signal",
            "Number of levels:" if choice == "l" else "Number of bits:",
            minvalue=1,
            parent=self.root
        )
        if value is None:
            return

        levels = value if choice == "l" else 2 ** value
        if levels < 2:
            messagebox.showerror(
                "Invalid Quantization Input",
                "The number of levels must be at least 2.",
                parent=self.root
            )
            return

        try:
            quantized, error, encoded = quantize_signal(
                self.signals[index],
                levels
            )
        except ValueError as exception:
            messagebox.showerror(
                "Quantization Error",
                str(exception),
                parent=self.root
            )
            return

        self.plot_signals(
            [quantized, error],
            [
                f"Quantized Signal {index + 1}",
                f"Quantization Error {index + 1}"
            ]
        )
        self.show_quantization_results(
            self.signals[index],
            quantized,
            error,
            encoded,
            levels
        )
        self.status_text.set(
            f"Quantized Signal {index + 1} using {levels} levels."
        )

    def show_quantization_results(
        self,
        original: Signal,
        quantized: Signal,
        error: Signal,
        encoded: list[str],
        levels: int
    ):
        dialog = tk.Toplevel(self.root)
        dialog.title("Quantization Results")
        dialog.geometry("720x440")
        dialog.transient(self.root)
        dialog.configure(bg="#111c30")

        ttk.Label(
            dialog,
            text=f"Quantization results ({levels} levels)",
            style="PlotTitle.TLabel"
        ).pack(anchor=tk.W, padx=12, pady=(12, 4))
        ttk.Label(
            dialog,
            text="Error = quantized sample - original sample",
            style="Hint.TLabel"
        ).pack(anchor=tk.W, padx=12, pady=(0, 8))

        table_frame = ttk.Frame(dialog)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        columns = ("index", "sample", "quantized", "error", "encoded")
        table = ttk.Treeview(table_frame, columns=columns, show="headings")
        headings = {
            "index": "Index",
            "sample": "Original",
            "quantized": "Quantized",
            "error": "Error",
            "encoded": "Encoded"
        }
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(column, anchor=tk.CENTER, width=120)
        scrollbar = ttk.Scrollbar(
            table_frame,
            orient=tk.VERTICAL,
            command=table.yview
        )
        table.configure(yscrollcommand=scrollbar.set)
        table.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        for index, sample, quantized_sample, sample_error, code in zip(
            original[0],
            original[1],
            quantized[1],
            error[1],
            encoded
        ):
            table.insert(
                "",
                tk.END,
                values=(
                    index,
                    f"{sample:.6g}",
                    f"{quantized_sample:.6g}",
                    f"{sample_error:.6g}",
                    code
                )
            )

    # ========================================================
    # PLOT
    # ========================================================

    def plot_signal(
        self,
        signal: Signal,
        title: str
    ):
        self.plot_signals([signal], [title])

    def plot_signals(
        self,
        signals: list[Signal],
        titles: list[str]
    ):
        self.current_plot_signals = signals
        self.current_plot_titles = titles
        self.ax.clear()
        self.plot_title.set(
            titles[0] if len(titles) == 1 else "Signal comparison"
        )

        for plot_index, (signal, title) in enumerate(zip(signals, titles)):
            indices, samples = signal
            colors = [
                "#60a5fa",
                "#fb923c",
                "#2dd4bf",
                "#c084fc",
                "#f472b6"
            ]
            color = colors[plot_index % len(colors)]
            if self.display_mode.get() == "continuous":
                self.ax.plot(
                    indices,
                    samples,
                    marker="o",
                    color=color,
                    label=title
                )
            else:
                markerline, stemlines, baseline = self.ax.stem(
                    indices,
                    samples,
                    linefmt="-",
                    markerfmt="o",
                    basefmt="-",
                    label=title
                )
                markerline.set_color(color)
                stemlines.set_color(color)
                baseline.set_color("#667a96")

        self.ax.set_title("")
        self.ax.set_facecolor("#0f1a2b")
        self.ax.tick_params(colors="#9aabc2")
        self.ax.xaxis.label.set_color("#cbd5e1")
        self.ax.yaxis.label.set_color("#cbd5e1")
        for spine in self.ax.spines.values():
            spine.set_color("#334760")
        self.ax.set_xlabel("n")
        self.ax.set_ylabel("Amplitude")
        self.ax.grid(True, alpha=0.8, color="#26364f")
        if len(titles) > 1:
            legend = self.ax.legend()
            legend.get_frame().set_facecolor("#111c30")
            legend.get_frame().set_edgecolor("#334760")
            for text in legend.get_texts():
                text.set_color("#dbeafe")
        self.figure.tight_layout()
        self.canvas.draw()

    def refresh_plot(self):
        if self.current_plot_signals:
            self.plot_signals(
                self.current_plot_signals,
                self.current_plot_titles
            )

    # ========================================================
    # CLEAR
    # ========================================================

    def clear_plot(self):

        self.current_plot_signals = []
        self.current_plot_titles = []
        self.plot_title.set("No signal displayed")
        self.status_text.set("Plot cleared.")
        self.ax.clear()

        self.ax.set_facecolor("#0f1a2b")
        self.ax.tick_params(colors="#9aabc2")
        for spine in self.ax.spines.values():
            spine.set_color("#334760")
        self.ax.set_title("Select or generate a signal", color="#e2e8f0")
        self.ax.set_xlabel("Sample index (n)")
        self.ax.set_ylabel("Amplitude")

        self.ax.grid(True, alpha=0.8, color="#26364f")

        self.figure.tight_layout()
        self.canvas.draw()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = DSPApp(root)

    root.state("zoomed")
    root.mainloop()