import logging
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox

from engine import Match, Question, ROUNDS, TIME_LIMIT
from storage import QuestionBank, ScoreBoard


logging.basicConfig(
    filename="myapp.log",
    level=logging.INFO,
    format="%(asctime)s -%(levelname)s - %(message)s",
)
logger = logging.getLogger("Game App")


class QuizBattleApp:
    BG = "#121212"
    PANEL = "#1E1E1E"
    PANEL_2 = "#252525"
    BORDER = "#383838"
    PRIMARY = "#7C5CFC"
    PRIMARY_HOVER = "#9276FF"
    CYAN = "#5CC8FF"
    TEXT = "#F5F5F5"
    MUTED = "#AAAAAA"
    GREEN = "#45D483"
    RED = "#FF5C6C"
    YELLOW = "#FFD166"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.bank = QuestionBank()
        self.board = ScoreBoard()
        self.match: Match | None = None
        self.question: Question | None = None
        self.results = {}
        self.player_index = 0
        self.started_at = 0.0
        self.timer_job = None

        self.root.title("Quiz Battle")
        self.root.geometry("900x650")
        self.root.minsize(760, 580)
        self.root.configure(bg=self.BG)

        self.container = tk.Frame(self.root, bg=self.BG)
        self.container.pack(fill="both", expand=True)
        self.setup_screen()

    def font(self, size: int, weight: str = "normal") -> tkfont.Font:
        return tkfont.Font(
            root=self.root,
            family="Segoe UI",
            size=size,
            weight=weight,
        )

    def clear_screen(self) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        for widget in self.container.winfo_children():
            widget.destroy()

    def make_title(self, parent, text: str, size: int = 28, color: str | None = None) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            font=self.font(size, "bold"),
            fg=color or self.TEXT,
            bg=parent["bg"],
        )

    def make_card(self, parent) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=self.PANEL,
            bd=1,
            relief="solid",
            highlightthickness=1,
            highlightbackground=self.BORDER,
        )
        card.pack(fill="both", expand=True, padx=40, pady=35)
        return card

    def setup_screen(self) -> None:
        self.clear_screen()
        card = self.make_card(self.container)
        inner = tk.Frame(card, bg=self.PANEL)
        inner.place(relx=0.5, rely=0.5, anchor="center")

        self.make_title(inner, "Quiz Battle", 34, self.CYAN).pack(pady=(0, 8))
        tk.Label(
            inner,
            text=f"بانک سؤال: {self.bank.count()} سؤال",
            font=self.font(11),
            fg=self.MUTED,
            bg=self.PANEL,
        ).pack(pady=(0, 24))

        names = tk.Frame(inner, bg=self.PANEL)
        names.pack()
        for label_text, var_name in (
            ("نام بازیکن اول", "player1"),
            ("نام بازیکن دوم", "player2"),
        ):
            block = tk.Frame(names, bg=self.PANEL)
            block.pack(side="left", padx=12)
            tk.Label(
                block,
                text=label_text,
                fg=self.TEXT,
                bg=self.PANEL,
            ).pack(anchor="e", pady=(0, 6))
            var = tk.StringVar()
            setattr(self, var_name, var)
            entry = tk.Entry(
                block,
                textvariable=var,
                width=22,
                font=self.font(12),
                justify="right",
                bg=self.PANEL_2,
                fg=self.TEXT,
                insertbackground=self.TEXT,
                relief="flat",
                bd=8,
                highlightthickness=1,
                highlightbackground=self.BORDER,
                highlightcolor=self.PRIMARY,
            )
            entry.pack(ipady=8)

        tk.Button(
            inner,
            text="شروع مسابقه",
            command=self.start_match,
            font=self.font(12, "bold"),
            fg="white",
            bg=self.PRIMARY,
            activebackground=self.PRIMARY_HOVER,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            bd=0,
            padx=34,
            pady=12,
        ).pack(pady=(28, 20))

        leaderboard = tk.LabelFrame(
            inner,
            text=" رده‌بندی برترین بازیکنان ",
            fg=self.YELLOW,
            bg=self.PANEL,
            bd=1,
            relief="solid",
            labelanchor="n",
            padx=18,
            pady=10,
        )
        leaderboard.pack(fill="x")
        self.populate_leaderboard(leaderboard)

    def populate_leaderboard(self, parent: tk.Widget) -> None:
        if self.board.is_empty():
            tk.Label(
                parent,
                text="هنوز هیچ مسابقه‌ای ثبت نشده.",
                fg=self.MUTED,
                bg=self.PANEL,
            ).pack(pady=8)
            return

        for rank, (name, stat) in enumerate(self.board.top(5), start=1):
            tk.Label(
                parent,
                text=f"{rank}.  {name}  —  {stat['wins']} برد، {stat['points']} امتیاز",
                fg=self.TEXT,
                bg=self.PANEL,
                font=self.font(10),
                pady=2,
            ).pack(anchor="e")

    def start_match(self) -> None:
        name1 = self.player1.get().strip()
        name2 = self.player2.get().strip()
        if not name1 or not name2:
            messagebox.showwarning("نام بازیکن", "لطفاً نام هر دو بازیکن را وارد کنید.")
            return
        if name1 == name2:
            messagebox.showwarning("نام تکراری", "نام دو بازیکن نباید یکسان باشد.")
            return

        try:
            self.match = Match(name1, name2, self.bank.pick(ROUNDS))
        except (ValueError, KeyError) as exc:
            messagebox.showerror("خطا", str(exc))
            return

        logger.info("match started: %s vs %s", name1, name2)
        self.start_round()

    def start_round(self) -> None:
        if self.match is None:
            return
        self.question = self.match.start_round()
        self.player_index = 0
        self.ask_player()

    def ask_player(self) -> None:
        if self.match is None or self.question is None:
            return
        if self.player_index == 1:
            self.show_hand_over(self.match.players[1])
        else:
            self.show_question(self.match.players[0])

    def show_hand_over(self, player: str) -> None:
        self.clear_screen()
        card = self.make_card(self.container)
        panel = tk.Frame(card, bg=self.PANEL)
        panel.place(relx=0.5, rely=0.5, anchor="center")

        self.make_title(panel, "تعویض نوبت", 28, self.YELLOW).pack(pady=(0, 16))
        tk.Label(
            panel,
            text=f"{player}، گوشی به تو رسیده.",
            font=self.font(16),
            fg=self.TEXT,
            bg=self.PANEL,
        ).pack(pady=(0, 8))
        tk.Label(
            panel,
            text="پاسخ بازیکن قبلی را ببینید و فقط بعد از آماده شدن ادامه دهید.",
            fg=self.MUTED,
            bg=self.PANEL,
        ).pack(pady=(0, 24))
        tk.Button(
            panel,
            text="من آماده‌ام",
            command=lambda: self.show_question(player),
            font=self.font(12, "bold"),
            fg="white",
            bg=self.PRIMARY,
            activebackground=self.PRIMARY_HOVER,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=30,
            pady=10,
        ).pack()

    def show_question(self, player: str) -> None:
        self.clear_screen()
        if self.match is None or self.question is None:
            return

        top = tk.Frame(self.container, bg=self.BG)
        top.pack(fill="x", padx=40, pady=(24, 8))
        tk.Label(
            top,
            text=f"راند {self.match.round} از {ROUNDS}",
            fg=self.CYAN,
            bg=self.BG,
            font=self.font(12, "bold"),
        ).pack(side="left")
        self.timer_label = tk.Label(
            top,
            text=f"{TIME_LIMIT} ثانیه",
            fg=self.YELLOW,
            bg=self.BG,
            font=self.font(14, "bold"),
        )
        self.timer_label.pack(side="right")

        card = tk.Frame(
            self.container,
            bg=self.PANEL,
            highlightthickness=1,
            highlightbackground=self.BORDER,
        )
        card.pack(fill="both", expand=True, padx=40, pady=(8, 32))

        tk.Label(
            card,
            text=f"نوبت {player}",
            fg=self.YELLOW,
            bg=self.PANEL,
            font=self.font(13, "bold"),
        ).pack(pady=(28, 10))
        tk.Label(
            card,
            text=self.question.text,
            fg=self.TEXT,
            bg=self.PANEL,
            font=self.font(20, "bold"),
            wraplength=760,
            justify="center",
        ).pack(pady=(8, 24))

        options = tk.Frame(card, bg=self.PANEL)
        options.pack(pady=10)
        for letter, option in zip("ABCD", self.question.options):
            tk.Button(
                options,
                text=f"{letter}.  {option}",
                command=lambda choice=letter: self.submit_answer(player, choice),
                font=self.font(13),
                fg=self.TEXT,
                bg=self.PANEL_2,
                activebackground=self.PRIMARY,
                activeforeground="white",
                relief="flat",
                cursor="hand2",
                width=28,
                pady=14,
                bd=0,
            ).pack(pady=7)

        self.started_at = time.monotonic()
        self.update_timer(player)

    def update_timer(self, player: str) -> None:
        elapsed = time.monotonic() - self.started_at
        remaining = max(0, TIME_LIMIT - elapsed)
        self.timer_label.configure(text=f"{remaining:.1f} ثانیه")
        if remaining <= 0:
            self.submit_answer(player, "", elapsed)
            return
        self.timer_job = self.root.after(100, lambda: self.update_timer(player))

    def submit_answer(self, player: str, choice: str) -> None:
        if self.match is None:
            return
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        elapsed = time.monotonic() - self.started_at
        if elapsed > TIME_LIMIT:
            elapsed = TIME_LIMIT + 0.001
        self.match.submit(player, choice, elapsed)
        self.player_index += 1

        if self.player_index < len(self.match.players):
            self.ask_player()
        else:
            self.results = self.match.resolve_round()
            self.show_round_result()

    def show_round_result(self) -> None:
        self.clear_screen()
        if self.match is None or self.question is None:
            return

        card = self.make_card(self.container)
        header = tk.Frame(card, bg=self.PANEL)
        header.pack(pady=(18, 12))
        self.make_title(header, f"نتیجه راند {self.match.round}", 24, self.CYAN).pack()
        tk.Label(
            header,
            text=f"پاسخ درست: {self.question.correct}. {self.question.correct_text()}",
            fg=self.GREEN,
            bg=self.PANEL,
            font=self.font(13, "bold"),
        ).pack(pady=(8, 0))

        scores = tk.Frame(card, bg=self.PANEL)
        scores.pack(fill="x", padx=60, pady=16)
        for player in self.match.players:
            result = self.results[player]
            choice, elapsed = self.match.answer_of(player)
            if result.status == "correct":
                status = "درست"
                status_color = self.GREEN
            elif result.status == "too_late":
                status = "دیر شد"
                status_color = self.RED
            else:
                status = "غلط"
                status_color = self.RED

            row = tk.Frame(
                scores,
                bg=self.PANEL_2,
                highlightthickness=1,
                highlightbackground=self.BORDER,
            )
            row.pack(fill="x", pady=7)
            tk.Label(
                row,
                text=player,
                fg=self.TEXT,
                bg=self.PANEL_2,
                font=self.font(13, "bold"),
                width=18,
            ).pack(side="left", padx=12, pady=12)
            tk.Label(
                row,
                text=f"{choice or '—'}  |  {status}",
                fg=status_color,
                bg=self.PANEL_2,
                font=self.font(12, "bold"),
            ).pack(side="left", padx=10)
            tk.Label(
                row,
                text=f"{elapsed:.1f} ثانیه",
                fg=self.MUTED,
                bg=self.PANEL_2,
            ).pack(side="left", padx=10)
            tk.Label(
                row,
                text=f"+{result.points}",
                fg=self.YELLOW,
                bg=self.PANEL_2,
                font=self.font(12, "bold"),
            ).pack(side="right", padx=16)

        total = tk.Frame(card, bg=self.PANEL)
        total.pack(pady=14)
        for player in self.match.players:
            tk.Label(
                total,
                text=f"{player}: {self.match.score_of(player)}",
                fg=self.TEXT,
                bg=self.PANEL,
                font=self.font(13, "bold"),
                padx=24,
            ).pack(side="left")

        tk.Button(
            card,
            text="راند بعدی" if self.match.round < ROUNDS else "مشاهده نتیجه نهایی",
            command=self.next_round,
            font=self.font(12, "bold"),
            fg="white",
            bg=self.PRIMARY,
            activebackground=self.PRIMARY_HOVER,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=30,
            pady=10,
        ).pack(pady=(8, 18))

    def next_round(self) -> None:
        if self.match is None:
            return
        if self.match.is_over():
            self.show_final()
        else:
            self.start_round()

    def show_final(self) -> None:
        self.clear_screen()
        if self.match is None:
            return

        winner = self.match.winner()
        self.board.record(
            winner,
            self.match.players[0],
            self.match.score_of(self.match.players[0]),
            self.match.players[1],
            self.match.score_of(self.match.players[1]),
        )

        card = self.make_card(self.container)
        panel = tk.Frame(card, bg=self.PANEL)
        panel.place(relx=0.5, rely=0.5, anchor="center")
        self.make_title(panel, "پایان مسابقه", 30, self.CYAN).pack(pady=(0, 18))

        if winner is None:
            result_text = "مساوی شد!"
            result_color = self.YELLOW
        else:
            result_text = f"برنده: {winner}"
            result_color = self.GREEN
        tk.Label(
            panel,
            text=result_text,
            fg=result_color,
            bg=self.PANEL,
            font=self.font(22, "bold"),
        ).pack(pady=(0, 18))

        for player in self.match.players:
            tk.Label(
                panel,
                text=f"{player}: {self.match.score_of(player)} امتیاز",
                fg=self.TEXT,
                bg=self.PANEL,
                font=self.font(14),
                pady=4,
            ).pack()

        buttons = tk.Frame(panel, bg=self.PANEL)
        buttons.pack(pady=(24, 0))
        tk.Button(
            buttons,
            text="بازی دوباره",
            command=self.setup_screen,
            font=self.font(12, "bold"),
            fg="white",
            bg=self.PRIMARY,
            activebackground=self.PRIMARY_HOVER,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=24,
            pady=10,
        ).pack(side="left", padx=8)
        tk.Button(
            buttons,
            text="خروج",
            command=self.root.destroy,
            font=self.font(12, "bold"),
            fg=self.TEXT,
            bg=self.PANEL_2,
            activebackground=self.BORDER,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=24,
            pady=10,
        ).pack(side="left", padx=8)


def main() -> None:
    root = tk.Tk()
    QuizBattleApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
