
from app.rag_engine import answer_question

print("Testing Tenancy Rights Advisor...")

# Test 1: English
print("\n========== ENGLISH TEST ==========")

result = answer_question(
    "What are the rights of tenants?",
    "English"
)

print("\nAnswer:")
print(result["answer"])

print("\nSources:")
for source in result["sources"]:
    print(source["source_file"])
    print("Section:", source["section"])


# Test 2: Telugu
print("\n========== TELUGU TEST ==========")

result_telugu = answer_question(
    "What are the rights of tenants?",
    "Telugu"
)

print("\nAnswer:")
print(result_telugu["answer"])

print("\n========== TEST COMPLETED ==========")
