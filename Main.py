import os
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QSlider, QDoubleSpinBox, QFrame,
    QComboBox, QCheckBox, QGridLayout, QHBoxLayout, QVBoxLayout,
)

from Body import Body
from About import About
from GraphWindow import GraphWindow

# the folder of this file - so style.qss and the images are found no matter where we run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MIN_TEMPERATURE = 0.0    # °C
MAX_TEMPERATURE = 200.0  # °C
SLIDER_STEPS_PER_DEGREE = 10   # the sliders move in steps of 0.1 °C

TIMER_INTERVAL_MS = 50   # the timer runs one physics step every 50 ms (20 times a second)
STEP_ACCURACY = 0.1      # in one step the temperature gap may shrink by 10% at most (see time_step)
EQUAL_TEMPERATURES_TOLERANCE = 0.05   # °C - closer than this counts as "equal" for the automatic stop
ARROW_TICKS = 3          # the arrows on the bar move one place every 3 timer ticks
ARROW_CELLS = 12         # how many characters wide the moving arrows are

# the specific heat of common materials in J/(kg·°C). None = "Custom" - the user types the value
MATERIALS = {
    "Custom": None,
    "Water": 4186,
    "Wood": 1700,
    "Aluminum": 897,
    "Glass": 840,
    "Iron": 450,
    "Copper": 385,
    "Silver": 235,
    "Lead": 128,
}

