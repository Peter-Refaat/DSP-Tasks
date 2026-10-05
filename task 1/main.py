import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from typing import TypeAlias

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from DSP_Task_TEST_functions import ReadSignalFile

from dsp_functions import (
    Signal,
    add_signals,
    multiply_signal_by_const,
    subtract_signals,
    shift_signal,
    reverse_signal
)


class DSPApp:

    def __init__(self, root: tk.Tk):

        self.root = root

        self.root.title("DSP Signal Processing")
        self.root.geometry("1150x700")

        # Loaded signals
        self.signals: list[Signal] = []

        # ====================================================
        # MAIN FRAMES
        # ====================================================

        self.control_frame = tk.Frame(root)
        self.control_frame.pack(
            side=tk.LEFT,
            fill=tk.Y,
            padx=10,
            pady=10
        )

        self.plot_frame = tk.Frame(root)
        self.plot_frame.pack(
            side=tk.RIGHT,
            fill=tk.BOTH,
            expand=True,
            padx=10,
            pady=10
        )

        # ====================================================
        # TITLE
        # ====================================================

        tk.Label(
            self.control_frame,
            text="DSP Signal Processing",
            font=("Arial", 16, "bold")
        ).pack(pady=(0, 15))

        # ====================================================
        # LOAD SIGNAL
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Load Signal",
            width=28,
            command=self.load_signal
        ).pack(pady=5)

        # ====================================================
        # LOADED SIGNALS
        # ====================================================

        tk.Label(
            self.control_frame,
            text="Loaded Signals",
            font=("Arial", 11, "bold")
        ).pack(pady=(15, 5))

        self.signal_listbox = tk.Listbox(
            self.control_frame,
            width=30,
            height=8,
            selectmode=tk.SINGLE
        )

        self.signal_listbox.pack()

        # ====================================================
        # DISPLAY
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Display Selected Signal",
            width=28,
            command=self.display_selected_signal
        ).pack(pady=5)

        # ====================================================
        # ADD
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Add Signals",
            width=28,
            command=self.add_signals_gui
        ).pack(pady=5)

        # ====================================================
        # SUBTRACTION
        # ====================================================

        tk.Label(
            self.control_frame,
            text="Subtraction",
            font=("Arial", 11, "bold")
        ).pack(pady=(15, 5))

        tk.Label(
            self.control_frame,
            text="First Signal:"
        ).pack()

        self.first_signal_var = tk.StringVar()

        self.first_signal_menu = tk.OptionMenu(
            self.control_frame,
            self.first_signal_var,
            ""
        )

        self.first_signal_menu.config(width=23)
        self.first_signal_menu.pack(pady=2)

        tk.Label(
            self.control_frame,
            text="Second Signal:"
        ).pack()

        self.second_signal_var = tk.StringVar()

        self.second_signal_menu = tk.OptionMenu(
            self.control_frame,
            self.second_signal_var,
            ""
        )

        self.second_signal_menu.config(width=23)
        self.second_signal_menu.pack(pady=2)

        tk.Button(
            self.control_frame,
            text="Subtract",
            width=28,
            command=self.subtract_signals_gui
        ).pack(pady=5)

        # ====================================================
        # MULTIPLY
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Multiply Selected Signal",
            width=28,
            command=self.multiply_selected_signal
        ).pack(pady=(10, 5))

        # ====================================================
        # SHIFT
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Shift Selected Signal",
            width=28,
            command=self.shift_selected_signal
        ).pack(pady=5)

        # ====================================================
        # REVERSE
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Reverse Selected Signal",
            width=28,
            command=self.reverse_selected_signal
        ).pack(pady=5)

        # ====================================================
        # CLEAR
        # ====================================================

        tk.Button(
            self.control_frame,
            text="Clear Plot",
            width=28,
            command=self.clear_plot
        ).pack(pady=(20, 5))

        # ====================================================
        # MATPLOTLIB
        # ====================================================

        self.figure, self.ax = plt.subplots(
            figsize=(7, 5)
        )

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=self.plot_frame
        )

        self.canvas.get_tk_widget().pack(
            fill=tk.BOTH,
            expand=True
        )

        self.ax.set_title("Signal")
        self.ax.set_xlabel("n")
        self.ax.set_ylabel("Amplitude")
        self.ax.grid(True)

        self.canvas.draw()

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

            self.signals.append(signal)

            signal_number = len(self.signals)

            signal_name = f"Signal {signal_number}"

            self.signal_listbox.insert(
                tk.END,
                signal_name
            )

            self.update_signal_menus()

            self.plot_signal(
                signal,
                signal_name
            )

        except Exception as e:

            messagebox.showerror(
                "Error",
                f"Could not load signal:\n{e}"
            )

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

    def display_selected_signal(self):

        index = self.get_selected_index()

        if index is None:
            return

        signal = self.signals[index]

        self.plot_signal(
            signal,
            f"Signal {index + 1}"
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

    # ========================================================
    # PLOT
    # ========================================================

    def plot_signal(
        self,
        signal: Signal,
        title: str
    ):

        indices, samples = signal

        self.ax.clear()

        self.ax.stem(
            indices,
            samples
        )

        self.ax.set_title(title)
        self.ax.set_xlabel("n")
        self.ax.set_ylabel("Amplitude")

        self.ax.grid(True)

        self.canvas.draw()

    # ========================================================
    # CLEAR
    # ========================================================

    def clear_plot(self):

        self.ax.clear()

        self.ax.set_title("Signal")
        self.ax.set_xlabel("n")
        self.ax.set_ylabel("Amplitude")

        self.ax.grid(True)

        self.canvas.draw()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = DSPApp(root)

    root.mainloop()