from rich.console import Console
from engine import Question , Match , ROUNDS , TIME_LIMITE ,RoundResult
import time

questions :list[tuple[str, list[str], str]] =[
    Question("The best CMS in the world?", ["A:wordPress", "B: joomla", "C: Drupal","D: Squarespace"],"A"),
    Question("what is the most popular CMS?",["A: wordpress","B: joomla","C: Drupal","D: Squarespa"],"A"),
    Question("What CMS is known for its user-friendly interface?",["A: Wordpress","B: Joomla","C: Drupal","D: Squarespa"],"D")
]
console=Console()

name1 : str = input("نام بازیکن 1").strip()
name2 : str = input("نام بازیکن 2").strip()

match =Match(name1 , name2, questions)

def hand_over(player):
    """"""
    console.clear()
    console.print(f"\n[bold magenta]نوبت {player} است.[/bold magenta]")
    console.print("بازیکن قبلی لطفا نگاه نکند")
    input("\nوقتی اماده بودی Enter را بزن")

def ask(player , question,round_no):
    console.clear()
    console.print(f"[bold cyan] راند {round_no} از {ROUNDS} [/bold cyan]")
    console.print(f"\n[bold yellow] نوبت {player} [/bold yellow] _ {TIME_LIMITE}")
    Console.print(f"\n{question.text}")
    for letter , option in zip("ABCD", question.options):
        console.print(f"[bold]{letter}[/bold] {option}")

    start:float = time.time()
    choice: str=input("\n javab(A_D):")
    elapsed: float=time.time()-start
    return choice,elapsed


def show_round_result(match,results,question):
    """نتیجه راند + تابلوی امتیاز"""
    console.clear()
    console.print(f"[bold] نتیجه ی راند {match.round} [/bold]")
    console.print(f"\n جواب درست :[bold green]{question.correct} {question.correct_text}[bold green]")    
    for player in match.players:
        result=result[player]
        choice,elapsed=match.answer_of(player)

        console.print(
            f"{player}: {choice.strip().upper()} {result.status}"
            f"({elapsed:.if}ثانیه)  [bold]+{result.points}[/bold]"
        )


while not match.is_over():
    question: Question = match.start_round()

    for index, player in enumerate(match.players):
        if index == 1:
            hand_over(player)
        choice, elapsed =ask (player,question,match.round)
        match.submit(player, choice , elapsed)


    resultsm =match.resolve_round()
    show_round_result(match,results,question)

show_final(match)