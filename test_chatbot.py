"""
Unit & Integration Test Suite for CodeAlpha Intelligent FAQ Chatbot.
Tests NLP Preprocessor, Intent Matching, TF-IDF Cosine Similarity, and Flask API Endpoints.
"""

import unittest
import json
from nlp.preprocessor import TextPreprocessor
from nlp.matcher import FAQMatcher
from app import app


class TestNLPPreprocessor(unittest.TestCase):
    """Tests for TextPreprocessor module."""

    def setUp(self):
        self.preprocessor = TextPreprocessor()

    def test_clean_text_contractions(self):
        text = "I won't and can't reset my password."
        cleaned = self.preprocessor.clean_text(text)
        self.assertIn("will not", cleaned)
        self.assertIn("can not", cleaned)

    def test_clean_text_removes_punctuation_and_urls(self):
        text = "Check out https://codealpha.tech or email support@codealpha.tech!!!"
        cleaned = self.preprocessor.clean_text(text)
        self.assertNotIn("https", cleaned)
        self.assertNotIn("@", cleaned)
        self.assertNotIn("!", cleaned)

    def test_tokenize(self):
        tokens = self.preprocessor.tokenize("How do I track my order?")
        self.assertIsInstance(tokens, list)
        self.assertGreater(len(tokens), 0)
        self.assertIn("track", tokens)

    def test_lemmatize(self):
        tokens = ["running", "orders", "canceled", "refunds"]
        lemmas = self.preprocessor.lemmatize_tokens(tokens)
        self.assertIn("run", lemmas)
        self.assertIn("order", lemmas)

    def test_stopword_preservation(self):
        # 'how', 'reset', 'password', '2fa' should be kept
        tokens = ["how", "to", "reset", "my", "password"]
        filtered = self.preprocessor.remove_stopwords(tokens)
        self.assertIn("how", filtered)
        self.assertIn("reset", filtered)
        self.assertIn("password", filtered)
        self.assertNotIn("to", filtered)
        self.assertNotIn("my", filtered)


class TestFAQMatcher(unittest.TestCase):
    """Tests for FAQMatcher engine."""

    def setUp(self):
        self.matcher = FAQMatcher()

    def test_intent_greeting(self):
        res = self.matcher.match("Hello there!")
        self.assertEqual(res["type"], "intent")
        self.assertEqual(res["tag"], "greeting")
        self.assertGreater(len(res["answer"]), 0)

    def test_intent_identity(self):
        res = self.matcher.match("Who are you?")
        self.assertEqual(res["type"], "intent")
        self.assertEqual(res["tag"], "bot_identity")

    def test_exact_match_password_reset(self):
        queries = [
            "How do I reset my password?",
            "I forgot my password, how to change it?",
            "Where is the password reset link?"
        ]
        for q in queries:
            res = self.matcher.match(q)
            self.assertIn(res["type"], ["exact_match", "partial_match"])
            self.assertIn("password", res["answer"].lower())
            self.assertGreater(res["confidence"], 0.35)

    def test_order_tracking_query(self):
        res = self.matcher.match("Where is my package and how do I track shipment?")
        self.assertIn(res["type"], ["exact_match", "partial_match"])
        self.assertIn("track", res["answer"].lower())

    def test_return_policy_query(self):
        res = self.matcher.match("What is your 30 day return policy?")
        self.assertIn(res["type"], ["exact_match", "partial_match"])
        self.assertIn("return", res["answer"].lower())

    def test_internship_query(self):
        res = self.matcher.match("Tell me about CodeAlpha internship tasks and rules")
        self.assertIn(res["type"], ["exact_match", "partial_match"])
        self.assertEqual(res["category"], "CodeAlpha Internship")

    def test_fallback_out_of_domain(self):
        res = self.matcher.match("What is the distance between Mars and Jupiter in astronomical units?")
        self.assertEqual(res["type"], "fallback")
        self.assertGreater(len(res["suggestions"]), 0)

    def test_empty_query_handling(self):
        res = self.matcher.match("   ")
        self.assertEqual(res["type"], "empty")


class TestFlaskEndpoints(unittest.TestCase):
    """Integration tests for Flask Web Endpoints."""

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_index_route(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CodeAlpha FAQ Bot", response.data)

    def test_api_chat_success(self):
        payload = {"message": "How do I reset my password?"}
        response = self.client.post(
            "/api/chat",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("password", data["answer"].lower())
        self.assertGreater(data["confidence"], 0.3)

    def test_api_chat_empty_error(self):
        payload = {"message": ""}
        response = self.client.post(
            "/api/chat",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    def test_api_get_faqs(self):
        response = self.client.get("/api/faqs")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreater(data["total_faqs"], 0)
        self.assertIn("categories", data)

    def test_api_get_categories(self):
        response = self.client.get("/api/categories")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIsInstance(data["categories"], list)

    def test_api_get_stats(self):
        response = self.client.get("/api/stats")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("stats", data)

    def test_api_feedback(self):
        payload = {"rating": "up", "query": "Test query"}
        response = self.client.post(
            "/api/feedback",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")


if __name__ == "__main__":
    unittest.main()
