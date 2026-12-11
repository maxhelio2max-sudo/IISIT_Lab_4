"""
Графический интерфейс экспертной системы поддержки принятия коллективных решений
для предметной области «Выбор совместного места отдыха».

Запуск: python main.py
"""

import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
from typing import List

from models import (
    DEFAULT_CATEGORIES,
    Ballot,
    Candidate,
    CollectiveDecisionAnalyzer,
)


class VacationDecisionApp:
    """Главное окно приложения для коллективного выбора места отдыха."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Экспертная система: Выбор совместного места отдыха")
        self.root.geometry("1120x680")
        self.root.minsize(950, 580)

        # Состояние приложения: справочник типов отдыха, варианты и голоса
        self.categories: List[str] = list(DEFAULT_CATEGORIES)
        self.candidates: List[Candidate] = [
            Candidate("Сочи", "Пляжный курорт"),
            Candidate("Красная Поляна", "Горнолыжный курорт"),
            Candidate("Казань", "Экскурсионный тур"),
            Candidate("Алтай", "Эко-туризм и кемпинг"),
        ]
        self.ballots: List[Ballot] = []

        # Текущий порядок вариантов в интерфейсе голосования
        self.current_ranking: List[str] = [c.name for c in self.candidates]

        self._build_ui()
        self._refresh_ranking_listbox()

    def _build_ui(self) -> None:
        """Создаёт и размещает элементы графического интерфейса."""
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Левая колонка: управление вариантами (со справочником) и голосование
        left_frame = ttk.Frame(main_frame, width=410)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)

        # --- Блок 1: Добавление вариантов с использованием справочника ---
        dict_group = ttk.LabelFrame(
            left_frame,
            text="1. Варианты отдыха (с использованием справочника)",
            padding=8,
        )
        dict_group.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(dict_group, text="Название места:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.entry_place = ttk.Entry(dict_group)
        self.entry_place.grid(row=0, column=1, sticky=tk.EW, padx=(6, 0), pady=2)

        ttk.Label(dict_group, text="Тип (справочник):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.combo_category = ttk.Combobox(
            dict_group,
            values=self.categories,
            state="readonly",
        )
        self.combo_category.current(0)
        self.combo_category.grid(row=1, column=1, sticky=tk.EW, padx=(6, 0), pady=2)

        # Кнопки добавления/удаления варианта и пополнения справочника
        btn_cand_frame = ttk.Frame(dict_group)
        btn_cand_frame.grid(row=2, column=0, columnspan=2, sticky=tk.EW, pady=(6, 0))
        ttk.Button(
            btn_cand_frame, text="+ Добавить место", command=self._add_candidate
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))
        ttk.Button(
            btn_cand_frame, text="Удалить выбранное", command=self._remove_selected_candidate
        ).pack(side=tk.LEFT, expand=True, fill=tk.X)

        dict_add_frame = ttk.Frame(dict_group)
        dict_add_frame.grid(row=3, column=0, columnspan=2, sticky=tk.EW, pady=(6, 0))
        self.entry_new_cat = ttk.Entry(dict_add_frame)
        self.entry_new_cat.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))
        ttk.Button(
            dict_add_frame, text="+ В справочник", command=self._add_category_to_dict
        ).pack(side=tk.LEFT)

        dict_group.columnconfigure(1, weight=1)

        # --- Блок 2: Голосование (ранжирование предпочтений) ---
        vote_group = ttk.LabelFrame(
            left_frame,
            text="2. Голосование (расставьте приоритет от 1-го места)",
            padding=8,
        )
        vote_group.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        voter_frame = ttk.Frame(vote_group)
        voter_frame.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(voter_frame, text="Участник:").pack(side=tk.LEFT)
        self.entry_voter = ttk.Entry(voter_frame)
        self.entry_voter.insert(0, "Участник №1")
        self.entry_voter.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

        self.listbox_ranking = tk.Listbox(
            vote_group,
            selectmode=tk.SINGLE,
            font=("Segoe UI", 10),
            activestyle="none",
        )
        self.listbox_ranking.pack(fill=tk.BOTH, expand=True)

        move_frame = ttk.Frame(vote_group)
        move_frame.pack(fill=tk.X, pady=(6, 4))
        ttk.Button(move_frame, text="▲ Выше", command=self._move_up).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4)
        )
        ttk.Button(move_frame, text="▼ Ниже", command=self._move_down).pack(
            side=tk.LEFT, expand=True, fill=tk.X
        )

        ttk.Button(
            vote_group, text="СОХРАНИТЬ ГОЛОС", command=self._save_ballot
        ).pack(fill=tk.X, pady=(2, 0))

        # --- Блок 3: Управление расчётом и демонстрацией ---
        action_group = ttk.LabelFrame(left_frame, text="3. Расчёт и демонстрация", padding=8)
        action_group.pack(fill=tk.X)

        ttk.Button(
            action_group, text="РАССЧИТАТЬ МОДЕЛИ", command=self._calculate_models
        ).pack(fill=tk.X, pady=(0, 4))

        demo_frame = ttk.Frame(action_group)
        demo_frame.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(
            demo_frame, text="Демо-пример", command=self._load_standard_demo
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))
        ttk.Button(
            demo_frame, text="Демо (парадокс)", command=self._load_paradox_demo
        ).pack(side=tk.LEFT, expand=True, fill=tk.X)

        ttk.Button(
            action_group, text="Очистить все голоса", command=self._clear_ballots
        ).pack(fill=tk.X)

        # Правая колонка: журнал голосования и аналитический отчёт
        right_frame = ttk.LabelFrame(
            main_frame,
            text="Аналитический отчёт и журнал голосования",
            padding=8,
        )
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.text_output = scrolledtext.ScrolledText(
            right_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            state=tk.NORMAL,
        )
        self.text_output.pack(fill=tk.BOTH, expand=True)
        self._log_line(
            "[System] Система готова к работе. Вы можете добавить варианты отдыха из "
            "справочника, проголосовать вручную или загрузить демо-пример."
        )

    def _get_candidate_by_name(self, name: str) -> Candidate:
        """Находит объект Candidate по его названию."""
        for c in self.candidates:
            if c.name == name:
                return c
        raise KeyError(name)

    def _refresh_ranking_listbox(self, selected_index: int = 0) -> None:
        """Обновляет список вариантов с отображением текущего места и категории."""
        self.listbox_ranking.delete(0, tk.END)
        for idx, name in enumerate(self.current_ranking, start=1):
            cand = self._get_candidate_by_name(name)
            self.listbox_ranking.insert(tk.END, f"{idx}. {cand.display_name()}")

        if self.current_ranking:
            idx = max(0, min(selected_index, len(self.current_ranking) - 1))
            self.listbox_ranking.selection_set(idx)

    def _log_line(self, message: str) -> None:
        """Добавляет строку в область вывода."""
        self.text_output.insert(tk.END, message + "\n")
        self.text_output.see(tk.END)

    def _add_category_to_dict(self) -> None:
        """Добавляет новую категорию отдыха в справочник."""
        new_cat = self.entry_new_cat.get().strip()
        if not new_cat:
            messagebox.showwarning("Справочник", "Введите название нового типа отдыха.")
            return
        if new_cat in self.categories:
            messagebox.showinfo("Справочник", "Такой тип отдыха уже есть в справочнике.")
            return

        self.categories.append(new_cat)
        self.combo_category["values"] = self.categories
        self.combo_category.set(new_cat)
        self.entry_new_cat.delete(0, tk.END)
        self._log_line(f"[Справочник] Добавлен новый тип отдыха: «{new_cat}».")

    def _confirm_reset_ballots_if_needed(self) -> bool:
        """
        При изменении списка вариантов все бюллетени должны быть сброшены,
        так как модели требуют строгого ранжирования одинакового набора альтернатив.
        """
        if not self.ballots:
            return True
        ok = messagebox.askyesno(
            "Изменение списка вариантов",
            "При изменении списка мест отдыха сохранённые голоса будут сброшены, "
            "чтобы все участники ранжировали одинаковый набор вариантов. Продолжить?",
        )
        if ok:
            self.ballots.clear()
            self._log_line("[System] Список голосов сброшен из-за изменения вариантов.")
        return ok

    def _add_candidate(self) -> None:
        """Добавляет новый вариант отдыха, используя выбранную категорию из справочника."""
        name = self.entry_place.get().strip()
        category = self.combo_category.get().strip()

        if not name:
            messagebox.showwarning("Ошибка ввода", "Введите название места отдыха.")
            return
        if any(c.name.lower() == name.lower() for c in self.candidates):
            messagebox.showwarning("Дубликат", f"Вариант «{name}» уже есть в списке.")
            return
        if not self._confirm_reset_ballots_if_needed():
            return

        cand = Candidate(name=name, category=category)
        self.candidates.append(cand)
        self.current_ranking.append(cand.name)
        self.entry_place.delete(0, tk.END)
        self._refresh_ranking_listbox(len(self.current_ranking) - 1)
        self._log_line(f"[Варианты] Добавлен вариант: {cand.display_name()}.")

    def _remove_selected_candidate(self) -> None:
        """Удаляет выбранный вариант отдыха из списка."""
        selection = self.listbox_ranking.curselection()
        if not selection:
            messagebox.showwarning("Удаление", "Выберите вариант в списке голосования.")
            return
        if len(self.candidates) <= 2:
            messagebox.showwarning(
                "Ограничение", "В голосовании должно оставаться минимум 2 варианта."
            )
            return
        if not self._confirm_reset_ballots_if_needed():
            return

        idx = selection[0]
        target_name = self.current_ranking[idx]
        self.current_ranking.pop(idx)
        self.candidates = [c for c in self.candidates if c.name != target_name]
        self._refresh_ranking_listbox(idx)
        self._log_line(f"[Варианты] Удалён вариант «{target_name}».")

    def _move_up(self) -> None:
        """Поднимает выбранный вариант на одну позицию выше в предпочтениях."""
        selection = self.listbox_ranking.curselection()
        if not selection or selection[0] == 0:
            return
        idx = selection[0]
        self.current_ranking[idx - 1], self.current_ranking[idx] = (
            self.current_ranking[idx],
            self.current_ranking[idx - 1],
        )
        self._refresh_ranking_listbox(idx - 1)

    def _move_down(self) -> None:
        """Опускает выбранный вариант на одну позицию ниже в предпочтениях."""
        selection = self.listbox_ranking.curselection()
        if not selection or selection[0] >= len(self.current_ranking) - 1:
            return
        idx = selection[0]
        self.current_ranking[idx + 1], self.current_ranking[idx] = (
            self.current_ranking[idx],
            self.current_ranking[idx + 1],
        )
        self._refresh_ranking_listbox(idx + 1)

    def _save_ballot(self) -> None:
        """Сохраняет текущее ранжирование в качестве голоса участника."""
        voter_name = self.entry_voter.get().strip() or f"Участник №{len(self.ballots) + 1}"
        ballot = Ballot(voter_name=voter_name, ranking=list(self.current_ranking))
        self.ballots.append(ballot)

        order_str = " > ".join(ballot.ranking)
        self._log_line(f"[Голос №{len(self.ballots)}] {voter_name}: {order_str}")

        # Автоматически подставляем следующий номер участника для удобства
        self.entry_voter.delete(0, tk.END)
        self.entry_voter.insert(0, f"Участник №{len(self.ballots) + 1}")

    def _clear_ballots(self) -> None:
        """Очищает все сохранённые голоса и журнал вывода."""
        self.ballots.clear()
        self.text_output.delete("1.0", tk.END)
        self.entry_voter.delete(0, tk.END)
        self.entry_voter.insert(0, "Участник №1")
        self._log_line("[System] Все голоса очищены.")

    def _calculate_models(self) -> None:
        """Запускает расчёт всех моделей и выводит императивный отчёт."""
        try:
            analyzer = CollectiveDecisionAnalyzer(self.candidates, self.ballots)
        except ValueError as exc:
            messagebox.showwarning("Недостаточно данных", str(exc))
            return

        report = analyzer.build_imperative_report()
        self.text_output.delete("1.0", tk.END)
        self.text_output.insert(tk.END, report + "\n")

    def _load_standard_demo(self) -> None:
        """
        Загружает демонстрационный пример (7 участников, 4 места отдыха),
        где относительное большинство и консенсусные методы (Кондорсе, Борда)
        дают разные результаты.
        """
        self.candidates = [
            Candidate("Сочи", "Пляжный курорт"),
            Candidate("Красная Поляна", "Горнолыжный курорт"),
            Candidate("Казань", "Экскурсионный тур"),
            Candidate("Алтай", "Эко-туризм и кемпинг"),
        ]
        self.current_ranking = [c.name for c in self.candidates]
        self._refresh_ranking_listbox()

        demo_rankings = [
            ("Алексей", ["Сочи", "Красная Поляна", "Казань", "Алтай"]),
            ("Мария", ["Сочи", "Красная Поляна", "Казань", "Алтай"]),
            ("Дмитрий", ["Сочи", "Казань", "Красная Поляна", "Алтай"]),
            ("Елена", ["Красная Поляна", "Сочи", "Алтай", "Казань"]),
            ("Иван", ["Красная Поляна", "Казань", "Сочи", "Алтай"]),
            ("Ольга", ["Казань", "Красная Поляна", "Алтай", "Сочи"]),
            ("Сергей", ["Алтай", "Красная Поляна", "Сочи", "Казань"]),
        ]
        self.ballots = [Ballot(name, order) for name, order in demo_rankings]

        self.text_output.delete("1.0", tk.END)
        self._log_line("[Demo] Загружен демонстрационный пример (7 участников):")
        for idx, b in enumerate(self.ballots, start=1):
            self._log_line(f"  Голос №{idx} ({b.voter_name}): {' > '.join(b.ranking)}")
        self._log_line("\nНажмите «РАССЧИТАТЬ МОДЕЛИ» для получения аналитического отчёта.")

    def _load_paradox_demo(self) -> None:
        """
        Загружает пример профиля голосования из теории (табл. 2.2 методички),
        демонстрирующий парадокс Кондорсе (отсутствие явного победителя).
        """
        self.candidates = [
            Candidate("Сочи", "Пляжный курорт"),
            Candidate("Казань", "Экскурсионный тур"),
            Candidate("Алтай", "Эко-туризм и кемпинг"),
        ]
        self.current_ranking = [c.name for c in self.candidates]
        self._refresh_ranking_listbox()

        self.ballots = []
        # Профиль из табл. 2.2: 8 голосов (a>b>c), 7 голосов (b>c>a), 6 голосов (c>a>b)
        for i in range(8):
            self.ballots.append(Ballot(f"Группа A-{i+1}", ["Сочи", "Казань", "Алтай"]))
        for i in range(7):
            self.ballots.append(Ballot(f"Группа B-{i+1}", ["Казань", "Алтай", "Сочи"]))
        for i in range(6):
            self.ballots.append(Ballot(f"Группа C-{i+1}", ["Алтай", "Сочи", "Казань"]))

        self.text_output.delete("1.0", tk.END)
        self._log_line(
            "[Demo] Загружен профиль с парадоксом Кондорсе (21 голос: 8 / 7 / 6)."
        )
        self._log_line("Нажмите «РАССЧИТАТЬ МОДЕЛИ» для анализа парадокса.")


def main() -> None:
    """Точка входа в приложение."""
    root = tk.Tk()
    VacationDecisionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()