from pathlib import Path

from PyQt6.QtWidgets import QTextEdit, QWidget, QVBoxLayout, QLabel, QSizePolicy
from vehicle_lang import QueryAddress

class QueryDisplayWidget(QWidget):
    """
    A widget for displaying the details of a query, including its text and
    verification result (e.g. satisfied, falsified, unknown).
    """
    def __init__(self):
        super().__init__()
        
        # Display the query text
        self._query_title_label = QLabel("Query")
        self._query_editor = QTextEdit()
        self._query_editor.setReadOnly(True)
        self._query_editor.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        
        # Display the query result
        witness_title_label = QLabel("Witness")
        self._witness_editor = QTextEdit()
        self._witness_editor.setReadOnly(True)
        self._witness_editor.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        # Create the layout
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self._query_title_label)
        layout.addWidget(self._query_editor)
        layout.addWidget(self._witness_editor)
        layout.addWidget(witness_title_label)

        # Stack them vertically
        self.setLayout(layout)

    def show_query(query_address:QueryAddress, query_file:Path, query_contents):
        pass