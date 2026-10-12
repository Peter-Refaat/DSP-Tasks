import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from tkinter import ttk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from DSP_Task_TEST_functions import ReadSignalFile

from dsp_functions import (
    Signal,
    add_signals,
    multiply_signal_by_const,
    subtract_signals,
    shift_signal,
    reverse_signal,
    generate_sinusoidal_signal
)


class DSPApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DSP Studio")
        self.root.geometry("1280x780")
        self.root.minsize(1050, 650)
        self.root.configure(bg="#eef2f7")

        self._configure_styles()

        # Loaded signals
        self.signals: list[Signal] = []
        self.display_mode = tk.StringVar(value="discrete")
        self.current_plot_signals: list[Signal] = []
        self.current_plot_titles: list[str] = []
        self.status_text = tk.StringVar(
            value="Ready. Load or generate a signal to begin."
        )
        self.plot_title = tk.StringVar(value="No signal displayed")

        # ====================================================
        # MAIN FRAMES
        # ====================================================

        self.main_frame = ttk.Frame(root, padding=14)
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
            pady=(0, 12)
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
            padx=(0, 12)
        )
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.configure(width=340)
        self.sidebar_frame.rowconfigure(0, weight=1)
        self.sidebar_frame.columnconfigure(0, weight=1)

        self.sidebar_canvas = tk.Canvas(
            self.sidebar_frame,
            background="#f8fafc",
            highlightthickness=0,
            borderwidth=0
        )
        self.sidebar_canvas.grid(row=0, column=0, sticky="nsew")

        sidebar_scrollbar = ttk.Scrollbar(
            self.sidebar_frame,
            orient=tk.VERTICAL,
            command=self.sidebar_canvas.yview
        )
        sidebar_scrollbar.grid(row=0, column=1, sticky="ns")
        self.sidebar_canvas.configure(
            yscrollcommand=sidebar_scrollbar.set
        )

        self.control_frame = ttk.Frame(
            self.sidebar_canvas,
            style="SidebarContent.TFrame",
            padding=12
        )
        sidebar_window = self.sidebar_canvas.create_window(
            (0, 0),
            window=self.control_frame,
            anchor="nw"
        )
        self.control_frame.bind(
            "<Configure>",
            lambda event: self.sidebar_canvas.configure(
                scrollregion=self.sidebar_canvas.bbox("all")
            )
        )
        self.sidebar_canvas.bind(
            "<Configure>",
            lambda event: self.sidebar_canvas.itemconfigure(
                sidebar_window,
                width=event.width
            )
        )
        self.sidebar_canvas.bind(
            "<Enter>",
            self._enable_sidebar_scrolling
        )
        self.sidebar_canvas.bind(
            "<Leave>",
            self._disable_sidebar_scrolling
        )

        self.plot_frame = ttk.Frame(
            self.main_frame,
            style="PlotPanel.TFrame",
            padding=12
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
            text="  Signal Library  ",
            padding=10
        )
        signals_section.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(
            signals_section,
            text="Load from text file",
            command=self.load_signal,
            style="Accent.TButton"
        ).pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            signals_section,
            text="Loaded and generated signals",
            style="Hint.TLabel"
        ).pack(anchor=tk.W)

        list_frame = ttk.Frame(signals_section)
        list_frame.pack(fill=tk.X, pady=(4, 0))
        list_frame.columnconfigure(0, weight=1)

        self.signal_listbox = tk.Listbox(
            list_frame,
            width=28,
            height=7,
            selectmode=tk.EXTENDED,
            exportselection=False,
            relief=tk.FLAT,
            borderwidth=0,
            highlightthickness=1,
            highlightcolor="#3b82f6",
            highlightbackground="#cbd5e1",
            bg="#ffffff",
            fg="#1e293b",
            selectbackground="#2563eb",
            selectforeground="#ffffff",
            activestyle="none",
            font=("Segoe UI", 10)
        )
        self.signal_listbox.grid(row=0, column=0, sticky="ew")
        list_scrollbar = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=self.signal_listbox.yview
        )
        list_scrollbar.grid(row=0, column=1, sticky="ns")
        self.signal_listbox.configure(yscrollcommand=list_scrollbar.set)

        ttk.Label(
            signals_section,
            text="Ctrl-click to select up to two signals for comparison",
            style="Hint.TLabel"
        ).pack(anchor=tk.W, pady=(5, 0))

        # ====================================================
        # SIGNAL GENERATION
        # ====================================================

        generation_section = ttk.LabelFrame(
            self.control_frame,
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
            self.control_frame,
            text="  Display  ",
            padding=10
        )
        display_section.pack(fill=tk.X, pady=(0, 10))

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

        ttk.Button(
            display_section,
            text="Display selected signal(s)",
            command=self.display_selected_signals
        ).pack(fill=tk.X)

        # ====================================================
        # OPERATIONS
        # ====================================================

        operations_section = ttk.LabelFrame(
            self.control_frame,
            text="  Signal Operations  ",
            padding=10
        )
        operations_section.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(
            operations_section,
            text="Add all loaded signals",
            command=self.add_signals_gui
        ).pack(fill=tk.X, pady=(0, 5))

        ttk.Label(
            operations_section,
            text="Subtraction inputs",
            style="Hint.TLabel"
        ).pack(anchor=tk.W, pady=(4, 2))

        self.first_signal_var = tk.StringVar()
        self.first_signal_menu = ttk.OptionMenu(
            operations_section,
            self.first_signal_var,
            ""
        )
        self.first_signal_menu.pack(fill=tk.X, pady=(0, 4))

        self.second_signal_var = tk.StringVar()
        self.second_signal_menu = ttk.OptionMenu(
            operations_section,
            self.second_signal_var,
            ""
        )
        self.second_signal_menu.pack(fill=tk.X, pady=(0, 5))

        ttk.Button(
            operations_section,
            text="Subtract selected inputs",
            command=self.subtract_signals_gui
        ).pack(fill=tk.X, pady=(0, 8))

        ttk.Button(
            operations_section,
            text="Multiply selected signal",
            command=self.multiply_selected_signal
        ).pack(fill=tk.X, pady=(0, 5))
        ttk.Button(
            operations_section,
            text="Shift selected signal",
            command=self.shift_selected_signal
        ).pack(fill=tk.X, pady=(0, 5))
        ttk.Button(
            operations_section,
            text="Reverse selected signal",
            command=self.reverse_selected_signal
        ).pack(fill=tk.X)

        ttk.Button(
            self.control_frame,
            text="Clear plot",
            command=self.clear_plot
        ).pack(fill=tk.X, side=tk.BOTTOM, pady=(2, 0))

        # ====================================================
        # PLOT PANEL
        # ====================================================

        plot_toolbar = ttk.Frame(self.plot_frame)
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

        self.figure, self.ax = plt.subplots(figsize=(8, 6))
        self.figure.patch.set_facecolor("#ffffff")
        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=self.plot_frame
        )
        self.canvas.get_tk_widget().grid(
            row=1,
            column=0,
            sticky="nsew"
        )
        self.ax.set_title("Select or generate a signal")
        self.ax.set_xlabel("Sample index (n)")
        self.ax.set_ylabel("Amplitude")
        self.ax.grid(True, alpha=0.25)
        self.figure.tight_layout()
        self.canvas.draw()

    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "TFrame",
            background="#eef2f7"
        )
        style.configure(
            "Sidebar.TFrame",
            background="#f8fafc",
            relief="solid",
            borderwidth=1
        )
        style.configure(
            "SidebarContent.TFrame",
            background="#f8fafc"
        )
        style.configure(
            "PlotPanel.TFrame",
            background="#ffffff",
            relief="solid",
            borderwidth=1
        )
        style.configure(
            "Title.TLabel",
            background="#eef2f7",
            foreground="#0f172a",
            font=("Segoe UI", 22, "bold")
        )
        style.configure(
            "Subtitle.TLabel",
            background="#eef2f7",
            foreground="#64748b",
            font=("Segoe UI", 10)
        )
        style.configure(
            "PlotTitle.TLabel",
            background="#ffffff",
            foreground="#0f172a",
            font=("Segoe UI", 15, "bold")
        )
        style.configure(
            "Status.TLabel",
            background="#eef2f7",
            foreground="#475569",
            font=("Segoe UI", 9)
        )
        style.configure(
            "Hint.TLabel",
            background="#f8fafc",
            foreground="#64748b",
            font=("Segoe UI", 9)
        )
        style.configure(
            "TLabelframe",
            background="#f8fafc",
            bordercolor="#cbd5e1"
        )
        style.configure(
            "TLabelframe.Label",
            background="#f8fafc",
            foreground="#1e3a5f",
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "TButton",
            padding=(8, 6),
            font=("Segoe UI", 9)
        )
        style.configure(
            "Accent.TButton",
            background="#2563eb",
            foreground="#ffffff",
            padding=(8, 7),
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "Wave.TButton",
            background="#dbeafe",
            foreground="#1e3a8a",
            padding=(6, 8),
            font=("Segoe UI", 9, "bold")
        )
        style.map(
            "Wave.TButton",
            background=[("active", "#bfdbfe")]
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#1d4ed8")]
        )
        style.configure(
            "TRadiobutton",
            background="#f8fafc",
            foreground="#334155",
            font=("Segoe UI", 9)
        )

    def _enable_sidebar_scrolling(self, _event=None):
        self.sidebar_canvas.bind_all(
            "<MouseWheel>",
            self._on_sidebar_mousewheel
        )

    def _disable_sidebar_scrolling(self, _event=None):
        self.sidebar_canvas.unbind_all("<MouseWheel>")

    def _on_sidebar_mousewheel(self, event):
        self.sidebar_canvas.yview_scroll(
            int(-event.delta / 120),
            "units"
        )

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
        dialog.configure(bg="#f8fafc")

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
        self.signal_listbox.insert(tk.END, signal_name)
        self.update_signal_menus()
        self.plot_signal(signal, signal_name)
        self.status_text.set(
            f"{signal_name} added. {len(self.signals)} signal(s) available."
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

        signal_names = [
            f"Signal {i + 1}"
            for i in range(len(self.signals))
        ]

        # First signal
        self.first_signal_menu["menu"].delete(
            0,
            "end"
        )

        for name in signal_names:

            self.first_signal_menu["menu"].add_command(
                label=name,
                command=lambda value=name:
                self.first_signal_var.set(value)
            )

        # Second signal
        self.second_signal_menu["menu"].delete(
            0,
            "end"
        )

        for name in signal_names:

            self.second_signal_menu["menu"].add_command(
                label=name,
                command=lambda value=name:
                self.second_signal_var.set(value)
            )

        # Defaults
        if signal_names:

            if not self.first_signal_var.get():
                self.first_signal_var.set(
                    signal_names[0]
                )

            if not self.second_signal_var.get():

                if len(signal_names) >= 2:
                    self.second_signal_var.set(
                        signal_names[1]
                    )
                else:
                    self.second_signal_var.set(
                        signal_names[0]
                    )

    # ========================================================
    # GET SELECTED SIGNAL
    # ========================================================

    def get_selected_index(self):

        selected = self.signal_listbox.curselection()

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
        selected = self.signal_listbox.curselection()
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
            [self.signal_listbox.get(index) for index in selected]
        )
        self.status_text.set(
            f"Displaying {len(selected)} signal(s) in "
            f"{self.display_mode.get()} mode."
        )

    # ========================================================
    # ADD
    # ========================================================

    def add_signals_gui(self):

        if len(self.signals) < 2:

            messagebox.showwarning(
                "Not Enough Signals",
                "Please load at least two signals."
            )

            return

        result = add_signals(
            self.signals
        )

        self.plot_signal(
            result,
            "Added Signals"
        )
        self.status_text.set("Displayed the sum of all loaded signals.")

    # ========================================================
    # SUBTRACT
    # ========================================================

    def subtract_signals_gui(self):

        if len(self.signals) < 2:

            messagebox.showwarning(
                "Not Enough Signals",
                "Please load at least two signals."
            )

            return

        first_name = self.first_signal_var.get()
        second_name = self.second_signal_var.get()

        if not first_name or not second_name:

            messagebox.showwarning(
                "Select Signals",
                "Please select both signals."
            )

            return

        first_index = int(
            first_name.split()[1]
        ) - 1

        second_index = int(
            second_name.split()[1]
        ) - 1

        signal1 = self.signals[first_index]
        signal2 = self.signals[second_index]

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
            color = f"C{plot_index}"
            if self.display_mode.get() == "continuous":
                self.ax.plot(
                    indices,
                    samples,
                    marker="o",
                    color=color,
                    label=title
                )
            else:
                self.ax.stem(
                    indices,
                    samples,
                    linefmt=f"{color}-",
                    markerfmt=f"{color}o",
                    basefmt="k-",
                    label=title
                )

        self.ax.set_title("")
        self.ax.set_xlabel("n")
        self.ax.set_ylabel("Amplitude")
        self.ax.grid(True, alpha=0.25)
        if len(titles) > 1:
            self.ax.legend()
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

        self.ax.set_title("Select or generate a signal")
        self.ax.set_xlabel("Sample index (n)")
        self.ax.set_ylabel("Amplitude")

        self.ax.grid(True, alpha=0.25)

        self.figure.tight_layout()
        self.canvas.draw()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = DSPApp(root)

    root.mainloop()