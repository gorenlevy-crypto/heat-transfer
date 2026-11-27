import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QFrame, QLayout, QHBoxLayout, QVBoxLayout

# the folder of this file - so the images are found no matter where we run from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# the address of the GitHub repository of this project
GITHUB_URL = "https://github.com/gorenlevy-crypto/heat-transfer"


class About(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("About - Heat Transfer Simulator")
        self.setWindowIcon(QIcon(os.path.join(BASE_DIR, "images", "icon.png")))
        self.setObjectName("aboutWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)

        self.setupUI()

    def setupUI(self):
        # ---------- picture ----------
        self.picture_label = QLabel()
        self.picture_label.setObjectName("aboutPicture")
        picture = QPixmap(os.path.join(BASE_DIR, "images", "about.png")).scaledToWidth(420, Qt.SmoothTransformation)
        self.picture_label.setPixmap(picture)
        self.picture_label.setFixedHeight(picture.height())   # never cut the picture
        self.picture_label.setAlignment(Qt.AlignCenter)

        # ---------- title + what the program does ----------
        self.title_label = QLabel("Heat Transfer Simulator")
        self.title_label.setObjectName("aboutTitle")
        self.title_label.setAlignment(Qt.AlignCenter)

        self.description_label = QLabel(
            "Two bodies are connected by a conducting bar.\n"
            "Heat always flows from the hot body to the cold one,\n"
            "until both of them reach the same temperature."
        )
        self.description_label.setObjectName("aboutText")
        self.description_label.setAlignment(Qt.AlignCenter)

        # ---------- the physics ----------
        self.physics_title_label = QLabel("The physics in every time step Δt")
        self.physics_title_label.setObjectName("sectionTitle")

        self.physics_label = QLabel(
            "Heat current:&nbsp;&nbsp; <b>I<sub>1</sub> = σ·(T<sub>2</sub> − T<sub>1</sub>)</b>"
            "&nbsp;&nbsp; <b>I<sub>2</sub> = σ·(T<sub>1</sub> − T<sub>2</sub>)</b><br>"
            "Heat added:&nbsp;&nbsp;&nbsp; <b>ΔQ = I·Δt</b><br>"
            "New temperature:&nbsp; <b>T = T + ΔQ / (m·c)</b>"
        )
        self.physics_label.setObjectName("aboutText")
        self.physics_label.setTextFormat(Qt.RichText)

        self.physics_card = QFrame()
        self.physics_card.setObjectName("card")
        physics_layout = QVBoxLayout(self.physics_card)
        physics_layout.setContentsMargins(16, 12, 16, 12)
        physics_layout.addWidget(self.physics_title_label)
        physics_layout.addWidget(self.physics_label)

        # ---------- who made it + GitHub link ----------
        self.name_label = QLabel("Created by: Goren Levy")
        self.name_label.setObjectName("aboutName")
        self.name_label.setAlignment(Qt.AlignCenter)

        self.course_label = QLabel("Heat Transfer exercise - Afeka College of Engineering")
        self.course_label.setObjectName("hint")
        self.course_label.setAlignment(Qt.AlignCenter)

        self.github_label = QLabel(f'GitHub: <a href="{GITHUB_URL}" style="color:#ea580c;">{GITHUB_URL}</a>')
        self.github_label.setAlignment(Qt.AlignCenter)
        self.github_label.setOpenExternalLinks(True)
        self.github_label.setTextInteractionFlags(Qt.TextBrowserInteraction)

        self.close_button = QPushButton("Close")
        self.close_button.setObjectName("primary")
        self.close_button.clicked.connect(self.close)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_row.addWidget(self.close_button)
        close_row.addStretch()

        # ---------- put everything together ----------
        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SetFixedSize)   # the window is exactly the size of its content
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(10)
        layout.addWidget(self.picture_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.description_label)
        layout.addWidget(self.physics_card)
        layout.addSpacing(6)
        layout.addWidget(self.name_label)
        layout.addWidget(self.course_label)
        layout.addWidget(self.github_label)
        layout.addSpacing(6)
        layout.addLayout(close_row)
