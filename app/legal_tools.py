
from app.rag_engine import answer_question


def compare_rights():
    questions = {
        "Tenant Rights": (
            "What are the rights and protections of tenants "
            "under the Model Tenancy Act, 2021?"
        ),
        "Landlord Rights": (
            "What are the rights and protections of landlords "
            "under the Model Tenancy Act, 2021?"
        ),
        "Tenant Responsibilities": (
            "What are the responsibilities of tenants?"
        ),
        "Landlord Responsibilities": (
            "What are the responsibilities of landlords?"
        )
    }

    results = {}

    for title, question in questions.items():
        result = answer_question(question)
        results[title] = result

    return results


def explain_legal_topic(topic, language="English"):
    question = (
        f"Explain {topic} under the Model Tenancy Act, 2021. "
        f"Use simple language. Respond in {language}."
    )

    return answer_question(question)
