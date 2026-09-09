"""
NLP Matcher and Intent Classifier.
Combines rule-based intent recognition, TF-IDF Vectorization, and Cosine Similarity to find best-matching FAQs.
"""

import os
import json
import random
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .preprocessor import TextPreprocessor


class FAQMatcher:
    """
    Intelligent FAQ matching engine with TF-IDF, Cosine Similarity,
    conversational intent classification, confidence thresholding, and suggestions.
    """

    HIGH_CONFIDENCE_THRESHOLD = 0.45
    MEDIUM_CONFIDENCE_THRESHOLD = 0.30

    def __init__(self, faqs_path: str = None, intents_path: str = None):
        self.preprocessor = TextPreprocessor()
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        self.faqs_path = faqs_path or os.path.join(self.base_dir, "data", "faqs.json")
        self.intents_path = intents_path or os.path.join(self.base_dir, "data", "intents.json")
        
        self.faqs = []
        self.intents = []
        self.corpus_texts = []
        self.corpus_faq_indices = []
        self.vectorizer = None
        self.tfidf_matrix = None

        self.load_data()
        self.train_matcher()

    def load_data(self):
        """Loads FAQs and intents from JSON files."""
        if os.path.exists(self.faqs_path):
            with open(self.faqs_path, "r", encoding="utf-8") as f:
                self.faqs = json.load(f)
        else:
            self.faqs = []

        if os.path.exists(self.intents_path):
            with open(self.intents_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.intents = data.get("intents", [])
        else:
            self.intents = []

    def save_faqs(self):
        """Saves current FAQ list to disk."""
        with open(self.faqs_path, "w", encoding="utf-8") as f:
            json.dump(self.faqs, f, indent=2, ensure_ascii=False)

    def train_matcher(self):
        """
        Builds the corpus from FAQ questions, patterns, and keywords,
        then fits the TF-IDF vectorizer.
        """
        self.corpus_texts = []
        self.corpus_faq_indices = []

        if not self.faqs:
            self.vectorizer = None
            self.tfidf_matrix = None
            return

        for idx, faq in enumerate(self.faqs):
            # Include canonical question
            q_clean = self.preprocessor.preprocess(faq.get("question", ""))
            if q_clean:
                self.corpus_texts.append(q_clean)
                self.corpus_faq_indices.append(idx)

            # Include pattern variations
            for pattern in faq.get("patterns", []):
                p_clean = self.preprocessor.preprocess(pattern)
                if p_clean:
                    self.corpus_texts.append(p_clean)
                    self.corpus_faq_indices.append(idx)

            # Include keywords for extra semantic anchor
            keywords = faq.get("keywords", [])
            if keywords:
                k_clean = self.preprocessor.preprocess(" ".join(keywords))
                if k_clean:
                    self.corpus_texts.append(k_clean)
                    self.corpus_faq_indices.append(idx)

        # Vectorize corpus using sublinear TF scaling and character/word n-grams
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            sublinear_tf=True,
            norm="l2"
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus_texts)

    def check_intent(self, user_query: str) -> dict | None:
        """
        Checks if the query matches a conversational intent (e.g. greeting, goodbye, gratitude, help).
        """
        cleaned_raw = user_query.strip().lower()
        cleaned_prep = self.preprocessor.preprocess(user_query)
        words = set(cleaned_raw.split())

        for intent in self.intents:
            tag = intent.get("tag")
            patterns = intent.get("patterns", [])
            
            for pattern in patterns:
                pat_lower = pattern.lower().strip()
                pat_prep = self.preprocessor.preprocess(pattern)
                
                # Check direct match, exact substring match, or preprocessed similarity
                if (
                    cleaned_raw == pat_lower
                    or cleaned_raw in [pat_lower, pat_lower + "!", pat_lower + "?"]
                    or pat_lower in cleaned_raw.split()
                    or (cleaned_prep and cleaned_prep == pat_prep)
                ):
                    response = random.choice(intent.get("responses", ["Hello!"]))
                    return {
                        "type": "intent",
                        "tag": tag,
                        "answer": response,
                        "confidence": 1.0,
                        "matched_question": pattern,
                        "category": "Conversational Intent"
                    }
        return None

    def match(self, query: str, top_k_suggestions: int = 3) -> dict:
        """
        Processes user query and returns best matching FAQ, confidence, category, and suggestions.
        """
        if not query or not query.strip():
            return {
                "type": "empty",
                "answer": "Please enter a question so I can assist you.",
                "confidence": 0.0,
                "matched_question": None,
                "category": None,
                "suggestions": self.get_top_faqs_preview(3)
            }

        # Step 1: Check for standard conversational intents
        intent_result = self.check_intent(query)
        if intent_result:
            intent_result["suggestions"] = self.get_top_faqs_preview(top_k_suggestions)
            return intent_result

        # Step 2: Ensure matcher is trained and FAQs exist
        if not self.vectorizer or self.tfidf_matrix is None or not self.faqs:
            return {
                "type": "fallback",
                "answer": "I'm currently unable to search FAQs because the knowledge base is empty.",
                "confidence": 0.0,
                "matched_question": None,
                "category": None,
                "suggestions": []
            }

        # Step 3: Preprocess and vectorize query
        processed_query = self.preprocessor.preprocess(query)
        if not processed_query:
            # Fallback without stopword removal in case query was short keywords
            processed_query = self.preprocessor.preprocess(query, remove_stops=False)

        if not processed_query:
            return {
                "type": "fallback",
                "answer": "I couldn't understand that query. Could you please rephrase your question?",
                "confidence": 0.0,
                "matched_question": None,
                "category": None,
                "suggestions": self.get_top_faqs_preview(top_k_suggestions)
            }

        query_vec = self.vectorizer.transform([processed_query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix)[0]

        # Aggregate similarity scores per FAQ (taking max score across its questions/patterns/keywords)
        faq_scores = {}
        for doc_idx, score in enumerate(similarities):
            faq_idx = self.corpus_faq_indices[doc_idx]
            if faq_idx not in faq_scores or score > faq_scores[faq_idx]:
                faq_scores[faq_idx] = float(score)

        # Keyword boost: If user query words appear in FAQ keywords or question, boost score slightly
        query_words = set(self.preprocessor.clean_text(query).split())
        for faq_idx, score in list(faq_scores.items()):
            faq = self.faqs[faq_idx]
            faq_kw = set(k.lower() for k in faq.get("keywords", []))
            common_kw = query_words.intersection(faq_kw)
            if common_kw:
                # Add a proportional boost capped at +0.25
                boost = min(0.25, len(common_kw) * 0.08)
                faq_scores[faq_idx] = min(1.0, score + boost)

        # Sort FAQs by highest score
        ranked_faqs = sorted(faq_scores.items(), key=lambda x: x[1], reverse=True)

        if not ranked_faqs:
            return {
                "type": "fallback",
                "answer": "I couldn't find an answer for that. Please try rephrasing or choose from the suggested topics below.",
                "confidence": 0.0,
                "matched_question": None,
                "category": None,
                "suggestions": self.get_top_faqs_preview(top_k_suggestions)
            }

        best_faq_idx, best_score = ranked_faqs[0]
        best_faq = self.faqs[best_faq_idx]

        # Gather suggestions (next top scoring FAQs)
        suggestions = []
        for idx, score in ranked_faqs[1: top_k_suggestions + 1]:
            if score > 0.05:
                suggestions.append({
                    "id": self.faqs[idx].get("id"),
                    "question": self.faqs[idx].get("question"),
                    "category": self.faqs[idx].get("category"),
                    "confidence": round(score, 3)
                })

        # Fill suggestions if not enough
        if len(suggestions) < top_k_suggestions:
            for faq in self.faqs:
                if faq["id"] != best_faq.get("id") and not any(s["id"] == faq["id"] for s in suggestions):
                    suggestions.append({
                        "id": faq.get("id"),
                        "question": faq.get("question"),
                        "category": faq.get("category"),
                        "confidence": 0.0
                    })
                if len(suggestions) >= top_k_suggestions:
                    break

        # High Confidence Match
        if best_score >= self.HIGH_CONFIDENCE_THRESHOLD:
            return {
                "type": "exact_match",
                "id": best_faq.get("id"),
                "question": best_faq.get("question"),
                "answer": best_faq.get("answer"),
                "confidence": round(best_score, 4),
                "category": best_faq.get("category"),
                "suggestions": suggestions[:2]
            }

        # Medium Confidence Match (Likely match, but offer suggestions)
        elif best_score >= self.MEDIUM_CONFIDENCE_THRESHOLD:
            return {
                "type": "partial_match",
                "id": best_faq.get("id"),
                "question": best_faq.get("question"),
                "answer": best_faq.get("answer"),
                "confidence": round(best_score, 4),
                "category": best_faq.get("category"),
                "clarification": "Here is the closest answer I found. Did you mean something else?",
                "suggestions": [
                    {"id": best_faq.get("id"), "question": best_faq.get("question"), "category": best_faq.get("category"), "confidence": round(best_score, 3)}
                ] + suggestions[:2]
            }

        # Low Confidence Fallback
        else:
            fallback_suggestions = [
                {"id": self.faqs[idx].get("id"), "question": self.faqs[idx].get("question"), "category": self.faqs[idx].get("category"), "confidence": round(score, 3)}
                for idx, score in ranked_faqs[:3] if score > 0.02
            ]
            if not fallback_suggestions:
                fallback_suggestions = self.get_top_faqs_preview(3)

            return {
                "type": "fallback",
                "answer": "I'm not completely sure about that. Here are some related questions that might help:",
                "confidence": round(best_score, 4),
                "matched_question": best_faq.get("question"),
                "category": best_faq.get("category"),
                "suggestions": fallback_suggestions
            }

    def get_top_faqs_preview(self, count: int = 3) -> list[dict]:
        """Returns a preview list of popular FAQs."""
        preview = []
        for faq in self.faqs[:count]:
            preview.append({
                "id": faq.get("id"),
                "question": faq.get("question"),
                "category": faq.get("category"),
                "confidence": 1.0
            })
        return preview

    def get_all_faqs(self) -> list[dict]:
        """Returns all FAQs."""
        return self.faqs

    def get_categories(self) -> list[str]:
        """Returns sorted list of unique FAQ categories."""
        categories = sorted(list(set(f.get("category", "General") for f in self.faqs)))
        return categories

    def add_faq(self, category: str, question: str, answer: str, patterns: list[str] = None, keywords: list[str] = None) -> dict:
        """Adds a new FAQ and retrains the model."""
        new_id = f"faq_{len(self.faqs) + 1:03d}"
        new_faq = {
            "id": new_id,
            "category": category.strip() or "General",
            "question": question.strip(),
            "patterns": patterns or [],
            "answer": answer.strip(),
            "keywords": keywords or []
        }
        self.faqs.append(new_faq)
        self.save_faqs()
        self.train_matcher()
        return new_faq

    def delete_faq(self, faq_id: str) -> bool:
        """Deletes an FAQ by ID and retrains the model."""
        initial_len = len(self.faqs)
        self.faqs = [f for f in self.faqs if f.get("id") != faq_id]
        if len(self.faqs) < initial_len:
            self.save_faqs()
            self.train_matcher()
            return True
        return False
