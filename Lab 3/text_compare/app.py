"""Графический интерфейс приложения TextCompare."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .comparator import ComparisonResult, compare_texts
from .file_io import read_text_file, save_report


class TextCompareApp(tk.Tk):
    """Главное окно программы сравнения текстовых файлов."""

    def __init__(self) -> None:
        super().__init__()
        self.title("TextCompare — сравнение текстовых файлов")
        self.geometry("1100x720")
        self.minsize(760, 520)
        self.configure(bg="#f3f4f8")

        self.first_path = tk.StringVar()
        self.second_path = tk.StringVar()
        self.mode = tk.StringVar(value="Построчно")
        self.ignore_case = tk.BooleanVar(value=False)
        self.ignore_whitespace = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Выберите два файла для сравнения.")
        self.first_text = ""
        self.second_text = ""
        self.last_result = None

        self._configure_style()
        self._build_menu()
        self._build_interface()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f3f4f8")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f3f4f8", foreground="#242638",
                        font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"),
                        foreground="#27233f")
        style.configure("Sub.TLabel", foreground="#707287")
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8))
        style.configure("Accent.TButton", background="#7657d5",
                        foreground="#ffffff", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton",
                  background=[("active", "#6243c1"), ("disabled", "#b8addc")])
        style.configure("TCheckbutton", background="#ffffff",
                        font=("Segoe UI", 9))
        style.configure("TRadiobutton", background="#ffffff")

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(self)
        file_menu = tk.Menu(menu_bar, tearoff=False)
        file_menu.add_command(label="Открыть первый файл…", command=self._choose_first)
        file_menu.add_command(label="Открыть второй файл…", command=self._choose_second)
        file_menu.add_separator()
        file_menu.add_command(label="Сохранить отчёт…", command=self._save_result)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.destroy)
        menu_bar.add_cascade(label="Файл", menu=file_menu)

        compare_menu = tk.Menu(menu_bar, tearoff=False)
        compare_menu.add_command(label="Сравнить файлы", command=self._compare)
        compare_menu.add_command(label="Очистить результат", command=self._clear_result)
        menu_bar.add_cascade(label="Сравнение", menu=compare_menu)

        help_menu = tk.Menu(menu_bar, tearoff=False)
        help_menu.add_command(label="О программе", command=self._about)
        menu_bar.add_cascade(label="Справка", menu=help_menu)
        self.config(menu=menu_bar)

    def _build_interface(self) -> None:
        outer = ttk.Frame(self, padding=22)
        outer.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 16))
        ttk.Label(header, text="TextCompare", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Сравнение текстовых документов и поиск различий",
            style="Sub.TLabel",
        ).pack(anchor=tk.W, pady=(3, 0))

        files_panel = ttk.Frame(outer, style="Panel.TFrame", padding=15)
        files_panel.pack(fill=tk.X, pady=(0, 12))
        files_panel.columnconfigure(1, weight=1)
        ttk.Label(files_panel, text="Первый файл").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
        ttk.Entry(files_panel, textvariable=self.first_path).grid(row=0, column=1, sticky="ew", pady=6)
        ttk.Button(files_panel, text="Обзор…", command=self._choose_first).grid(row=0, column=2, padx=(8, 0))
        ttk.Label(files_panel, text="Второй файл").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
        ttk.Entry(files_panel, textvariable=self.second_path).grid(row=1, column=1, sticky="ew", pady=6)
        ttk.Button(files_panel, text="Обзор…", command=self._choose_second).grid(row=1, column=2, padx=(8, 0))

        options = ttk.Frame(outer, style="Panel.TFrame", padding=14)
        options.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(options, text="Режим сравнения:", background="#ffffff",
                  font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=(0, 12))
        for value in ("Построчно", "Пословно", "Посимвольно"):
            ttk.Radiobutton(options, text=value, value=value,
                            variable=self.mode).pack(side=tk.LEFT, padx=7)
        ttk.Separator(options, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=12)
        ttk.Checkbutton(options, text="Игнорировать регистр",
                        variable=self.ignore_case).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(options, text="Игнорировать лишние пробелы",
                        variable=self.ignore_whitespace).pack(side=tk.LEFT, padx=5)

        actions = ttk.Frame(outer)
        actions.pack(fill=tk.X, pady=(0, 12))
        ttk.Button(actions, text="Сравнить файлы", style="Accent.TButton",
                   command=self._compare).pack(side=tk.LEFT)
        ttk.Button(actions, text="Сохранить отчёт", command=self._save_result).pack(side=tk.LEFT, padx=8)
        ttk.Button(actions, text="Очистить", command=self._clear_result).pack(side=tk.LEFT)

        stats = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        stats.pack(fill=tk.X, pady=(0, 12))
        self.stats_label = ttk.Label(stats, text="Добавлено: —    Удалено: —    Изменено: —",
                                     background="#ffffff", font=("Segoe UI", 10, "bold"))
        self.stats_label.pack(anchor=tk.W)

        result_panel = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        result_panel.pack(fill=tk.BOTH, expand=True)
        ttk.Label(result_panel, text="Результат сравнения",
                  background="#ffffff", font=("Segoe UI", 11, "bold")).pack(anchor=tk.W, pady=(0, 8))

        text_frame = ttk.Frame(result_panel)
        text_frame.pack(fill=tk.BOTH, expand=True)
        self.result_text = tk.Text(
            text_frame, wrap=tk.NONE, font=("Consolas", 10),
            bg="#fbfbfd", fg="#252638", relief=tk.FLAT,
            padx=10, pady=10, insertbackground="#252638",
        )
        y_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.result_text.yview)
        x_scroll = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.result_text.xview)
        self.result_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.result_text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        self.result_text.tag_configure("added", foreground="#16834a", background="#e8f7ed")
        self.result_text.tag_configure("removed", foreground="#c03945", background="#fdecee")
        self.result_text.tag_configure("header", foreground="#7657d5", font=("Consolas", 10, "bold"))
        self.result_text.insert(tk.END, "Здесь появится результат сравнения.\n")
        self.result_text.configure(state=tk.DISABLED)

        ttk.Label(outer, textvariable=self.status, style="Sub.TLabel").pack(anchor=tk.W, pady=(10, 0))

    def _choose_file(self, variable: tk.StringVar) -> None:
        path = filedialog.askopenfilename(
            title="Выберите текстовый файл",
            filetypes=[("Текстовые файлы", "*.txt *.md *.csv *.log *.py *.json *.xml"),
                       ("Все файлы", "*.*")],
        )
        if path:
            variable.set(path)

    def _choose_first(self) -> None:
        self._choose_file(self.first_path)

    def _choose_second(self) -> None:
        self._choose_file(self.second_path)

    def _compare(self) -> None:
        first_path = self.first_path.get().strip()
        second_path = self.second_path.get().strip()
        if not first_path or not second_path:
            messagebox.showwarning("Не выбраны файлы", "Выберите оба файла перед сравнением.")
            return
        if first_path == second_path:
            messagebox.showwarning("Одинаковые файлы", "Выберите два разных файла.")
            return
        try:
            self.first_text, first_encoding = read_text_file(first_path)
            self.second_text, second_encoding = read_text_file(second_path)
            result = compare_texts(
                self.first_text, self.second_text, self.mode.get(),
                self.ignore_case.get(), self.ignore_whitespace.get(),
            )
            self.last_result = result
            self._show_result(result)
            self.status.set(
                f"Сравнение завершено. Кодировки: {first_encoding} и {second_encoding}."
            )
        except (OSError, UnicodeError, PermissionError) as error:
            messagebox.showerror("Ошибка при работе с файлами", str(error))
            self.status.set("Не удалось выполнить сравнение.")
        except Exception as error:
            messagebox.showerror("Непредвиденная ошибка", f"Операция не выполнена:\n{error}")
            self.status.set("Произошла ошибка. Программа продолжает работу.")

    def _show_result(self, result: ComparisonResult) -> None:
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        for line in result.diff_lines:
            if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
                tag = "header"
            elif line.startswith("+"):
                tag = "added"
            elif line.startswith("-"):
                tag = "removed"
            else:
                tag = None
            self.result_text.insert(tk.END, line + "\n", tag)
        self.result_text.configure(state=tk.DISABLED)
        self.stats_label.configure(
            text=f"Добавлено: {result.added}    Удалено: {result.removed}    "
                 f"Изменено (оценка): {result.changed}"
        )
        self.status.set("Файлы совпадают." if result.equal else "Найдены различия.")

    def _save_result(self) -> None:
        if self.last_result is None:
            messagebox.showinfo("Нет результата", "Сначала выполните сравнение файлов.")
            return
        path = filedialog.asksaveasfilename(
            title="Сохранить отчёт",
            defaultextension=".txt",
            filetypes=[("Текстовый файл", "*.txt"), ("Все файлы", "*.*")],
        )
        if not path:
            return
        try:
            report = (
                "ОТЧЁТ СРАВНЕНИЯ TEXTCOMPARE\n"
                f"Первый файл: {self.first_path.get()}\n"
                f"Второй файл: {self.second_path.get()}\n"
                f"Режим: {self.mode.get()}\n"
                f"Добавлено: {self.last_result.added}\n"
                f"Удалено: {self.last_result.removed}\n"
                f"Изменено (оценка): {self.last_result.changed}\n\n"
                f"{self.last_result.report}\n"
            )
            save_report(path, report)
            messagebox.showinfo("Готово", f"Отчёт сохранён:\n{path}")
            self.status.set("Отчёт успешно сохранён.")
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error))

    def _clear_result(self) -> None:
        self.last_result = None
        self.result_text.configure(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, "Результат очищен. Выберите файлы и выполните сравнение.\n")
        self.result_text.configure(state=tk.DISABLED)
        self.stats_label.configure(text="Добавлено: —    Удалено: —    Изменено: —")
        self.status.set("Ожидание сравнения.")

    def _about(self) -> None:
        messagebox.showinfo(
            "О программе",
            "TextCompare 1.0\n"
            "Программа для сравнения текстовых файлов.\n\n"
            "Возможности: построчное, пословное и посимвольное сравнение, "
            "настройки игнорирования регистра и пробелов, сохранение отчёта.",
        )
