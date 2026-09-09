"""
Flask Web Application & REST API for Intelligent FAQ Chatbot.
Provides endpoints for conversational messaging, FAQ knowledge base CRUD,
real-time matching statistics, and feedback collection.
"""

import os
import sys
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from nlp.matcher import FAQMatcher

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

# Initialize FAQ Matcher
matcher = FAQMatcher()

# In-memory analytics store
stats_store = {
    "total_queries": 0,
    "exact_matches": 0,
    "partial_matches": 0,
    "intent_matches": 0,
    "fallbacks": 0,
    "confidence_scores": [],
    "recent_queries": [],
    "feedbacks": []
}


@app.route("/")
def index():
    """Renders the main chat interface."""
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Handles user chat message, matches against FAQ knowledge base,
    and records query analytics.
    """
    data = request.get_json() or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({
            "status": "error",
            "message": "Empty query received."
        }), 400

    start_time = time.time()
    result = matcher.match(message)
    latency_ms = round((time.time() - start_time) * 1000, 2)

    # Record analytics
    stats_store["total_queries"] += 1
    match_type = result.get("type", "fallback")
    confidence = result.get("confidence", 0.0)

    if match_type == "exact_match":
        stats_store["exact_matches"] += 1
    elif match_type == "partial_match":
        stats_store["partial_matches"] += 1
    elif match_type == "intent":
        stats_store["intent_matches"] += 1
    else:
        stats_store["fallbacks"] += 1

    stats_store["confidence_scores"].append(confidence)

    # Keep latest 25 queries
    query_record = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "query": message,
        "matched_question": result.get("question") or result.get("matched_question"),
        "type": match_type,
        "confidence": confidence,
        "category": result.get("category"),
        "latency_ms": latency_ms
    }
    stats_store["recent_queries"].insert(0, query_record)
    if len(stats_store["recent_queries"]) > 25:
        stats_store["recent_queries"].pop()

    response_data = {
        "status": "success",
        "query": message,
        "type": match_type,
        "answer": result.get("answer"),
        "confidence": confidence,
        "confidence_percentage": round(confidence * 100, 1),
        "matched_question": result.get("question") or result.get("matched_question"),
        "category": result.get("category"),
        "clarification": result.get("clarification"),
        "suggestions": result.get("suggestions", []),
        "latency_ms": latency_ms,
        "timestamp": datetime.now().isoformat()
    }

    return jsonify(response_data)


@app.route("/api/faqs", methods=["GET"])
def get_faqs():
    """Retrieves all FAQs grouped by category."""
    all_faqs = matcher.get_all_faqs()
    categories = matcher.get_categories()
    
    grouped = {cat: [] for cat in categories}
    for faq in all_faqs:
        cat = faq.get("category", "General")
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(faq)

    return jsonify({
        "status": "success",
        "total_faqs": len(all_faqs),
        "categories": categories,
        "faqs": all_faqs,
        "grouped_faqs": grouped
    })


@app.route("/api/faqs", methods=["POST"])
def add_faq():
    """Adds a new FAQ to the knowledge base and retrains matcher."""
    data = request.get_json() or {}
    category = data.get("category", "").strip() or "General"
    question = data.get("question", "").strip()
    answer = data.get("answer", "").strip()
    patterns = data.get("patterns", [])
    keywords = data.get("keywords", [])

    if not question or not answer:
        return jsonify({
            "status": "error",
            "message": "Both 'question' and 'answer' fields are required."
        }), 400

    if isinstance(patterns, str):
        patterns = [p.strip() for p in patterns.split("\n") if p.strip()]
    if isinstance(keywords, str):
        keywords = [k.strip() for k in keywords.split(",") if k.strip()]

    new_faq = matcher.add_faq(
        category=category,
        question=question,
        answer=answer,
        patterns=patterns,
        keywords=keywords
    )

    return jsonify({
        "status": "success",
        "message": "FAQ successfully added and model retrained.",
        "faq": new_faq
    }), 201


@app.route("/api/faqs/<faq_id>", methods=["DELETE"])
def delete_faq(faq_id):
    """Deletes an FAQ by ID."""
    success = matcher.delete_faq(faq_id)
    if success:
        return jsonify({
            "status": "success",
            "message": f"FAQ {faq_id} deleted and model retrained."
        })
    else:
        return jsonify({
            "status": "error",
            "message": f"FAQ with ID '{faq_id}' not found."
        }), 404


@app.route("/api/categories", methods=["GET"])
def get_categories():
    """Returns unique categories and counts."""
    faqs = matcher.get_all_faqs()
    counts = {}
    for f in faqs:
        c = f.get("category", "General")
        counts[c] = counts.get(c, 0) + 1

    return jsonify({
        "status": "success",
        "categories": [
            {"name": cat, "count": count}
            for cat, count in sorted(counts.items())
        ]
    })


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Returns analytics and query metrics."""
    scores = stats_store["confidence_scores"]
    avg_conf = round(sum(scores) / len(scores), 3) if scores else 0.0
    total = stats_store["total_queries"]

    exact_rate = round((stats_store["exact_matches"] / total) * 100, 1) if total > 0 else 0.0
    partial_rate = round((stats_store["partial_matches"] / total) * 100, 1) if total > 0 else 0.0
    fallback_rate = round((stats_store["fallbacks"] / total) * 100, 1) if total > 0 else 0.0

    return jsonify({
        "status": "success",
        "stats": {
            "total_queries": total,
            "exact_matches": stats_store["exact_matches"],
            "partial_matches": stats_store["partial_matches"],
            "intent_matches": stats_store["intent_matches"],
            "fallbacks": stats_store["fallbacks"],
            "exact_match_rate": f"{exact_rate}%",
            "partial_match_rate": f"{partial_rate}%",
            "fallback_rate": f"{fallback_rate}%",
            "avg_confidence": avg_conf,
            "avg_confidence_percentage": f"{round(avg_conf * 100, 1)}%",
            "total_knowledge_base_items": len(matcher.get_all_faqs()),
            "recent_queries": stats_store["recent_queries"]
        }
    })


@app.route("/api/feedback", methods=["POST"])
def post_feedback():
    """Records user feedback on a response."""
    data = request.get_json() or {}
    rating = data.get("rating", "up")
    query = data.get("query", "")
    feedback_entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "rating": rating,
        "comments": data.get("comments", "")
    }
    stats_store["feedbacks"].append(feedback_entry)
    return jsonify({
        "status": "success",
        "message": "Feedback recorded. Thank you!"
    })


if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("CodeAlpha AI Internship - Intelligent FAQ Chatbot Server")
    print("   Author: Kavish A M")
    print("   Running locally on: http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(host="127.0.0.1", port=5000, debug=False)

