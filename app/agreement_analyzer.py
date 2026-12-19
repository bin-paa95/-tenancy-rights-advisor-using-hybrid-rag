
import os
import pymupdf

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()


# ==========================================================
# 1. SUPPORTED LANGUAGES
# ==========================================================

SUPPORTED_LANGUAGES = {
    "English": {
        "instruction": """
        Write the entire report in simple, professional English.
        Use clear headings and short bullet points.
        """
    },

    "Telugu": {
        "instruction": """
        Write the entire report in natural, easy-to-understand Telugu.
        Use proper Telugu grammar and vocabulary.
        Do not simply transliterate English sentences into Telugu.
        Keep important legal terms in English inside brackets
        where useful.
        Explain difficult legal terms in simple Telugu.
        """
    },

    "Hindi": {
        "instruction": """
        Write the entire report in natural, easy-to-understand Hindi.
        Use proper Hindi grammar and vocabulary.
        Do not simply transliterate English sentences into Hindi.
        Keep important legal terms in English inside brackets
        where useful.
        Explain difficult legal terms in simple Hindi.
        """
    }
}


# ==========================================================
# 2. EXTRACT PDF TEXT
# ==========================================================

def extract_pdf_text(pdf_file):

    try:

        pdf_file.seek(0)

        pdf_bytes = pdf_file.getvalue()

        if not pdf_bytes:
            raise ValueError("The uploaded PDF is empty.")

        doc = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

    except Exception as exc:

        raise ValueError(
            f"Unable to read the uploaded PDF: {exc}"
        ) from exc

    page_texts = []

    try:

        for page_number, page in enumerate(doc, start=1):

            page_content = page.get_text("text").strip()

            if page_content:

                page_texts.append(
                    f"\n[PAGE {page_number}]\n"
                    f"{page_content}"
                )

    finally:

        doc.close()

    extracted_text = "\n".join(page_texts).strip()

    if not extracted_text:

        raise ValueError(
            "No readable text was found in this PDF. "
            "It may be a scanned document. OCR is required "
            "to process image-based PDFs."
        )

    return extracted_text


# ==========================================================
# 3. INITIALIZE GEMINI
# ==========================================================

def get_gemini_model():

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )

    if not api_key:

        raise ValueError(
            "Gemini API key is missing. "
            "Add GEMINI_API_KEY to your .env file "
            "or Streamlit Cloud secrets."
        )

    os.environ["GOOGLE_API_KEY"] = api_key

    try:

        llm = init_chat_model(
            "google_genai:gemini-3.5-flash-lite",
            temperature=0.2
        )

        return llm

    except Exception as exc:

        raise RuntimeError(
            f"Unable to initialize Gemini: {exc}"
        ) from exc


# ==========================================================
# 4. BUILD MULTILINGUAL ANALYSIS PROMPT
# ==========================================================

