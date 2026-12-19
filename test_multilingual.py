from app.rag_engine import answer_question

questions = {
    "English": "What are the rights of tenants?",
    "Telugu": "అద్దెదారుల హక్కులు ఏమిటి?",
    "Hindi": "किरायेदारों के अधिकार क्या हैं?"
}

for language, question in questions.items():

    print("\n" + "=" * 50)
    print("LANGUAGE:", language)
    print("QUESTION:", question)

    result = answer_question(
        question,
        language=language
    )

    print("\nANSWER:")
    print(result["answer"])

    print("\nSOURCES:")

    for source in result["sources"]:
        print("File:", source["source_file"])
        print("Section:", source["section"])
        print("Preview:", source["preview"][:200])