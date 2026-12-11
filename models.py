"""
Модуль моделей принятия коллективных решений для предметной области
«Выбор совместного места отдыха».

Содержит структуры данных, справочник категорий отдыха и реализации:
1) модели относительного большинства;
2) модели Кондорсе (явный победитель, правило Копленда, правило Симпсона);
3) модели Борда.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Candidate:
    """Вариант места отдыха, участвующий в голосовании."""

    name: str
    category: str

    def display_name(self) -> str:
        """Возвращает человекочитаемое представление варианта."""
        return f"{self.name} [{self.category}]"


@dataclass
class Ballot:
    """Бюллетень (строгое ранжирование вариантов одним участником)."""

    voter_name: str
    ranking: List[str]  # Список названий вариантов от лучшего (индекс 0) к худшему


# Базовый справочник видов отдыха (используется при добавлении кандидатов)
DEFAULT_CATEGORIES: List[str] = [
    "Пляжный курорт",
    "Горнолыжный курорт",
    "Экскурсионный тур",
    "Эко-туризм и кемпинг",
    "Санаторий / SPA",
    "Загородный коттедж",
]


class CollectiveDecisionAnalyzer:
    """
    Вычислительное ядро экспертной системы поддержки принятия
    коллективных решений.
    """

    def __init__(self, candidates: List[Candidate], ballots: List[Ballot]) -> None:
        if len(candidates) < 2:
            raise ValueError("Для расчёта должно быть не менее 2 вариантов отдыха.")
        if not ballots:
            raise ValueError("Не подано ни одного голоса.")

        self.candidates: List[Candidate] = candidates
        self.candidate_names: List[str] = [c.name for c in candidates]
        self.ballots: List[Ballot] = ballots
        self.pairwise_matrix: Dict[Tuple[str, str], int] = self._build_pairwise_matrix()

    def _build_pairwise_matrix(self) -> Dict[Tuple[str, str], int]:
        """
        Строит матрицу попарных сравнений N(a, b):
        количество участников, для которых вариант `a` предпочтительнее `b`.
        """
        matrix: Dict[Tuple[str, str], int] = {}
        for a in self.candidate_names:
            for b in self.candidate_names:
                if a != b:
                    matrix[(a, b)] = 0

        for ballot in self.ballots:
            # Определяем позицию каждого варианта (меньше индекс — выше приоритет)
            pos = {name: idx for idx, name in enumerate(ballot.ranking)}
            for a in self.candidate_names:
                for b in self.candidate_names:
                    if a != b and pos[a] < pos[b]:
                        matrix[(a, b)] += 1
        return matrix

    def plurality(self) -> Tuple[List[str], Dict[str, int]]:
        """
        Модель относительного большинства.
        Учитываются только первые места в предпочтениях участников.
        """
        counts: Dict[str, int] = {name: 0 for name in self.candidate_names}
        for ballot in self.ballots:
            first_choice = ballot.ranking[0]
            counts[first_choice] += 1

        max_votes = max(counts.values())
        winners = [name for name, score in counts.items() if score == max_votes]
        return winners, counts

    def condorcet_winner(self) -> Tuple[Optional[str], Dict[str, List[str]]]:
        """
        Поиск явного победителя по Кондорсе.
        Возвращает имя победителя (или None, если его нет) и словарь поражений/ничьих.
        """
        losses_or_ties: Dict[str, List[str]] = {name: [] for name in self.candidate_names}
        winner: Optional[str] = None

        for a in self.candidate_names:
            beats_all = True
            for b in self.candidate_names:
                if a == b:
                    continue
                n_ab = self.pairwise_matrix[(a, b)]
                n_ba = self.pairwise_matrix[(b, a)]
                if n_ab < n_ba:
                    beats_all = False
                    losses_or_ties[a].append(f"проиграл «{b}» ({n_ab}:{n_ba})")
                elif n_ab == n_ba:
                    beats_all = False
                    losses_or_ties[a].append(f"ничья с «{b}» ({n_ab}:{n_ba})")
            if beats_all:
                winner = a

        return winner, losses_or_ties

    def copeland(self) -> Tuple[List[str], Dict[str, int], Dict[str, Tuple[int, int, int]]]:
        """
        Правило Копленда:
        +1 за победу в попарном сравнении, -1 за поражение, 0 за ничью.
        Возвращает победителей, итоговые оценки и статистику (победы, ничьи, поражения).
        """
        scores: Dict[str, int] = {name: 0 for name in self.candidate_names}
        stats: Dict[str, Tuple[int, int, int]] = {}

        for a in self.candidate_names:
            wins = draws = losses = 0
            for b in self.candidate_names:
                if a == b:
                    continue
                n_ab = self.pairwise_matrix[(a, b)]
                n_ba = self.pairwise_matrix[(b, a)]
                if n_ab > n_ba:
                    scores[a] += 1
                    wins += 1
                elif n_ab < n_ba:
                    scores[a] -= 1
                    losses += 1
                else:
                    draws += 1
            stats[a] = (wins, draws, losses)

        max_score = max(scores.values())
        winners = [name for name, score in scores.items() if score == max_score]
        return winners, scores, stats

    def simpson(self) -> Tuple[List[str], Dict[str, int], Dict[str, str]]:
        """
        Правило Симпсона (минимакс):
        оценка варианта равна min N(a, x) по всем x != a.
        Побеждает вариант с наибольшим минимумом.
        """
        scores: Dict[str, int] = {}
        worst_opponent: Dict[str, str] = {}

        for a in self.candidate_names:
            opponents = [b for b in self.candidate_names if b != a]
            worst_b = min(opponents, key=lambda b: self.pairwise_matrix[(a, b)])
            scores[a] = self.pairwise_matrix[(a, worst_b)]
            worst_opponent[a] = worst_b

        max_min = max(scores.values())
        winners = [name for name, score in scores.items() if score == max_min]
        return winners, scores, worst_opponent

    def borda(self) -> Tuple[List[str], Dict[str, int]]:
        """
        Модель Борда:
        за последнее место начисляется 0 баллов, за первое — (p - 1) баллов,
        где p — количество вариантов.
        """
        p = len(self.candidate_names)
        scores: Dict[str, int] = {name: 0 for name in self.candidate_names}

        for ballot in self.ballots:
            for rank_idx, name in enumerate(ballot.ranking):
                scores[name] += (p - 1) - rank_idx

        max_score = max(scores.values())
        winners = [name for name, score in scores.items() if score == max_score]
        return winners, scores

    def build_imperative_report(self) -> str:
        """
        Формирует подробный аналитический отчёт в императивном виде:
        с объяснением причины выбора победителя по каждой из моделей.
        """
        total_voters = len(self.ballots)
        p = len(self.candidate_names)
        lines: List[str] = [
            "ЛОГИЧЕСКИЙ АНАЛИЗ ВЫБОРА СОВМЕСТНОГО МЕСТА ОТДЫХА",
            "=" * 68,
            f"Участников голосования: {total_voters} | Вариантов отдыха: {p}",
            "",
        ]

        # 1. Относительное большинство
        plur_winners, plur_counts = self.plurality()
        plur_str = ", ".join(plur_winners)
        lines.append("1. МОДЕЛЬ ОТНОСИТЕЛЬНОГО БОЛЬШИНСТВА")
        lines.append("-" * 68)
        if len(plur_winners) == 1:
            w = plur_winners[0]
            lines.append(f"ПОБЕДИТЕЛЬ: {w}")
            lines.append(
                f"ВЫВОД: Вариант «{w}» выбран, так как получил наибольшее число "
                f"первых мест ({plur_counts[w]} из {total_voters}). "
                f"Метод не учитывает 2-е и последующие места в предпочтениях участников."
            )
        else:
            lines.append(f"НИЧЬЯ: {plur_str}")
            lines.append(
                f"ВЫВОД: Несколько вариантов разделили лидерство, набрав по "
                f"{plur_counts[plur_winners[0]]} первых мест."
            )
        sorted_plur = sorted(plur_counts.items(), key=lambda x: x[1], reverse=True)
        lines.append(
            "Распределение 1-х мест: "
            + "; ".join(f"{name}: {cnt}" for name, cnt in sorted_plur)
        )
        lines.append("")

        # 2. Модель Кондорсе
        cond_winner, cond_details = self.condorcet_winner()
        cop_winners, cop_scores, cop_stats = self.copeland()
        simp_winners, simp_scores, simp_worst = self.simpson()

        lines.append("2. АНАЛИЗ ПО МОДЕЛИ КОНДОРСЕ")
        lines.append("-" * 68)

        # 2a. Явный победитель
        if cond_winner is not None:
            duels = [
                f"против «{b}» ({self.pairwise_matrix[(cond_winner, b)]}:"
                f"{self.pairwise_matrix[(b, cond_winner)]})"
                for b in self.candidate_names
                if b != cond_winner
            ]
            lines.append(f"• Явный победитель Кондорсе: {cond_winner}")
            lines.append(
                f"  ЛОГИКА: Вариант «{cond_winner}» признан абсолютным лидером, так как "
                f"в прямом попарном сравнении обыграл каждого конкурента: "
                + ", ".join(duels)
                + "."
            )
        else:
            lines.append("• Явный победитель Кондорсе: НЕ СУЩЕСТВУЕТ (парадокс Кондорсе)")
            lines.append(
                "  ЛОГИКА: Ни один вариант не смог победить всех остальных в дуэлях 1-на-1:"
            )
            for name in self.candidate_names:
                reasons = "; ".join(cond_details[name])
                lines.append(f"    - «{name}»: {reasons}.")
            lines.append(
                "  Поэтому для определения победителя необходимо применить правила Копленда и Симпсона."
            )

        # 2b. Правило Копленда
        cop_str = ", ".join(cop_winners)
        lines.append(f"• Правило Копленда: {cop_str}")
        if len(cop_winners) == 1:
            w = cop_winners[0]
            wins, draws, losses = cop_stats[w]
            lines.append(
                f"  ЛОГИКА: Вариант «{w}» выбран за лучший турнирный баланс попарных встреч: "
                f"оценка Копленда = {cop_scores[w]:+d} (побед: {wins}, ничьих: {draws}, поражений: {losses})."
            )
        else:
            lines.append(
                f"  ЛОГИКА: Варианты ({cop_str}) набрали одинаковый максимальный "
                f"турнирный баланс Копленда = {cop_scores[cop_winners[0]]:+d}."
            )
        sorted_cop = sorted(cop_scores.items(), key=lambda x: x[1], reverse=True)
        lines.append(
            "  Оценки Копленда: "
            + "; ".join(f"{name}: {sc:+d}" for name, sc in sorted_cop)
        )

        # 2c. Правило Симпсона
        simp_str = ", ".join(simp_winners)
        lines.append(f"• Правило Симпсона (минимакс): {simp_str}")
        if len(simp_winners) == 1:
            w = simp_winners[0]
            worst_b = simp_worst[w]
            lines.append(
                f"  ЛОГИКА: Вариант «{w}» выбран по критерию минимизации рисков недовольства. "
                f"Даже в самой тяжёлой дуэли (против «{worst_b}») его поддержали "
                f"{simp_scores[w]} из {total_voters} участников — это наибольший минимум среди всех."
            )
        else:
            lines.append(
                f"  ЛОГИКА: Варианты ({simp_str}) имеют одинаковую наивысшую минимальную "
                f"поддержку ({simp_scores[simp_winners[0]]} голосов в худшем сравнении)."
            )
        sorted_simp = sorted(simp_scores.items(), key=lambda x: x[1], reverse=True)
        lines.append(
            "  Оценки Симпсона (min N(a,x)): "
            + "; ".join(f"{name}: {sc}" for name, sc in sorted_simp)
        )
        lines.append("")

        # 3. Модель Борда
        borda_winners, borda_scores = self.borda()
        borda_str = ", ".join(borda_winners)
        lines.append("3. МОДЕЛЬ БОРДА")
        lines.append("-" * 68)
        if len(borda_winners) == 1:
            w = borda_winners[0]
            lines.append(f"ПОБЕДИТЕЛЬ: {w}")
            lines.append(
                f"ВЫВОД: Вариант «{w}» набрал максимальную сумму баллов ({borda_scores[w]}), "
                f"поскольку стабильно занимал высокие позиции у всех участников "
                f"(1-е место = {p - 1} балл(ов), последнее = 0)."
            )
        else:
            lines.append(f"НИЧЬЯ: {borda_str}")
            lines.append(
                f"ВЫВОД: Варианты ({borda_str}) набрали равную максимальную сумму "
                f"баллов ({borda_scores[borda_winners[0]]})."
            )
        sorted_borda = sorted(borda_scores.items(), key=lambda x: x[1], reverse=True)
        lines.append(
            "Баллы Борда: "
            + "; ".join(f"{name}: {sc}" for name, sc in sorted_borda)
        )
        lines.append("")

        # 4. Матрица попарных сравнений для прозрачности расчёта
        lines.append("4. МАТРИЦА ПОПАРНЫХ СРАВНЕНИЙ N(строка > столбец)")
        lines.append("-" * 68)
        col_w = max(12, max(len(n) for n in self.candidate_names) + 2)
        header = " ".ljust(col_w) + "".join(n[:col_w - 1].ljust(col_w) for n in self.candidate_names)
        lines.append(header)
        for row_name in self.candidate_names:
            row_cells = [row_name[:col_w - 1].ljust(col_w)]
            for col_name in self.candidate_names:
                val = "-" if row_name == col_name else str(self.pairwise_matrix[(row_name, col_name)])
                row_cells.append(val.ljust(col_w))
            lines.append("".join(row_cells))

        return "\n".join(lines)