
import fitz


def extract_pdf_pages(file_bytes):

    document = fitz.open(
        stream=file_bytes,
        filetype="pdf"
    )

    pages = []

    try:

        for page_number, page in enumerate(document, start=1):

            text = page.get_text("text")

            if text.strip():

                pages.append({
                    "page": page_number,
                    "text": text
                })

    finally:
        document.close()

    return pages


def extract_pdf_text(file_bytes):

    pages = extract_pdf_pages(file_bytes)

    return "\n\n".join([
        f"Page {page['page']}:\n{page['text']}"
        for page in pages
    ])

