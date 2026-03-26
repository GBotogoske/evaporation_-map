import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import numpy as np
import matplotlib
matplotlib.use("TkAgg")

import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class DensityMapApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Evaporation Coating Density Map")

        # Main map geometry
        self.counts = [2, 5, 5, 5, 5, 2]
        self.ncols = len(self.counts)
        self.kmax = max(self.counts)
        self.main_cells = sum(self.counts)   # 24
        self.extra_cells = 4                # 25, 26, 27, 28
        self.ncells = self.main_cells + self.extra_cells

        self.side = 1.5

        # Horizontal gaps between main columns
        self.gap = 0.2
        self.gap_between_2_3 = self.gap
        self.gap_between_3_4 = 1.55

        # Vertical spacing inside each main column
        self.gap_vertical = 0.2
        self.gap_vertical_center = 0.5

        # Mini-square geometry
        self.mini_side = 0.72
        self.mini_gap_y = 0.12

        self.pitch_max = self.side + max(self.gap_vertical, self.gap_vertical_center)
        self.y_center = (self.kmax - 1) * self.pitch_max / 2.0

        self.cbar = None
        self.value_vars = {i: tk.StringVar(value="0") for i in range(1, self.ncells + 1)}
        self.show_extras = tk.BooleanVar(value=True)

        self._build_ui()
        self.fixed_limits = self.compute_fixed_limits()
        self.plot_map()

    def compute_fixed_limits(self):
        # usa o layout mais largo possível
        gaps_after = [
            self.gap,
            self.gap_between_2_3,
            self.gap_between_3_4,
            self.gap,
            self.gap
        ]

        x_positions = [0.0]
        for j in range(1, self.ncols):
            x_next = x_positions[-1] + self.side + gaps_after[j - 1]
            x_positions.append(x_next)

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        # quadrados principais
        for col, k in enumerate(self.counts):
            x0 = x_positions[col]
            g = self.gap_vertical_center if col in (2, 3) else self.gap_vertical
            pitch_col = self.side + g

            for i in range(k):
                yc = self.y_center + (i - (k - 1) / 2.0) * pitch_col
                y0 = yc - self.side / 2.0

                min_x = min(min_x, x0)
                min_y = min(min_y, y0)
                max_x = max(max_x, x0 + self.side)
                max_y = max(max_y, y0 + self.side)

        margin = 0.45
        return (
            min_x - margin,
            max_x + margin,
            min_y - margin,
            max_y + margin
        )

    def get_x_positions(self):
        if self.show_extras.get():
            gaps_after = [
                self.gap,
                self.gap_between_2_3,
                self.gap_between_3_4,   # gap central maior
                self.gap,
                self.gap
            ]
        else:
            gaps_after = [
                self.gap,
                self.gap,
                self.gap,               # gap central volta ao normal
                self.gap,
                self.gap
            ]

        x_positions = [0.0]
        for j in range(1, self.ncols):
            x_next = x_positions[-1] + self.side + gaps_after[j - 1]
            x_positions.append(x_next)
        return x_positions

    def _make_input_cell(self, parent, row, column, idx, width=10):
        cell = ttk.Frame(parent, padding=4, relief="groove")
        cell.grid(row=row, column=column, padx=4, pady=4)

        ttk.Label(cell, text=f"{idx}", font=("Arial", 10, "bold")).pack()
        entry = ttk.Entry(cell, textvariable=self.value_vars[idx], width=width, justify="center")
        entry.pack()

    def toggle_extras(self):
        if self.show_extras.get():
            self.mini_frame.grid()
        else:
            self.mini_frame.grid_remove()

        self.plot_map()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        left = ttk.LabelFrame(main, text="Values", padding=10)
        left.pack(side="left", fill="y", padx=(0, 10))

        right = ttk.Frame(main)
        right.pack(side="right", fill="both", expand=True)

        ttk.Label(
            left,
            text="Edit the values manually or load an Excel file, then click 'Plot / Update'.",
            justify="left"
        ).pack(anchor="w", pady=(0, 10))

        ttk.Checkbutton(
            left,
            text="Show extra squares (25–28)",
            variable=self.show_extras,
            command=self.toggle_extras
        ).pack(anchor="w", pady=(0, 10))

        grid_frame = ttk.Frame(left)
        grid_frame.pack()

        # UI columns with spacer columns
        # main columns -> 0, 1, 3, 5, 6, 7
        ui_cols = [0, 1, 3, 5, 6, 7]

        # Main input fields (1..24), indices grow bottom -> top
        idx = 1
        for col, k in enumerate(self.counts):
            row_offset = (self.kmax - k) // 2
            for row in range(k):
                grid_row = row_offset + (k - 1 - row)
                self._make_input_cell(grid_frame, grid_row, ui_cols[col], idx)
                idx += 1

        # Mini cells 25..28 in one single vertical column, between main columns 3 and 4
        self.mini_frame = ttk.Frame(grid_frame)
        self.mini_frame.grid(row=1, column=4, rowspan=4, padx=(12, 12), pady=2)

        if self.extra_cells > 0:
            self._make_input_cell(self.mini_frame, 0, 0, 25, width=8)
            self._make_input_cell(self.mini_frame, 1, 0, 26, width=8)
            self._make_input_cell(self.mini_frame, 2, 0, 27, width=8)
            self._make_input_cell(self.mini_frame, 3, 0, 28, width=8)

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", pady=(12, 0))

        ttk.Button(btn_frame, text="Plot / Update", command=self.plot_map).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Load Excel", command=self.load_excel).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Reset Values", command=self.reset_values).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Save PNG", command=self.save_png).pack(fill="x", pady=2)

        self.fig = mpl.figure.Figure(figsize=(11, 6), dpi=100)
        gs = self.fig.add_gridspec(1, 2, width_ratios=[40, 2], wspace=0.08)

        self.ax = self.fig.add_subplot(gs[0, 0])
        self.cax = self.fig.add_subplot(gs[0, 1])

        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    @staticmethod
    def format_value(v):
        if abs(v - round(v)) < 1e-12:
            return f"{int(round(v))}"
        return f"{v:.3g}"

    def read_values(self):
        val = np.zeros(self.ncells + 1)

        for i in range(1, self.ncells + 1):
            txt = self.value_vars[i].get().strip().replace(",", ".")
            if txt == "":
                val[i] = 0.0
                continue

            try:
                val[i] = float(txt)
            except ValueError:
                messagebox.showerror("Error", f"Invalid value at position {i}: '{txt}'")
                return None

        return val

    def load_excel(self):
        filename = filedialog.askopenfilename(
            title="Open Excel File",
            filetypes=[
                ("Excel files", "*.xlsx"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:
            from openpyxl import load_workbook
        except ImportError:
            messagebox.showerror(
                "Error",
                "Excel support requires openpyxl.\n\nInstall it with:\npip install openpyxl"
            )
            return

        try:
            wb = load_workbook(filename=filename, data_only=True)
            ws = wb.active
        except Exception as e:
            messagebox.showerror("Error", f"Could not open the Excel file.\n\n{e}")
            return

        for i in range(1, self.ncells + 1):
            self.value_vars[i].set("0")

        loaded_any = False
        ignored = []

        for row in ws.iter_rows(values_only=True):
            if row is None or len(row) < 2:
                continue

            idx_raw = row[0]
            val_raw = row[1]

            try:
                idx = int(idx_raw)
                val = float(val_raw)
            except (TypeError, ValueError):
                continue

            if 1 <= idx <= self.ncells:
                self.value_vars[idx].set(str(val))
                loaded_any = True
            else:
                ignored.append(idx)

        if not loaded_any:
            messagebox.showerror(
                "Error",
                f"No valid indices were found. Valid range is 1 to {self.ncells}."
            )
            return

        self.plot_map()

        if ignored:
            ignored_text = ", ".join(map(str, sorted(set(ignored))))
            messagebox.showwarning(
                "Warning",
                f"Some indices were ignored because they are outside the valid range 1 to {self.ncells}:\n{ignored_text}"
            )

    def plot_map(self):
        val = self.read_values()
        if val is None:
            return

        self.ax.clear()
        self.ax.set_aspect("equal")
        self.ax.axis("off")

        cmap = plt.cm.viridis
        vmin = float(np.min(val[1:]))
        vmax = float(np.max(val[1:]))

        if vmax == vmin:
            vmax = vmin + 1.0

        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        square_info = {}

        def add_square(x0, y0, size, idx, fontsize=13, lw=2, store=True):
            nonlocal min_x, min_y, max_x, max_y

            v = val[idx]
            color = cmap(norm(v))

            self.ax.add_patch(
                Rectangle(
                    (x0, y0),
                    size,
                    size,
                    facecolor=color,
                    edgecolor="black",
                    linewidth=lw
                )
            )

            self.ax.text(
                x0 + size / 2,
                y0 + size / 2,
                f"{idx}\n{self.format_value(v)}",
                ha="center",
                va="center",
                fontsize=fontsize,
                fontweight="bold"
            )

            if store:
                square_info[idx] = (x0, y0, size)

            min_x = min(min_x, x0)
            min_y = min(min_y, y0)
            max_x = max(max_x, x0 + size)
            max_y = max(max_y, y0 + size)

        x_positions = self.get_x_positions()

        # Draw main 24 squares
        # Draw main 24 squares
        idx = 1
        for col, k in enumerate(self.counts):
            x0 = x_positions[col]

            # SEMPRE preserva o vertical original
            g = self.gap_vertical_center if col in (2, 3) else self.gap_vertical
            pitch_col = self.side + g

            for i in range(k):
                yc = self.y_center + (i - (k - 1) / 2.0) * pitch_col
                y0 = yc - self.side / 2.0
                add_square(x0, y0, self.side, idx, fontsize=13, lw=2, store=True)
                idx += 1

        def center_of(idx_ref):
            x0, y0, s = square_info[idx_ref]
            return x0 + s / 2.0, y0 + s / 2.0

        def add_vertical_mini_pair_centered(cx, cy, idx_bottom, idx_top):
            total_h = 2 * self.mini_side + self.mini_gap_y
            y_bottom = cy - total_h / 2.0
            y_top = y_bottom + self.mini_side + self.mini_gap_y
            x0 = cx - self.mini_side / 2.0

            add_square(x0, y_bottom, self.mini_side, idx_bottom, fontsize=9.5, lw=1.5, store=False)
            add_square(x0, y_top,    self.mini_side, idx_top,    fontsize=9.5, lw=1.5, store=False)

        # Draw extras only if checkbox is enabled
        if self.extra_cells > 0 and self.show_extras.get():
            cx8, cy8 = center_of(8)
            cx13, cy13 = center_of(13)
            mini_cx = 0.5 * (cx8 + cx13)

            lower_cy = 0.5 * (cy8 + cy13)
            add_vertical_mini_pair_centered(mini_cx, lower_cy, 28, 27)

            cx9, cy9 = center_of(9)
            cx14, cy14 = center_of(14)
            upper_cy = 0.5 * (cy9 + cy14)
            add_vertical_mini_pair_centered(mini_cx, upper_cy, 26, 25)

        xmin, xmax, ymin, ymax = self.fixed_limits
        self.ax.set_xlim(xmin, xmax)
        self.ax.set_ylim(ymin, ymax)

        self.ax.set_title("Evaporation Coating Density Map", fontsize=16)

        sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])

        self.cax.clear()
        self.cbar = self.fig.colorbar(sm, cax=self.cax)
        self.cbar.set_label(r"Evaporated Density [$\mu$g/cm$^2$]", fontsize=12)
        self.cbar.ax.tick_params(labelsize=11)

        #self.fig.tight_layout()
        self.canvas.draw()

    def reset_values(self):
        for i in range(1, self.ncells + 1):
            self.value_vars[i].set("0")
        self.plot_map()

    def save_png(self):
        filename = filedialog.asksaveasfilename(
            title="Save Figure",
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("All Files", "*.*")]
        )
        if filename:
            self.fig.savefig(filename, dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    root = tk.Tk()
    app = DensityMapApp(root)
    root.mainloop()