def build_analysis_prompt(extracted_text, language):

    language_config = SUPPORTED_LANGUAGES.get(
        language,
        SUPPORTED_LANGUAGES["English"]
    )

    language_instruction = language_config["instruction"]

    prompt = f"""
You are an intelligent Indian Rental Agreement
Analysis Assistant.

Your task is to carefully analyze the uploaded
rental agreement and explain it to ordinary people.

The report must be SHORT, CLEAR, ACCURATE
and EASY TO UNDERSTAND.

==================================================
LANGUAGE REQUIREMENT
==================================================

{language_instruction}

IMPORTANT:

- Every heading must be in the selected language.
- Every explanation must be in the selected language.
- Every recommendation must be in the selected language.
- Do not mix English paragraphs into Telugu or Hindi reports.
- English may be used for necessary legal terms in brackets.
- Keep names, addresses, dates and monetary values accurate.

==================================================
ANALYSIS RULES
==================================================

1. Analyze only the uploaded agreement.
2. Never invent names, dates, amounts or clauses.
3. If information is missing, clearly state that it is
   not mentioned in the agreement.
4. Use short bullet points instead of long paragraphs.
5. Avoid unnecessary legal terminology.
6. Explain legal terminology in simple language.
7. Identify potentially risky or unclear clauses.
8. Explain why each identified clause needs clarification.
9. Do not automatically declare a clause illegal.
10. Do not confuse missing information with an illegal clause.
11. Mention clause numbers and page numbers when identifiable.
12. Do not invent clause numbers or page references.
13. Distinguish what the agreement says from what the law requires.
14. Do not assume that the Model Tenancy Act, 2021 applies
    automatically in every Indian state.
15. Do not claim to have verified the latest state laws
    unless you have actually checked an authoritative source.
16. Keep the complete report concise.

==================================================
REQUIRED REPORT STRUCTURE
==================================================

# RENTAL AGREEMENT ANALYSIS

## 1. AGREEMENT OVERVIEW

Provide a compact table:

| Detail | Information |
| Property Address | |
| Landlord Name | |
| Tenant Name | |
| Agreement Start Date | |
| Agreement End Date | |
| Monthly Rent | |
| Security Deposit | |
| Notice Period | |

If a detail is unavailable, write "Not mentioned"
in the selected language.

## 2. IMPORTANT AGREEMENT TERMS

Explain the following where available:

- Monthly rent and payment date.
- Security deposit and refund conditions.
- Rent increase conditions.
- Maintenance and repair responsibilities.
- Electricity and water charges.
- Renewal conditions.
- Property usage restrictions.

Use short bullet points.

## 3. TENANT RESPONSIBILITIES

List up to five important responsibilities
mentioned in the agreement.

## 4. LANDLORD RESPONSIBILITIES

List up to five important responsibilities
mentioned in the agreement.

## 5. RISKY OR UNCLEAR CLAUSES

For every actual concern, use:

**Clause:** Actual clause number or description.

**Concern:** Short explanation of the possible issue.

**Suggested clarification:** What should be clarified.

Only identify concerns supported by the agreement.

If none are identified, state that no significant
unclear clauses were identified in the reviewed text.

## 6. MISSING INFORMATION

List important details that are absent or incomplete.

Examples:

- Deposit refund timeline.
- Property inventory.
- Maintenance responsibilities.
- Notice period.

Only list details that are genuinely missing.

## 7. RECOMMENDED ACTIONS

Provide three to five practical recommendations.

Keep them short, specific and relevant
to this particular agreement.

## 8. OVERALL ASSESSMENT

Choose one:

- Low apparent concern.
- Some clauses need clarification.
- Several significant concerns.

Explain the assessment in no more than
two or three short sentences.

This is an initial document review,
not a legal enforceability decision.

==================================================
FINAL OUTPUT REQUIREMENTS
==================================================

- Use all eight sections.
- Use short paragraphs and bullet points.
- Do not write a lengthy introduction.
- Avoid repeating the same information.
- Keep the report easy to read.
- Do not provide generic explanations unrelated
  to the uploaded agreement.
- Maintain the selected language throughout.

==================================================
RENTAL AGREEMENT DOCUMENT
==================================================

{extracted_text}

==================================================
END OF DOCUMENT
==================================================
"""

    return prompt


# ==========================================================
# 5. EXTRACT GEMINI RESPONSE
# ==========================================================

def extract_response_text(response):

    result = response.content

    if isinstance(result, str):

        return result.strip()

    if isinstance(result, list):

        text_parts = []

        for item in result:

            if isinstance(item, dict):

                if item.get("type") == "text":

                    text_parts.append(
                        item.get("text", "")
                    )

            elif isinstance(item, str):

                text_parts.append(item)

        return "\n".join(text_parts).strip()

    return str(result).strip()


# ==========================================================
# 6. MAIN AGREEMENT ANALYZER
# ==========================================================

def analyze_agreement(pdf_file, language="English"):
    """
    Analyze an uploaded rental agreement using Gemini.

    Supported languages:
        English
        Telugu
        Hindi

    Returns:
        Structured Markdown agreement analysis.
    """

    # Validate language

    if language not in SUPPORTED_LANGUAGES:

        language = "English"

    # Extract document text

    extracted_text = extract_pdf_text(pdf_file)

    # Limit text to avoid excessively large prompts

    extracted_text = extracted_text[:25000]

    # Initialize Gemini

    llm = get_gemini_model()

    # Build multilingual prompt

    prompt = build_analysis_prompt(
        extracted_text=extracted_text,
        language=language
    )

    # Generate report

    try:

        response = llm.invoke(prompt)

        analysis_text = extract_response_text(response)

        if not analysis_text:

            raise ValueError(
                "Gemini returned an empty analysis."
            )

        return analysis_text

    except Exception as exc:

        raise RuntimeError(
            f"Agreement analysis failed: {exc}"
        ) from exc