# how many seconds of the experiment pass in one real second
SPEEDS = {
    "x1 (real time)": 1,
    "x10": 10,
    "x100": 100,
    "x1000": 1000,
}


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

        # the simulation
        self.body1 = None
        self.body2 = None
        self.simulation_time = 0.0    # seconds since Start was pressed
        self.experiment_number = 0    # how many times Start was pressed
        self.animation_tick = 0       # counts the timer ticks - moves the arrows on the bar

        # the data of the last experiment - for the graph and the CSV file
        self.time_history = []
        self.body1_temp_history = []
        self.body2_temp_history = []

        # the timer that runs the physics steps
        self.timer = QTimer(self)
        self.timer.setInterval(TIMER_INTERVAL_MS)
        self.timer.timeout.connect(self.timer_method)

        self.setupUI()

        # show the start values (number + color) of both bodies
        self.left_temperature_changed()
        self.right_temperature_changed()

    def setupUI(self):
        # ---------- title ----------
        self.title_label = QLabel('<span style="color:#e4572e;">Heat</span> '
                                  '<span style="color:#1d4ed8;">Transfer</span> Simulator')
        self.title_label.setObjectName("title")
        self.subtitle_label = QLabel("Two bodies exchange heat through a conducting bar. "
                                     "Set the temperatures with the sliders and press Start.")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setObjectName("subtitle")

        # ---------- temperature sliders (the only way to change a temperature) ----------
        self.left_slider = self.create_temperature_slider(MAX_TEMPERATURE)
        self.left_slider.valueChanged.connect(self.left_temperature_changed)
        self.right_slider = self.create_temperature_slider(MIN_TEMPERATURE)
        self.right_slider.valueChanged.connect(self.right_temperature_changed)

        # ---------- the two bodies ----------
        self.left_body = self.create_body_label("Body 1")
        self.right_body = self.create_body_label("Body 2")

        # ---------- the bar between the bodies + its conductivity ----------
        self.conductivity_label = QLabel("Conductivity")
        self.conductivity_label.setObjectName("fieldLabel")
        self.conductivity_label.setAlignment(Qt.AlignCenter)
        self.conductivity_field = self.create_number_field(0.01, 1000.0, 1.0, 2, " J/s°C", 0.1)
        self.conductivity_field.setToolTip("How many joules pass through the bar every second\n"
                                           "for every 1 °C of difference between the bodies")
        self.conductivity_field.valueChanged.connect(self.conductivity_changed)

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

        # bonus - choose a material instead of typing its heat capacity
        self.left_material_combo = self.create_material_combo()
        self.left_material_combo.currentIndexChanged.connect(self.left_material_changed)
        self.right_material_combo = self.create_material_combo()
        self.right_material_combo.currentIndexChanged.connect(self.right_material_changed)

        # bonus - a heater inside every body (0 W = off). It can be changed while the simulation runs
        self.left_heater_field = self.create_number_field(0.0, 5000.0, 0.0, 1, " W", 10.0)
        self.left_heater_field.setToolTip("A heater inside Body 1 - joules added every second.\n"
                                          "It can be changed while the simulation runs.")
        self.right_heater_field = self.create_number_field(0.0, 5000.0, 0.0, 1, " W", 10.0)
        self.right_heater_field.setToolTip("A heater inside Body 2 - joules added every second.\n"
                                           "It can be changed while the simulation runs.")

        # ---------- buttons ----------
        self.start_stop_button = QPushButton("Start")
        self.start_stop_button.setObjectName("startButton")
        self.start_stop_button.setCheckable(True)   # toggle button - pressed (running) / released (stopped)
        self.start_stop_button.clicked.connect(self.start_stop_button_method)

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

        field_names = ["Material", "Temp.", "Mass", "H. Cap.", "Heater"]
        left_fields = [self.left_material_combo, self.left_temperature_field, self.left_mass_field,
                       self.left_heat_capacity_field, self.left_heater_field]
        right_fields = [self.right_material_combo, self.right_temperature_field, self.right_mass_field,
                        self.right_heat_capacity_field, self.right_heater_field]
        for row in range(len(field_names)):
            grid.addWidget(self.create_field_label(field_names[row]), row + 1, 0)
            grid.addWidget(left_fields[row], row + 1, 1)
            grid.addWidget(right_fields[row], row + 1, 3)
            grid.addWidget(self.create_field_label(field_names[row]), row + 1, 4)

        grid.addLayout(buttons_layout, 1, 2, len(field_names), 1)
        grid.setColumnStretch(2, 1)

        # ---------- bonus - simulation speed and automatic stop ----------
        self.speed_label = QLabel("Speed")
        self.speed_label.setObjectName("fieldLabel")
        self.speed_combo = QComboBox()
        for speed_name in SPEEDS:
            self.speed_combo.addItem(speed_name, SPEEDS[speed_name])
        self.speed_combo.setToolTip("How many seconds of the experiment pass in one real second.\n"
                                    "Real materials (water, copper...) change slowly - try x100 or x1000.")

        self.auto_stop_checkbox = QCheckBox("Stop automatically when the temperatures are equal")
        self.auto_stop_checkbox.setChecked(True)

        options_layout = QHBoxLayout()
        options_layout.setContentsMargins(0, 8, 0, 0)
        options_layout.setSpacing(10)
        options_layout.addWidget(self.speed_label)
        options_layout.addWidget(self.speed_combo)
        options_layout.addStretch()
        options_layout.addWidget(self.auto_stop_checkbox)
        grid.addLayout(options_layout, len(field_names) + 1, 0, 1, 5)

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

    def left_temperature_changed(self):
        temperature = self.left_slider.value() / SLIDER_STEPS_PER_DEGREE
        self.show_body_temperature(temperature, self.left_temperature_field, self.left_body)
        self.update_heat_bar(temperature, self.right_temperature_field.value())

    def right_temperature_changed(self):
        temperature = self.right_slider.value() / SLIDER_STEPS_PER_DEGREE
        self.show_body_temperature(temperature, self.right_temperature_field, self.right_body)
        self.update_heat_bar(self.left_temperature_field.value(), temperature)

    def conductivity_changed(self):
        self.update_heat_bar(self.left_temperature_field.value(), self.right_temperature_field.value())

    def left_material_changed(self):
        self.apply_material(self.left_material_combo, self.left_heat_capacity_field)

    def right_material_changed(self):
        self.apply_material(self.right_material_combo, self.right_heat_capacity_field)

    def apply_material(self, material_combo, heat_capacity_field):
        """A material puts its real heat capacity in the field. "Custom" lets the user type any value."""
        specific_heat = material_combo.currentData()
        if specific_heat is None:
            heat_capacity_field.setEnabled(True)
        else:
            heat_capacity_field.setValue(specific_heat)
            heat_capacity_field.setEnabled(False)

    # ---------------- the simulation ----------------

    def start_stop_button_method(self):
        if self.start_stop_button.isChecked():
            self.body1 = Body(self.left_mass_field.value(),
                              self.left_heat_capacity_field.value(),
                              self.left_temperature_field.value())
            self.body2 = Body(self.right_mass_field.value(),
                              self.right_heat_capacity_field.value(),
                              self.right_temperature_field.value())

            # the data of the previous experiment is not needed anymore
            self.simulation_time = 0.0
            self.experiment_number += 1
            self.time_history = [self.simulation_time]
            self.body1_temp_history = [self.body1.temperature]
            self.body2_temp_history = [self.body2.temperature]

            self.set_inputs_enabled(False)
            self.start_stop_button.setText("Stop")
            self.time_label.setText("Time: 0.00 s")
            self.status_label.setText(f"Experiment {self.experiment_number} is running...")
            self.timer.start()
        else:
            # released - stop the timer
            self.stop_simulation(f"Experiment {self.experiment_number} was stopped "
                                 f"after {self.simulation_time:.2f} s.")

    def stop_simulation(self, message):
        self.timer.stop()
        self.start_stop_button.setChecked(False)   # also when the simulation stops by itself
        self.start_stop_button.setText("Start")
        self.set_inputs_enabled(True)
        self.status_label.setText(message)

    def timer_method(self):
        dt = self.time_step()
        conductivity = self.conductivity_field.value()
        heater_power1 = self.left_heater_field.value()    # W = J/s (bonus)
        heater_power2 = self.right_heater_field.value()

        heat_current1 = conductivity * (self.body2.temperature - self.body1.temperature)
        heat_current2 = conductivity * (self.body1.temperature - self.body2.temperature)

        heat1 = heat_current1 * dt + heater_power1 * dt   # ΔQ1 = I1·Δt  (+ the heater: P·Δt)
        heat2 = heat_current2 * dt + heater_power2 * dt   # ΔQ2 = I2·Δt  (+ the heater: P·Δt)

        new_temperature1 = self.body1.add_heat(heat1)
        new_temperature2 = self.body2.add_heat(heat2)
        self.simulation_time += dt
        self.animation_tick += 1

        self.time_history.append(self.simulation_time)
        self.body1_temp_history.append(new_temperature1)
        self.body2_temp_history.append(new_temperature2)

        self.move_slider(self.left_slider, new_temperature1)
        self.move_slider(self.right_slider, new_temperature2)
        self.show_body_temperature(new_temperature1, self.left_temperature_field, self.left_body)
        self.show_body_temperature(new_temperature2, self.right_temperature_field, self.right_body)
        self.update_heat_bar(new_temperature1, new_temperature2)
        self.time_label.setText(f"Time: {self.simulation_time:.2f} s")

        # ---- bonus - automatic stop ----
        heaters_are_on = heater_power1 > 0 or heater_power2 > 0
        if new_temperature1 > MAX_TEMPERATURE or new_temperature2 > MAX_TEMPERATURE:
            self.stop_simulation(f"A body passed {MAX_TEMPERATURE:.0f} °C (the top of the scale) - "
                                 f"stopped after {self.simulation_time:.2f} s.")
        elif (self.auto_stop_checkbox.isChecked() and not heaters_are_on
              and abs(new_temperature1 - new_temperature2) < EQUAL_TEMPERATURES_TOLERANCE):
            final_temperature = (new_temperature1 + new_temperature2) / 2
            self.stop_simulation(f"The temperatures are equal ({final_temperature:.1f} °C) "
                                 f"after {self.simulation_time:.2f} s - stopped automatically.")

    def time_step(self):
        """
        Δt of one physics step, in seconds - the time between two timer ticks, times the chosen speed.
        In every step the gap between the temperatures shrinks by σ·Δt·(1/(m1·c1) + 1/(m2·c2)) of itself.
        If the step is too big the bodies would "jump over" each other, so when the bodies are very
        light (or the bar conducts very well) we use a smaller step - the simulation stays correct.
        """
        dt = TIMER_INTERVAL_MS / 1000 * self.speed_combo.currentData()
        conductivity = self.conductivity_field.value()
        heat_capacity1 = self.body1.mass * self.body1.heat_capacity   # m1·c1 in J/°C
        heat_capacity2 = self.body2.mass * self.body2.heat_capacity   # m2·c2 in J/°C
        largest_accurate_dt = STEP_ACCURACY / (conductivity * (1 / heat_capacity1 + 1 / heat_capacity2))
        if dt > largest_accurate_dt:
            dt = largest_accurate_dt
        return dt

    def show_body_temperature(self, temperature, temperature_field, body_label):
        temperature_field.setValue(temperature)
        body_label.setStyleSheet(f"background-color: {self.temperature_to_color(temperature)};")

    def move_slider(self, slider, temperature):
        slider.blockSignals(True)
        slider.setValue(round(temperature * SLIDER_STEPS_PER_DEGREE))
        slider.blockSignals(False)

    def temperature_to_color(self, temperature):
        # 0 is black, 200 is red
        red = round(temperature / MAX_TEMPERATURE * 255)
        if red < 0:
            red = 0
        if red > 255:
            red = 255
        return f"rgb({red}, 0, 0)"

    def update_heat_bar(self, left_temperature, right_temperature):
        left_color = self.temperature_to_color(left_temperature)
        right_color = self.temperature_to_color(right_temperature)
        self.heat_bar.setStyleSheet(
            f"QFrame#heatBar {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            f"stop:0 {left_color}, stop:1 {right_color}); }}"
        )

        heat_flow = self.conductivity_field.value() * (left_temperature - right_temperature)  # W, from body 1 to body 2
        if abs(left_temperature - right_temperature) < EQUAL_TEMPERATURES_TOLERANCE:
            self.flow_label.setText("Heat flow: 0.00 W")
            self.flow_arrows_label.setText("")
        elif heat_flow > 0:
            self.flow_label.setText(f"Heat flow: {heat_flow:.2f} W  (1 → 2)")
            self.flow_arrows_label.setText(self.moving_arrows("›", 1))
        else:
            self.flow_label.setText(f"Heat flow: {-heat_flow:.2f} W  (2 → 1)")
            self.flow_arrows_label.setText(self.moving_arrows("‹", -1))

    def moving_arrows(self, arrow, direction):
        """
        Bonus animation - a row of arrows like "›  ›  ›  ›". Every few timer ticks they move one place
        in the direction of the heat (direction 1 = to the right, -1 = to the left).
        """
        shift = (self.animation_tick // ARROW_TICKS) % 3
        text = ""
        for place in range(ARROW_CELLS):
            if (place - direction * shift) % 3 == 0:
                text += arrow
            else:
                text += " "
        return text

    def set_inputs_enabled(self, enabled):
        self.left_slider.setEnabled(enabled)
        self.right_slider.setEnabled(enabled)
        self.left_material_combo.setEnabled(enabled)
        self.right_material_combo.setEnabled(enabled)
        self.left_mass_field.setEnabled(enabled)
        self.right_mass_field.setEnabled(enabled)
        # the heat capacity can be typed only for a "Custom" material
        self.left_heat_capacity_field.setEnabled(enabled and self.left_material_combo.currentData() is None)
        self.right_heat_capacity_field.setEnabled(enabled and self.right_material_combo.currentData() is None)
        self.conductivity_field.setEnabled(enabled)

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

    def closeEvent(self, event):
        self.timer.stop()
        if self.graph_window is not None:
            self.graph_window.close()
        if self.about_window is not None:
            self.about_window.close()
        event.accept()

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

    def create_material_combo(self):
        material_combo = QComboBox()
        for material_name in MATERIALS:
            material_combo.addItem(material_name, MATERIALS[material_name])
        material_combo.setMinimumWidth(150)
        material_combo.setToolTip("Choose a material to use its real heat capacity,\n"
                                  "or \"Custom\" to type any value")
        return material_combo

    def create_temperature_field(self, temperature):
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
