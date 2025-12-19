import PyPDF2
import fitz  # PyMuPDF
from pdfminer.high_level import extract_text as pdfminer_extract
import logging

logger = logging.getLogger(__name__)

def extract_text_from_pdf(pdf_path):
    """
    Extract text from PDF using multiple methods for robustness
    """
    text = ""
    
    # Try PyMuPDF first (fastest and most reliable)
    try:
        doc = fitz.open(pdf_path)
        for page in doc:
            text += page.get_text()
        doc.close()
        if text.strip():
            logger.info("Extracted text using PyMuPDF")
            return text.strip()
    except Exception as e:
        logger.warning(f"PyMuPDF extraction failed: {e}")
    
    # Try PyPDF2
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
        if text.strip():
            logger.info("Extracted text using PyPDF2")
            return text.strip()
    except Exception as e:
        logger.warning(f"PyPDF2 extraction failed: {e}")
    
    # Try pdfminer as last resort
    try:
        text = pdfminer_extract(pdf_path)
        if text.strip():
            logger.info("Extracted text using pdfminer")
            return text.strip()
    except Exception as e:
        logger.error(f"All PDF extraction methods failed: {e}")
    
    return text.strip() if text else "Unable to extract text from PDF"