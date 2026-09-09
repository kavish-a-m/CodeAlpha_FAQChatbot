"""
CodeAlpha AI Internship - Intelligent FAQ Chatbot
Interactive Terminal CLI Client with ANSI Colors & Rich Feedback
Author: Kavish A M
"""

import os
import sys
import time

# Ensure UTF-8 output encoding across Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from nlp.matcher import FAQMatcher

try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False
    class Fore:
        CYAN = GREEN = YELLOW = RED = MAGENTA = BLUE = WHITE = RESET = ""
    class Style:
        BRIGHT = DIM = RESET_ALL = ""


def print_banner():
    """Prints the rich welcoming banner for CLI mode."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}" + "=" * 70)
    print(f"{Fore.CYAN}{Style.BRIGHT}  [AI] CODEALPHA AI INTERNSHIP - INTELLIGENT FAQ CHATBOT (CLI MODE)")
    print(f"{Fore.MAGENTA}  NLP Engine: NLTK Lemmatizer | Sublinear TF-IDF | Cosine Similarity")
    print(f"{Fore.YELLOW}  Author: Kavish A M")
    print(f"{Fore.CYAN}{Style.BRIGHT}" + "=" * 70)
    print(f"{Fore.WHITE}  Commands: {Fore.GREEN}/help {Fore.WHITE}| {Fore.GREEN}/faqs {Fore.WHITE}| {Fore.GREEN}/categories {Fore.WHITE}| {Fore.GREEN}/add {Fore.WHITE}| {Fore.GREEN}/stats {Fore.WHITE}| {Fore.GREEN}/clear {Fore.WHITE}| {Fore.RED}/quit\n")


def confidence_bar(score: float, width: int = 15) -> str:
    """Renders a progress meter for the confidence score."""
    filled = int(round(score * width))
    bar = "#" * filled + "." * (width - filled)
    pct = round(score * 100, 1)
    if score >= 0.45:
        color = Fore.GREEN
    elif score >= 0.30:
        color = Fore.YELLOW
    else:
        color = Fore.RED
    return f"{color}[{bar}] {pct}%{Fore.RESET}"


def display_help():
    """Displays command manual."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}[?] Available CLI Commands:{Style.RESET_ALL}")
    print(f"  {Fore.GREEN}/help        {Fore.WHITE}- Show this help message")
    print(f"  {Fore.GREEN}/faqs        {Fore.WHITE}- List all indexed FAQs in knowledge base")
    print(f"  {Fore.GREEN}/categories  {Fore.WHITE}- List all categories and counts")
    print(f"  {Fore.GREEN}/add         {Fore.WHITE}- Add a new FAQ and retrain model live")
    print(f"  {Fore.GREEN}/stats       {Fore.WHITE}- View current query session analytics")
    print(f"  {Fore.GREEN}/clear       {Fore.WHITE}- Clear terminal screen")
    print(f"  {Fore.RED}/quit        {Fore.WHITE}- Exit the CLI application\n")
    print(f"{Fore.YELLOW}Tip: You can also type 1, 2, or 3 to select suggestions from previous bot answers!\n")


