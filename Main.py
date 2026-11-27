import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QSlider, QDoubleSpinBox, QFrame,
    QGridLayout, QHBoxLayout, QVBoxLayout,
)

from About import About
from GraphWindow import GraphWindow

# the folder of this file - so style.qss and the images are found no matter where we run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MIN_TEMPERATURE = 0.0    # °C
MAX_TEMPERATURE = 200.0  # °C
SLIDER_STEPS_PER_DEGREE = 10   # the sliders move in steps of 0.1 °C


class HeatTransfer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Heat Transfer Simulator")
        self.setWindowIcon(QIcon(os.path.join(BASE_DIR, "images", "icon.png")))
        self.setObjectName("mainWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)  # lets style.qss paint the window background

        # the other windows - created the first time they are opened
        self.about_window = None
        self.graph_window = None

        self.setupUI()

    def setupUI(self):
        # ---------- title ----------
        self.title_label = QLabel('<span style="color:#e4572e;">Heat</span> '
                                  '<span style="color:#1d4ed8;">Transfer</span> Simulator')
        self.title_label.setObjectName("title")
        self.subtitle_label = QLabel("Two bodies exchange heat through a conducting bar. "
                                     "Set the temperatures with the sliders and press Start.")
        self.subtitle_label.setObjectName("subtitle")

        # ---------- temperature sliders (the only way to change a temperature) ----------
        self.left_slider = self.create_temperature_slider(MAX_TEMPERATURE)
        self.right_slider = self.create_temperature_slider(MIN_TEMPERATURE)

        # ---------- the two bodies ----------
        self.left_body = self.create_body_label("Body 1")
        self.right_body = self.create_body_label("Body 2")

        # ---------- the bar between the bodies + its conductivity ----------
        self.conductivity_label = QLabel("Conductivity")
        self.conductivity_label.setObjectName("fieldLabel")
        self.conductivity_label.setAlignment(Qt.AlignCenter)
        self.conductivity_field = self.create_number_field(0.01, 1000.0, 1.0, 2, " J/s°C", 0.1)

        self.heat_bar = QFrame()
        self.heat_bar.setObjectName("heatBar")
        self.heat_bar.setFixedHeight(40)
        self.flow_arrows_label = QLabel("")
        self.flow_arrows_label.setObjectName("flowArrows")
        self.flow_arrows_label.setAlignment(Qt.AlignCenter)
        bar_layout = QHBoxLayout(self.heat_bar)
        bar_layout.setContentsMargins(4, 0, 4, 0)
        bar_layout.addWidget(self.flow_arrows_label)

        self.flow_label = QLabel("Heat flow: 0.00 W")
        self.flow_label.setObjectName("flowLabel")
        self.flow_label.setAlignment(Qt.AlignCenter)

        middle_layout = QVBoxLayout()
        middle_layout.addWidget(self.conductivity_label)
        middle_layout.addWidget(self.conductivity_field, 0, Qt.AlignHCenter)
        middle_layout.addStretch()
        middle_layout.addWidget(self.heat_bar)
        middle_layout.addWidget(self.flow_label)
        middle_layout.addStretch()

        # ---------- number fields of every body (the units are inside the fields) ----------
        self.left_temperature_field = self.create_temperature_field(MAX_TEMPERATURE)
        self.right_temperature_field = self.create_temperature_field(MIN_TEMPERATURE)
        self.left_mass_field = self.create_number_field(0.01, 1000.0, 10.0, 2, " kg", 0.5)
        self.right_mass_field = self.create_number_field(0.01, 1000.0, 10.0, 2, " kg", 0.5)
        self.left_heat_capacity_field = self.create_number_field(0.01, 10000.0, 0.4, 2, " J/kg°C", 0.1)
        self.right_heat_capacity_field = self.create_number_field(0.01, 10000.0, 0.4, 2, " J/kg°C", 0.1)

        # ---------- buttons ----------
        self.start_stop_button = QPushButton("Start")
        self.start_stop_button.setObjectName("startButton")
        self.start_stop_button.setCheckable(True)   # toggle button - pressed (running) / released (stopped)

        self.graphs_button = QPushButton("Graphs")
        self.graphs_button.clicked.connect(self.open_graph_window)
        self.about_button = QPushButton("About")
        self.about_button.clicked.connect(self.open_about_window)

        buttons_layout = QVBoxLayout()
        buttons_layout.setSpacing(10)
        buttons_layout.addWidget(self.start_stop_button)
        buttons_layout.addWidget(self.graphs_button)
        buttons_layout.addWidget(self.about_button)
        buttons_layout.addStretch()

        # ---------- the card that holds the simulation ----------
        # columns: 0 = left slider / labels, 1 = body 1 / its fields, 2 = middle,
        #          3 = body 2 / its fields, 4 = right slider / labels
        self.card = QFrame()
        self.card.setObjectName("card")
        grid = QGridLayout(self.card)
        grid.setContentsMargins(22, 22, 22, 22)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        grid.addWidget(self.left_slider, 0, 0, Qt.AlignHCenter)
        grid.addWidget(self.left_body, 0, 1)
        grid.addLayout(middle_layout, 0, 2)
        grid.addWidget(self.right_body, 0, 3)
        grid.addWidget(self.right_slider, 0, 4, Qt.AlignHCenter)

        left_labels = ["Temp.", "Mass", "H. Cap."]
        left_fields = [self.left_temperature_field, self.left_mass_field, self.left_heat_capacity_field]
        right_fields = [self.right_temperature_field, self.right_mass_field, self.right_heat_capacity_field]
        for row in range(len(left_labels)):
            grid.addWidget(self.create_field_label(left_labels[row]), row + 1, 0)
            grid.addWidget(left_fields[row], row + 1, 1)
            grid.addWidget(right_fields[row], row + 1, 3)
            grid.addWidget(self.create_field_label(left_labels[row]), row + 1, 4)

        grid.addLayout(buttons_layout, 1, 2, len(left_labels), 1)
        grid.setColumnStretch(2, 1)

        # ---------- status line ----------
        self.time_label = QLabel("Time: 0.00 s")
        self.time_label.setObjectName("timeLabel")
        self.status_label = QLabel("Ready - set the temperatures with the sliders and press Start.")
        self.status_label.setObjectName("statusLabel")

        status_layout = QHBoxLayout()
        status_layout.addWidget(self.time_label)
        status_layout.addSpacing(16)
        status_layout.addWidget(self.status_label, 1)

        # ---------- put everything together ----------
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 18, 24, 18)
        main_layout.setSpacing(10)
        main_layout.addWidget(self.title_label)
        main_layout.addWidget(self.subtitle_label)
        main_layout.addWidget(self.card)
        main_layout.addLayout(status_layout)

    # ---------------- the other windows ----------------

    def open_graph_window(self):
        if self.graph_window is None:
            self.graph_window = GraphWindow(self)   # the graph window gets the main window to reach the data
        self.graph_window.show()
        self.graph_window.raise_()
        self.graph_window.activateWindow()

    def open_about_window(self):
        if self.about_window is None:
            self.about_window = About()
        self.about_window.show()
        self.about_window.raise_()
        self.about_window.activateWindow()

    # ---------------- small helpers that build the widgets ----------------

    def create_temperature_slider(self, temperature):
        slider = QSlider(Qt.Vertical)
        slider.setRange(int(MIN_TEMPERATURE * SLIDER_STEPS_PER_DEGREE), int(MAX_TEMPERATURE * SLIDER_STEPS_PER_DEGREE))
        slider.setValue(int(temperature * SLIDER_STEPS_PER_DEGREE))
        slider.setPageStep(10 * SLIDER_STEPS_PER_DEGREE)
        slider.setMinimumHeight(170)
        return slider

    def create_body_label(self, name):
        body_label = QLabel(name)
        body_label.setObjectName("body")
        body_label.setAlignment(Qt.AlignCenter)
        body_label.setFixedSize(150, 170)
        return body_label

    def create_number_field(self, minimum, maximum, value, decimals, suffix, step):
        field = QDoubleSpinBox()
        field.setDecimals(decimals)
        field.setRange(minimum, maximum)
        field.setSingleStep(step)
        field.setValue(value)
        field.setSuffix(suffix)
        field.setAlignment(Qt.AlignCenter)
        field.setMinimumWidth(150)
        return field

    def create_temperature_field(self, temperature):
        """A number field that only shows the temperature - it is changed by the slider."""
        field = self.create_number_field(MIN_TEMPERATURE, MAX_TEMPERATURE, temperature, 1, " °C", 0.1)
        field.setObjectName("temperatureField")
        field.setReadOnly(True)              # the up/down buttons are hidden in style.qss
        field.setFocusPolicy(Qt.NoFocus)
        return field

    def create_field_label(self, text):
        label = QLabel(text)
        label.setObjectName("fieldLabel")
        label.setAlignment(Qt.AlignCenter)
        return label


def read_style_sheet():
    """Read style.qss. The images in it are written as images/..., so we give them the full path."""
    with open(os.path.join(BASE_DIR, "style.qss"), encoding="utf-8") as style_file:
        style = style_file.read()
    images_folder = os.path.join(BASE_DIR, "images").replace("\\", "/")
    return style.replace("url(images/", f"url({images_folder}/")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")   # the same look on every computer - style.qss is built on top of it
    app.setStyleSheet(read_style_sheet())
    window = HeatTransfer()
    window.show()
    sys.exit(app.exec())
