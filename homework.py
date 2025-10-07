import sys
import sqlite3
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QSpinBox, QComboBox, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QLabel, QStatusBar
)
from PyQt6.QtCore import Qt, QDate


DB_NAME = "library.db"


class LibraryApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Моя библиотека")
        self.resize(800, 500)

        self.conn = sqlite3.connect(DB_NAME)
        self.create_table()

        self.init_ui()
        self.load_books()
        self.update_statusbar()

    def create_table(self):
        query = """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            year INT,
            genre TEXT,
            status TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        self.conn.execute(query)
        self.conn.commit()

    def init_ui(self):
        central_widget = QWidget()
        layout = QVBoxLayout()


        form_layout = QHBoxLayout()
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Название книги *")
        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("Автор *")

        self.year_input = QSpinBox()
        self.year_input.setRange(1800, 2100)
        self.year_input.setValue(QDate.currentDate().year())

        self.genre_input = QComboBox()
        self.genre_input.addItems(["Роман", "Научная", "Фантастика", "Детектив", "Другое"])

        self.status_input = QComboBox()
        self.status_input.addItems(["Читаю", "Прочитано", "Хочу прочитать"])

        form_layout.addWidget(self.title_input)
        form_layout.addWidget(self.author_input)
        form_layout.addWidget(self.year_input)
        form_layout.addWidget(self.genre_input)
        form_layout.addWidget(self.status_input)

        layout.addLayout(form_layout)


        button_layout = QHBoxLayout()
        self.add_btn = QPushButton("Добавить")
        self.update_btn = QPushButton("Обновить")
        self.delete_btn = QPushButton("Удалить")

        self.add_btn.clicked.connect(self.add_book)
        self.update_btn.clicked.connect(self.update_book)
        self.delete_btn.clicked.connect(self.delete_book)

        button_layout.addWidget(self.add_btn)
        button_layout.addWidget(self.update_btn)
        button_layout.addWidget(self.delete_btn)
        layout.addLayout(button_layout)


        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Название", "Автор", "Год", "Жанр", "Статус", "Дата добавления"])
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)


        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)

        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def load_books(self):
        self.table.setRowCount(0)
        query = "SELECT id, title, author, year, genre, status, created_at FROM books ORDER BY id DESC"
        cursor = self.conn.execute(query)
        for row_data in cursor:
            row_number = self.table.rowCount()
            self.table.insertRow(row_number)
            for column, data in enumerate(row_data[1:]):  # пропускаем id
                self.table.setItem(row_number, column, QTableWidgetItem(str(data)))

    def add_book(self):
        title = self.title_input.text().strip()
        author = self.author_input.text().strip()
        year = self.year_input.value()
        genre = self.genre_input.currentText()
        status = self.status_input.currentText()

        if not title or not author:
            QMessageBox.warning(self, "Ошибка", "Поля 'Название' и 'Автор' обязательны.")
            return

        query = "INSERT INTO books (title, author, year, genre, status) VALUES (?, ?, ?, ?, ?)"
        self.conn.execute(query, (title, author, year, genre, status))
        self.conn.commit()

        self.clear_inputs()
        self.load_books()
        self.update_statusbar()

    def update_book(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите книгу для обновления.")
            return

        title = self.title_input.text().strip()
        author = self.author_input.text().strip()
        year = self.year_input.value()
        genre = self.genre_input.currentText()
        status = self.status_input.currentText()

        if not title or not author:
            QMessageBox.warning(self, "Ошибка", "Поля 'Название' и 'Автор' обязательны.")
            return

        book_title = self.table.item(selected, 0).text()
        created_at = self.table.item(selected, 5).text()
        cursor = self.conn.execute("SELECT id FROM books WHERE title=? AND created_at=?", (book_title, created_at))
        book_id = cursor.fetchone()
        if not book_id:
            QMessageBox.warning(self, "Ошибка", "Не удалось определить ID книги.")
            return

        query = """UPDATE books SET title=?, author=?, year=?, genre=?, status=? WHERE id=?"""
        self.conn.execute(query, (title, author, year, genre, status, book_id[0]))
        self.conn.commit()

        self.clear_inputs()
        self.load_books()
        self.update_statusbar()

    def delete_book(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите книгу для удаления.")
            return

        book_title = self.table.item(selected, 0).text()
        created_at = self.table.item(selected, 5).text()
        cursor = self.conn.execute("SELECT id FROM books WHERE title=? AND created_at=?", (book_title, created_at))
        book_id = cursor.fetchone()
        if not book_id:
            return

        self.conn.execute("DELETE FROM books WHERE id=?", (book_id[0],))
        self.conn.commit()

        self.table.removeRow(selected)
        self.update_statusbar()

    def clear_inputs(self):
        self.title_input.clear()
        self.author_input.clear()
        self.year_input.setValue(QDate.currentDate().year())
        self.genre_input.setCurrentIndex(0)
        self.status_input.setCurrentIndex(0)

    def update_statusbar(self):
        cursor = self.conn.execute("SELECT status, COUNT(*) FROM books GROUP BY status")
        stats = {"Прочитано": 0, "Читаю": 0, "Хочу прочитать": 0}
        total = 0
        for status, count in cursor:
            stats[status] = count
            total += count

        msg = f"Всего книг: {total} | Прочитано: {stats['Прочитано']} | В процессе: {stats['Читаю']} | Хочу прочитать: {stats['Хочу прочитать']}"
        self.statusbar.showMessage(msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LibraryApp()
    window.show()
    sys.exit(app.exec())