def main():
    matcher = FAQMatcher()
    print_banner()

    session_stats = {
        "queries": 0,
        "exact": 0,
        "partial": 0,
        "intent": 0,
        "fallback": 0,
        "scores": []
    }
    last_suggestions = []

    while True:
        try:
            user_input = input(f"{Fore.CYAN}{Style.BRIGHT}You > {Style.RESET_ALL}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Fore.YELLOW}Exiting FAQ Chatbot. Goodbye!")
            break

        if not user_input:
            continue

        # Command handling
        cmd = user_input.lower()
        if cmd in ["/quit", "/exit", "quit", "exit"]:
            print(f"\n{Fore.YELLOW}Thank you for using CodeAlpha FAQ Chatbot. Have a great day!\n")
            break

        if cmd == "/help":
            display_help()
            continue

        if cmd == "/clear":
            os.system("cls" if os.name == "nt" else "clear")
            print_banner()
            continue

        if cmd == "/categories":
            cats = matcher.get_categories()
            faqs = matcher.get_all_faqs()
            counts = {}
            for f in faqs:
                c = f.get("category", "General")
                counts[c] = counts.get(c, 0) + 1
            print(f"\n{Fore.CYAN}{Style.BRIGHT}[*] Knowledge Base Categories ({len(cats)} total):{Style.RESET_ALL}")
            for c in cats:
                print(f"  {Fore.YELLOW}* {c} {Fore.WHITE}({counts.get(c, 0)} questions)")
            print()
            continue

        if cmd == "/faqs":
            all_faqs = matcher.get_all_faqs()
            print(f"\n{Fore.CYAN}{Style.BRIGHT}[*] Indexed FAQs ({len(all_faqs)} questions):{Style.RESET_ALL}")
            for idx, faq in enumerate(all_faqs, 1):
                print(f"  {Fore.MAGENTA}[{idx:02d}] {Fore.GREEN}[{faq.get('category')}] {Fore.WHITE}{faq.get('question')}")
            print()
            continue

        if cmd == "/stats":
            total = session_stats["queries"]
            scores = session_stats["scores"]
            avg_score = round(sum(scores) / len(scores) * 100, 1) if scores else 0.0
            print(f"\n{Fore.CYAN}{Style.BRIGHT}[*] CLI Session Analytics:{Style.RESET_ALL}")
            print(f"  Total Queries Handled : {Fore.WHITE}{total}")
            print(f"  Exact Matches         : {Fore.GREEN}{session_stats['exact']}")
            print(f"  Partial Matches       : {Fore.YELLOW}{session_stats['partial']}")
            print(f"  Intent Matches        : {Fore.MAGENTA}{session_stats['intent']}")
            print(f"  Fallbacks             : {Fore.RED}{session_stats['fallback']}")
            print(f"  Average Confidence    : {Fore.CYAN}{avg_score}%\n")
            continue

        if cmd == "/add":
            print(f"\n{Fore.CYAN}{Style.BRIGHT}[+] Add New FAQ to Knowledge Base:{Style.RESET_ALL}")
            category = input(f"  {Fore.WHITE}Category (e.g. Account, Orders) [General]: ").strip() or "General"
            question = input(f"  {Fore.WHITE}Primary Question: ").strip()
            if not question:
                print(f"{Fore.RED}Question cannot be empty.")
                continue
            answer = input(f"  {Fore.WHITE}Detailed Answer: ").strip()
            if not answer:
                print(f"{Fore.RED}Answer cannot be empty.")
                continue
            patterns_raw = input(f"  {Fore.WHITE}Alternative Patterns (comma-separated, optional): ").strip()
            patterns = [p.strip() for p in patterns_raw.split(",") if p.strip()]
            keywords_raw = input(f"  {Fore.WHITE}Keywords (comma-separated, optional): ").strip()
            keywords = [k.strip() for k in keywords_raw.split(",") if k.strip()]

            new_faq = matcher.add_faq(category, question, answer, patterns, keywords)
            print(f"{Fore.GREEN}[OK] FAQ added ({new_faq['id']}) and TF-IDF matcher retrained successfully!\n")
            continue

        # Check if user selected numeric suggestion
        if user_input.isdigit() and last_suggestions:
            s_idx = int(user_input) - 1
            if 0 <= s_idx < len(last_suggestions):
                selected_q = last_suggestions[s_idx]["question"]
                print(f"{Fore.CYAN}Selected suggestion: \"{selected_q}\"")
                user_input = selected_q

        # Perform NLP Match
        t0 = time.time()
        result = matcher.match(user_input)
        latency_ms = round((time.time() - t0) * 1000, 2)

        # Update stats
        session_stats["queries"] += 1
        mtype = result.get("type", "fallback")
        conf = result.get("confidence", 0.0)
        session_stats["scores"].append(conf)

        if mtype == "exact_match":
            session_stats["exact"] += 1
        elif mtype == "partial_match":
            session_stats["partial"] += 1
        elif mtype == "intent":
            session_stats["intent"] += 1
        else:
            session_stats["fallback"] += 1

        # Format Bot Output
        print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Bot >{Style.RESET_ALL}")
        
        # Meta info row
        cat_badge = f"{Fore.CYAN}[{result.get('category', 'Chat')}]" if result.get('category') else ""
        if mtype == "intent":
            print(f"  {Fore.MAGENTA}[Intent Match: {result.get('tag')}] | {latency_ms}ms")
        else:
            print(f"  {cat_badge} {confidence_bar(conf)} | {Fore.WHITE}{latency_ms}ms")

        # Clarification if partial
        if result.get("clarification"):
            print(f"  {Fore.YELLOW}[i] {result.get('clarification')}")

        # Answer
        print(f"\n  {Fore.WHITE}{result.get('answer')}\n")

        # Suggestions
        suggestions = result.get("suggestions", [])
        last_suggestions = suggestions
        if suggestions:
            print(f"  {Fore.YELLOW}{Style.BRIGHT}Suggestions (Type 1-{len(suggestions)} to ask):{Style.RESET_ALL}")
            for idx, s in enumerate(suggestions, 1):
                print(f"    {Fore.CYAN}[{idx}] {Fore.WHITE}{s.get('question')} {Fore.MAGENTA}({s.get('category', '')})")
            print()


if __name__ == "__main__":
    main()
