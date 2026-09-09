"""
NLP Text Preprocessing Module.
Handles tokenization, cleaning, lemmatization, and customized stopword filtering for FAQ questions.
"""

import re
import string
import nltk
from nltk.stem import WordNetLemmatizer
from nltk.corpus import stopwords

# Check and load NLTK resources safely without blocking
def ensure_nltk_resources():
    packages = ["tokenizers/punkt", "tokenizers/punkt_tab", "corpora/wordnet", "corpora/stopwords"]
    for pkg in packages:
        try:
            nltk.data.find(pkg)
        except LookupError:
            try:
                pkg_name = pkg.split("/")[-1]
                nltk.download(pkg_name, quiet=True)
            except Exception:
                pass

ensure_nltk_resources()


class TextPreprocessor:
    """
    Robust text preprocessor for question normalization, tokenization,
    lemmatization, and stopword removal while keeping question keywords.
    """

    def __init__(self):
        self.lemmatizer = WordNetLemmatizer()
        
        # Base stopwords from NLTK
        try:
            base_stopwords = set(stopwords.words("english"))
        except Exception:
            base_stopwords = {
                "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
                "of", "with", "by", "from", "up", "about", "into", "over", "after"
            }

        # Crucial words for intent and questions that should NOT be removed
        preserved_words = {
            "how", "what", "why", "when", "where", "who", "which",
            "can", "could", "would", "should", "do", "does", "did",
            "not", "no", "never", "without", "change", "reset", "return",
            "cancel", "track", "refund", "pay", "payment", "2fa"
        }
        
        self.stop_words = base_stopwords - preserved_words

    def clean_text(self, text: str) -> str:
        """
        Removes special characters, extra whitespace, and normalizes casing.
        """
        if not text or not isinstance(text, str):
            return ""
        
        text = text.lower().strip()
        # Replace common contractions
        contractions = {
            "won't": "will not",
            "can't": "can not",
            "n't": " not",
            "'re": " are",
            "'s": " is",
            "'d": " would",
            "'ll": " will",
            "'t": " not",
            "'ve": " have",
            "'m": " am"
        }
        for contraction, expansion in contractions.items():
            text = text.replace(contraction, expansion)

        # Remove URLs and email addresses
        text = re.sub(r"https?://\S+|www\.\S+", "", text)
        text = re.sub(r"\S+@\S+", "", text)

        # Keep alphanumeric, basic punctuation like hyphen in 2-factor, then remove other punctuation
        text = re.sub(r"[^\w\s\-]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def tokenize(self, text: str) -> list[str]:
        """
        Tokenizes text into words using NLTK or regex fallback.
        """
        cleaned = self.clean_text(text)
        if not cleaned:
            return []
        try:
            tokens = nltk.word_tokenize(cleaned)
        except Exception:
            tokens = cleaned.split()
        return tokens

    def lemmatize_tokens(self, tokens: list[str]) -> list[str]:
        """
        Lemmatizes each token to its root dictionary form.
        """
        lemmatized = []
        for token in tokens:
            # Lemmatize noun first, then verb
            lemma = self.lemmatizer.lemmatize(token, pos="v")
            if lemma == token:
                lemma = self.lemmatizer.lemmatize(token, pos="n")
            lemmatized.append(lemma)
        return lemmatized

    def remove_stopwords(self, tokens: list[str]) -> list[str]:
        """
        Filters out non-essential stop words while preserving question context.
        """
        return [tok for tok in tokens if tok not in self.stop_words and len(tok) > 1]

    def preprocess(self, text: str, remove_stops: bool = True) -> str:
        """
        Complete pipeline: clean -> tokenize -> lemmatize -> (optional) remove stopwords -> join back to string.
        """
        tokens = self.tokenize(text)
        if not tokens:
            return ""
        lemmas = self.lemmatize_tokens(tokens)
        if remove_stops:
            lemmas = self.remove_stopwords(lemmas)
        return " ".join(lemmas)
