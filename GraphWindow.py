import os
import subprocess
import sys

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QComboBox, QFrame, QHBoxLayout, QVBoxLayout,
    QFileDialog, QMessageBox,
)

# the folder of this file - so the images are found no matter where we run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BODY1_COLOR = "#dc2626"   # red - like the hot body
BODY2_COLOR = "#2563eb"   # blue
# every experiment gets its own line style, so lines of different experiments can be told apart
EXPERIMENT_LINE_STYLES = ["-", "--", "-.", ":"]


class GraphWindow(QWidget):
    def __init__(self, main_window):
        super().__init__()
        # the main window keeps the data of the simulation - this is how we reach it
        self.main_window = main_window

        self.setWindowTitle("Graphs - Heat Transfer Simulator")
        self.setWindowIcon(QIcon(os.path.join(BASE_DIR, "images", "icon.png")))
        self.setObjectName("graphWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.resize(900, 540)

        self.setupUI()
        self.prepare_axes()

    def setupUI(self):
        # ---------- matplotlib graph + toolbar (zoom, pan, save as picture) ----------
        self.figure = Figure(figsize=(7, 4.5), tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot()
        self.toolbar = NavigationToolbar2QT(self.canvas, self)

        self.graph_card = QFrame()
        self.graph_card.setObjectName("graphCard")
        card_layout = QVBoxLayout(self.graph_card)
        card_layout.setContentsMargins(10, 6, 10, 10)
        card_layout.addWidget(self.toolbar)
        card_layout.addWidget(self.canvas, 1)

        # ---------- controls on the right ----------
        self.body_label = QLabel("Temperature of:")
        self.body_label.setObjectName("fieldLabel")

        self.body_combo = QComboBox()
        self.body_combo.addItems(["Body 1", "Body 2", "Both bodies"])

        self.draw_button = QPushButton("Draw")
        self.draw_button.setObjectName("primary")
        self.draw_button.clicked.connect(self.draw_graph)

        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self.clear_graph)

        self.export_button = QPushButton("Export to CSV")
        self.export_button.clicked.connect(self.export_to_csv)

        self.hint_label = QLabel("Draw adds a line to the graph.\n"
                                 "Clear starts a new graph.\n"
                                 "Export saves the last experiment\n"
                                 "and opens it in Excel.")
        self.hint_label.setObjectName("hint")

        controls_layout = QVBoxLayout()
        controls_layout.setSpacing(10)
        controls_layout.addWidget(self.body_label)
        controls_layout.addWidget(self.body_combo)
        controls_layout.addSpacing(6)
        controls_layout.addWidget(self.draw_button)
        controls_layout.addWidget(self.clear_button)
        controls_layout.addWidget(self.export_button)
        controls_layout.addSpacing(10)
        controls_layout.addWidget(self.hint_label)
        controls_layout.addStretch()

        # ---------- put everything together ----------
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(16)
        main_layout.addWidget(self.graph_card, 1)
        main_layout.addLayout(controls_layout)

    def prepare_axes(self):
        """An empty, styled graph - with titles and grid, ready for lines."""
        self.ax.clear()
        self.ax.set_title("Temperature of the bodies over time", fontsize=13, fontweight="bold", color="#1f2937")
        self.ax.set_xlabel("Time (s)", color="#374151")
        self.ax.set_ylabel("Temperature (°C)", color="#374151")
        self.ax.grid(True, linestyle="--", alpha=0.35)
        self.ax.spines["top"].set_visible(False)
        self.ax.spines["right"].set_visible(False)
        self.canvas.draw()

    def has_data(self):
        """Is there an experiment to draw or export? If not - tell the user what to do."""
        if len(self.main_window.time_history) == 0:
            QMessageBox.information(self, "No data yet",
                                    "There is no experiment yet.\n"
                                    "Press Start in the main window to run a simulation first.")
            return False
        return True

    def draw_graph(self):
        """Add the line of the chosen body to the graph (what is already drawn stays)."""
        if not self.has_data():
            return

        time_history = self.main_window.time_history
        experiment = self.main_window.experiment_number
        line_style = EXPERIMENT_LINE_STYLES[(experiment - 1) % len(EXPERIMENT_LINE_STYLES)]
        chosen = self.body_combo.currentText()

        if chosen == "Body 1" or chosen == "Both bodies":
            self.ax.plot(time_history, self.main_window.body1_temp_history, color=BODY1_COLOR,
                         linestyle=line_style, linewidth=2.2, label=f"Body 1 (experiment {experiment})")
        if chosen == "Body 2" or chosen == "Both bodies":
            self.ax.plot(time_history, self.main_window.body2_temp_history, color=BODY2_COLOR,
                         linestyle=line_style, linewidth=2.2, label=f"Body 2 (experiment {experiment})")

        self.ax.legend(loc="best", frameon=True, framealpha=0.9)
        self.canvas.draw()

    def clear_graph(self):
        self.prepare_axes()

    def export_to_csv(self):
        """Save the last experiment to a CSV file (time, temperature 1, temperature 2) and open it in Excel."""
        if not self.has_data():
            return

        file_name, _ = QFileDialog.getSaveFileName(
            self, "Save the experiment data", os.path.join(os.path.expanduser("~"), "heat_transfer_results.csv"),
            "CSV files (*.csv)"
        )
        if file_name == '':
            return  # the user pressed Cancel

        time_history = self.main_window.time_history
        body1_temp_history = self.main_window.body1_temp_history
        body2_temp_history = self.main_window.body2_temp_history

        try:
            # utf-8-sig lets Excel show the ° sign correctly
            with open(file_name, 'w', encoding='utf-8-sig') as file:
                file.write("Time (s),Temperature 1 (°C),Temperature 2 (°C)\n")
                for i in range(len(time_history)):
                    file.write(f"{time_history[i]:.4f},{body1_temp_history[i]:.4f},{body2_temp_history[i]:.4f}\n")
        except PermissionError:
            QMessageBox.warning(self, "Can not save the file",
                                "The file is open in another program (Excel?).\n"
                                "Close it and try again.")
            return

        self.open_file(file_name)

    def open_file(self, path):
        """Open the file with the default program of the OS (Excel for csv) - works on Windows, Mac and Linux."""
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
