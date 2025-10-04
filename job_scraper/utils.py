# utils.py
# Utility functions for the scraper

import logging
import re

logger = logging.getLogger(__name__)

def clean_text(text):
    """
    Clean and normalize text by stripping whitespace and replacing multiple spaces/newlines.
    """
    if not text:
        return ""
    # Remove extra whitespace and normalize
    text = re.sub(r'\s+', ' ', text.strip())
    return text

def parse_requirements(description):
    """
    Enhanced parsing for requirements sections using regex for better accuracy.
    Detects common iCIMS section headers.
    """
    if not description:
        return {"must_have": [], "good_to_have": [], "preferred": []}
    
    # Regex patterns for sections (case-insensitive, flexible)
    patterns = {
        "must_have": r'(must\s+have|required|essential|qualifications)',
        "good_to_have": r'(good\s+to\s+have|nice\s+to\s+have|preferred\s+skills?|desirable)',
        "preferred": r'(preferred|advantageous|bonus)'
    }
    
    lines = [line.strip() for line in description.split('\n') if line.strip()]
    requirements = {key: [] for key in patterns}
    current_section = None
    
    for line in lines:
        lower_line = line.lower()
        matched = False
        for section, pattern in patterns.items():
            if re.search(pattern, lower_line, re.IGNORECASE):
                current_section = section
                matched = True
                break
        if matched and current_section:
            continue  # Skip header line
        
        if current_section and line:
            requirements[current_section].append(clean_text(line))
    
    return requirements