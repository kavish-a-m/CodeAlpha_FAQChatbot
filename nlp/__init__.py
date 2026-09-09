"""
Natural Language Processing (NLP) Package for FAQ Chatbot.
Provides text preprocessing, tokenization, lemmatization, and TF-IDF cosine similarity matching.
"""

from .preprocessor import TextPreprocessor
from .matcher import FAQMatcher

__all__ = ["TextPreprocessor", "FAQMatcher"]
