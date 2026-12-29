"""Prints the best FAQ similarity score for test questions, to help choose THRESHOLD in app/rag.py.

Run: python -m scripts.check_threshold      (uses no Groq quota)
"""
from app.rag import THRESHOLD, search_faq

# (question, id of the FAQ entry that answers it)
IN_FAQ = [
    ("Can I pay by UPI?", "payment"),
    ("Payment kaise karna hai?", "payment"),
    ("पैसे कैसे देने हैं?", "payment"),
    ("What is the visit charge?", "visit-charge"),
    ("Visit ka charge kitna hai?", "visit-charge"),
    ("Do you give a warranty?", "warranty"),
    ("क्या वारंटी मिलती है?", "warranty"),
    ("Kitna time lagega?", "duration"),
    ("Are you open on Sunday?", "hours"),
    ("Do you repair televisions?", "appliances"),
    ("How do I know the technician is real?", "identity"),
    ("Will you charge me if I cancel?", "late-cancel"),
]
NOT_IN_FAQ = [
    "How much will the repair cost?",
    "Repair ka kitna kharcha aayega?",
    "Which gas does my fridge use?",
    "Who won the cricket match?",
    "Can you recommend a good restaurant?",
    "Do you sell second-hand fridges?",
    "क्या आप मुझे लोन दे सकते हैं?",
    "What is the technician's name?",
]

if __name__ == "__main__":
    print(f"Current threshold: {THRESHOLD}\n\nAnswer IS in the FAQ")
    for question, expected in IN_FAQ:
        results = search_faq(question)
        found = "found" if expected in [document.id for document, _ in results] else "NOT IN TOP 3"
        print(f"  {results[0][1]:.2f}  {question}  -> {results[0][0].id} ({expected}: {found})")
    print("\nAnswer is NOT in the FAQ")
    for question in NOT_IN_FAQ:
        document, score = search_faq(question)[0]
        print(f"  {score:.2f}  {question}  -> {document.id}")
