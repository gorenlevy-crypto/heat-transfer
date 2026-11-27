import os

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QComboBox, QFrame, QHBoxLayout, QVBoxLayout,
)

# the folder of this file - so the images are found no matter where we run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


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

        self.clear_button = QPushButton("Clear")
        self.export_button = QPushButton("Export to CSV")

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
