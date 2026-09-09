/**
 * CodeAlpha AI Internship - Intelligent FAQ Chatbot
 * Interactive Frontend Engine
 * Author: Kavish A M
 */

document.addEventListener("DOMContentLoaded", () => {
    // --- State & Storage ---
    const state = {
        allFaqs: [],
        categories: [],
        selectedCategory: null,
        soundEnabled: localStorage.getItem("faq_sound") !== "false",
        ttsEnabled: localStorage.getItem("faq_tts") === "true",
        theme: localStorage.getItem("faq_theme") || "dark",
        conversationHistory: [],
        isListening: false
    };

    // --- DOM Element References ---
    const chatForm = document.getElementById("chatForm");
    const userInput = document.getElementById("userInput");
    const sendBtn = document.getElementById("sendBtn");
    const messagesList = document.getElementById("messagesList");
    const chatMessagesContainer = document.getElementById("chatMessagesContainer");
    const welcomeHero = document.getElementById("welcomeHero");
    const typingIndicator = document.getElementById("typingIndicator");

    // Header Controls
    const themeToggleBtn = document.getElementById("themeToggleBtn");
    const soundToggleBtn = document.getElementById("soundToggleBtn");
    const ttsToggleBtn = document.getElementById("ttsToggleBtn");
    const clearChatBtn = document.getElementById("clearChatBtn");
    const exportChatBtn = document.getElementById("exportChatBtn");
    const voiceInputBtn = document.getElementById("voiceInputBtn");

    // Sidebar & Explorer
    const sidebar = document.getElementById("sidebar");
    const openSidebarBtn = document.getElementById("openSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");
    const faqSearchInput = document.getElementById("faqSearchInput");
    const categoryPillsContainer = document.getElementById("categoryPillsContainer");
    const resetCategoryFilter = document.getElementById("resetCategoryFilter");
    const faqAccordionContainer = document.getElementById("faqAccordionContainer");
    const faqFilteredCount = document.getElementById("faqFilteredCount");
    const sidebarFaqCount = document.getElementById("sidebarFaqCount");
    const sidebarCategoryCount = document.getElementById("sidebarCategoryCount");
    const sidebarMatchRate = document.getElementById("sidebarMatchRate");

    // Modals
    const addFaqModal = document.getElementById("addFaqModal");
    const openAddFaqModalBtn = document.getElementById("openAddFaqModalBtn");
    const closeAddFaqModalBtn = document.getElementById("closeAddFaqModalBtn");
    const cancelAddFaqBtn = document.getElementById("cancelAddFaqBtn");
    const addFaqForm = document.getElementById("addFaqForm");
    const existingCategoriesList = document.getElementById("existingCategoriesList");

    const analyticsModal = document.getElementById("analyticsModal");
    const openAnalyticsModalBtn = document.getElementById("openAnalyticsModalBtn");
    const closeAnalyticsModalBtn = document.getElementById("closeAnalyticsModalBtn");

    // Toast Container
    const toastContainer = document.getElementById("toastContainer");

    // --- Web Audio Synthesizer (Procedural Sound FX) ---
    const AudioEngine = {
        ctx: null,
        init() {
            if (!this.ctx) {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (AudioCtx) this.ctx = new AudioCtx();
            }
        },
        playSend() {
            if (!state.soundEnabled) return;
            this.init();
            if (!this.ctx) return;
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = "sine";
            osc.frequency.setValueAtTime(440, this.ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(880, this.ctx.currentTime + 0.08);
            gain.gain.setValueAtTime(0.12, this.ctx.currentTime);
            gain.gain.linearRampToValueAtTime(0.01, this.ctx.currentTime + 0.08);
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            osc.start();
            osc.stop(this.ctx.currentTime + 0.09);
        },
        playReceive() {
            if (!state.soundEnabled) return;
            this.init();
            if (!this.ctx) return;
            const osc1 = this.ctx.createOscillator();
            const osc2 = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc1.type = "triangle";
            osc2.type = "sine";
            osc1.frequency.setValueAtTime(523.25, this.ctx.currentTime); // C5
            osc2.frequency.setValueAtTime(659.25, this.ctx.currentTime + 0.07); // E5
            gain.gain.setValueAtTime(0.15, this.ctx.currentTime);
            gain.gain.linearRampToValueAtTime(0.01, this.ctx.currentTime + 0.2);
            osc1.connect(gain);
            osc2.connect(gain);
            gain.connect(this.ctx.destination);
            osc1.start();
            osc1.stop(this.ctx.currentTime + 0.1);
            osc2.start(this.ctx.currentTime + 0.07);
            osc2.stop(this.ctx.currentTime + 0.22);
        },
        playPop() {
            if (!state.soundEnabled) return;
            this.init();
            if (!this.ctx) return;
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = "sine";
            osc.frequency.setValueAtTime(800, this.ctx.currentTime);
            gain.gain.setValueAtTime(0.08, this.ctx.currentTime);
            gain.gain.linearRampToValueAtTime(0.01, this.ctx.currentTime + 0.04);
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            osc.start();
            osc.stop(this.ctx.currentTime + 0.05);
        }
    };

    // --- Toast Notification Helper ---
    function showToast(message, type = "info") {
        const toast = document.createElement("div");
        toast.className = `toast toast-${type}`;
        const icon = type === "success" ? "fa-circle-check" : type === "error" ? "fa-triangle-exclamation" : "fa-circle-info";
        toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;
        toastContainer.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = "0";
            toast.style.transform = "translateX(100%)";
            toast.style.transition = "all 0.3s ease";
            setTimeout(() => toast.remove(), 300);
        }, 3200);
    }

    // --- Markdown to HTML Parser ---
    function renderMarkdown(text) {
        if (!text) return "";
        let html = text
            // Escape HTML tags to prevent XSS
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        // Code blocks: ```code```
        html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
        // Inline code: `code`
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
        // Bold: **text**
        html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        // Italic: *text* or _text_
        html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
        // Links: [text](url)
        html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

        // Split paragraphs and lists
        const lines = html.split("\n");
        let result = [];
        let inList = false;
        let listType = "";

        lines.forEach(line => {
            const trimmed = line.trim();
            if (/^-\s+/.test(trimmed) || /^\*\s+/.test(trimmed)) {
                if (!inList || listType !== "ul") {
                    if (inList) result.push(`</${listType}>`);
                    result.push("<ul>");
                    inList = true;
                    listType = "ul";
                }
                result.push(`<li>${trimmed.replace(/^[-*]\s+/, "")}</li>`);
            } else if (/^\d+\.\s+/.test(trimmed)) {
                if (!inList || listType !== "ol") {
                    if (inList) result.push(`</${listType}>`);
                    result.push("<ol>");
                    inList = true;
                    listType = "ol";
                }
                result.push(`<li>${trimmed.replace(/^\d+\.\s+/, "")}</li>`);
            } else {
                if (inList) {
                    result.push(`</${listType}>`);
                    inList = false;
                }
                if (trimmed.length > 0) {
                    result.push(`<p>${trimmed}</p>`);
                }
            }
        });

        if (inList) result.push(`</${listType}>`);
        return result.join("");
    }

    // --- Text to Speech (TTS) ---
    function speakText(rawText) {
        if (!("speechSynthesis" in window)) return;
        window.speechSynthesis.cancel();
        // Clean markdown symbols for cleaner speech
        const cleanSpeech = rawText.replace(/[*_#`[\]()]/g, " ").replace(/\s+/g, " ").trim();
        const utterance = new SpeechSynthesisUtterance(cleanSpeech);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        
        // Select an English natural voice if available
        const voices = window.speechSynthesis.getVoices();
        const englishVoice = voices.find(v => v.lang.startsWith("en") && (v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("Samantha")));
        if (englishVoice) utterance.voice = englishVoice;

        window.speechSynthesis.speak(utterance);
    }

    // --- Web Speech API (Voice Input) ---
    function setupVoiceRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            voiceInputBtn.style.display = "none";
            return;
        }

        const recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = "en-US";

        recognition.onstart = () => {
            state.isListening = true;
            voiceInputBtn.classList.add("listening");
            voiceInputBtn.setAttribute("title", "Listening... Speak now!");
            showToast("Listening... Speak your question clearly.", "info");
        };

        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            userInput.value = transcript;
            autoResizeTextarea();
            handleUserSubmit();
        };

        recognition.onerror = (event) => {
            state.isListening = false;
            voiceInputBtn.classList.remove("listening");
            voiceInputBtn.setAttribute("title", "Speak your question (Voice Input)");
            showToast(`Voice error: ${event.error}`, "error");
        };

        recognition.onend = () => {
            state.isListening = false;
            voiceInputBtn.classList.remove("listening");
            voiceInputBtn.setAttribute("title", "Speak your question (Voice Input)");
        };

        voiceInputBtn.addEventListener("click", () => {
            AudioEngine.playPop();
            if (state.isListening) {
                recognition.stop();
            } else {
                try {
                    recognition.start();
                } catch (e) {
                    recognition.stop();
                }
            }
        });
    }

    // --- Auto Resize Input Textarea ---
    function autoResizeTextarea() {
        userInput.style.height = "auto";
        userInput.style.height = Math.min(userInput.scrollHeight, 120) + "px";
    }

    userInput.addEventListener("input", autoResizeTextarea);
    userInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            handleUserSubmit();
        }
    });

    // --- Message Rendering ---
    function appendUserMessage(text) {
        if (welcomeHero) welcomeHero.style.display = "none";
        
        const row = document.createElement("div");
        row.className = "message-row user-row";
        const timeStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

        row.innerHTML = `
            <div class="message-content-wrapper">
                <div class="message-bubble">
                    <p>${text.replace(/</g, "&lt;").replace(/>/g, "&gt;")}</p>
                </div>
                <div class="message-actions-row">
                    <span class="message-time">${timeStr}</span>
                </div>
            </div>
            <div class="message-avatar" title="You">
                <i class="fa-solid fa-user"></i>
            </div>
        `;

        messagesList.appendChild(row);
        scrollToBottom();
        state.conversationHistory.push({ sender: "user", text, time: timeStr });
        AudioEngine.playSend();
    }

    function appendBotMessage(data) {
        if (welcomeHero) welcomeHero.style.display = "none";

        const row = document.createElement("div");
        row.className = "message-row bot-row";
        const timeStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

        // Confidence badge class
        let confClass = "conf-high";
        let confIcon = "fa-shield-halved";
        const confVal = data.confidence || 0.0;
        const confPct = Math.round(confVal * 100);

        if (data.type === "intent") {
            confClass = "conf-intent";
            confIcon = "fa-sparkles";
        } else if (confVal < 0.25) {
            confClass = "conf-low";
            confIcon = "fa-circle-exclamation";
        } else if (confVal < 0.45) {
            confClass = "conf-med";
            confIcon = "fa-circle-question";
        }

        // Suggestions markup
        let suggestionsMarkup = "";
        if (data.suggestions && data.suggestions.length > 0) {
            const pills = data.suggestions.map(s => `
                <button class="suggestion-pill" data-query="${s.question}">
                    <span><i class="fa-solid fa-arrow-right"></i> ${s.question}</span>
                    <small>${s.category || ""}</small>
                </button>
            `).join("");

            suggestionsMarkup = `
                <div class="suggestions-box">
                    <span class="suggestions-title"><i class="fa-solid fa-lightbulb"></i> Related Questions:</span>
                    ${pills}
                </div>
            `;
        }

        // Clarification text
        const clarificationMarkup = data.clarification ? `
            <div class="clarification-callout">
                <i class="fa-solid fa-circle-info"></i> ${data.clarification}
            </div>
        ` : "";

        // Answer body rendered with markdown
        const formattedAnswer = renderMarkdown(data.answer || "I'm sorry, I couldn't generate an answer.");

        row.innerHTML = `
            <div class="message-avatar" title="AlphaFAQ Bot">
                <i class="fa-solid fa-robot"></i>
            </div>
            <div class="message-content-wrapper">
                <div class="message-bubble">
                    <div class="bot-meta-header">
                        <span class="confidence-badge ${confClass}">
                            <i class="fa-solid ${confIcon}"></i>
                            ${data.type === "intent" ? "Intent: " + (data.matched_question || "Chat") : `${confPct}% Match`}
                        </span>
                        ${data.category ? `<span class="category-badge-small"><i class="fa-solid fa-tag"></i> ${data.category}</span>` : ""}
                        <span class="latency-tag"><i class="fa-solid fa-bolt"></i> ${data.latency_ms || 10}ms</span>
                    </div>

                    ${clarificationMarkup}
                    <div class="bot-answer-body">
                        ${formattedAnswer}
                    </div>
                    ${suggestionsMarkup}
                </div>

                <div class="message-actions-row">
                    <button class="action-btn-mini copy-msg-btn" title="Copy answer">
                        <i class="fa-solid fa-copy"></i> Copy
                    </button>
                    <button class="action-btn-mini speak-msg-btn" title="Read out loud">
                        <i class="fa-solid fa-volume-high"></i> Listen
                    </button>
                    <button class="action-btn-mini feedback-btn" data-rating="up" data-query="${data.query}" title="Helpful">
                        <i class="fa-regular fa-thumbs-up"></i>
                    </button>
                    <button class="action-btn-mini feedback-btn" data-rating="down" data-query="${data.query}" title="Not helpful">
                        <i class="fa-regular fa-thumbs-down"></i>
                    </button>
                    <span class="message-time">${timeStr}</span>
                </div>
            </div>
        `;

        // Attach action handlers for copy, speak, and feedback
        const copyBtn = row.querySelector(".copy-msg-btn");
        copyBtn.addEventListener("click", () => {
            AudioEngine.playPop();
            navigator.clipboard.writeText(data.answer);
            copyBtn.innerHTML = `<i class="fa-solid fa-check text-success"></i> Copied!`;
            setTimeout(() => {
                copyBtn.innerHTML = `<i class="fa-solid fa-copy"></i> Copy`;
            }, 2000);
        });

        const speakBtn = row.querySelector(".speak-msg-btn");
        speakBtn.addEventListener("click", () => {
            AudioEngine.playPop();
            speakText(data.answer);
        });

        const feedbackBtns = row.querySelectorAll(".feedback-btn");
        feedbackBtns.forEach(btn => {
            btn.addEventListener("click", () => {
                AudioEngine.playPop();
                const rating = btn.getAttribute("data-rating");
                fetch("/api/feedback", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ rating, query: data.query })
                }).then(() => {
                    btn.classList.add("rated");
                    btn.innerHTML = rating === "up" ? `<i class="fa-solid fa-thumbs-up"></i>` : `<i class="fa-solid fa-thumbs-down"></i>`;
                    showToast(rating === "up" ? "Thanks for your feedback! 👍" : "Feedback recorded. We'll improve this! 👎", "success");
                });
            });
        });

        // Suggestion pills click handlers
        row.querySelectorAll(".suggestion-pill").forEach(pill => {
            pill.addEventListener("click", () => {
                AudioEngine.playPop();
                const q = pill.getAttribute("data-query");
                userInput.value = q;
                handleUserSubmit();
            });
        });

        messagesList.appendChild(row);
        scrollToBottom();
        state.conversationHistory.push({ sender: "bot", data, time: timeStr });
        AudioEngine.playReceive();

        // Auto TTS if enabled
        if (state.ttsEnabled) {
            speakText(data.answer);
        }
    }

    function scrollToBottom() {
        setTimeout(() => {
            chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
        }, 50);
    }

    // --- Chat Form Submission ---
    async function handleUserSubmit() {
        const query = userInput.value.trim();
        if (!query) return;

        userInput.value = "";
        autoResizeTextarea();
        appendUserMessage(query);

        // Show typing indicator
        typingIndicator.style.display = "flex";
        scrollToBottom();

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: query })
            });

            const data = await res.json();
            typingIndicator.style.display = "none";

            if (data.status === "success") {
                appendBotMessage(data);
                // Refresh sidebar stats dynamically
                loadSidebarStats();
            } else {
                appendBotMessage({
                    type: "fallback",
                    query,
                    answer: `Error: ${data.message || "Something went wrong."}`,
                    confidence: 0.0,
                    category: "System Error"
                });
            }
        } catch (err) {
            typingIndicator.style.display = "none";
            appendBotMessage({
                type: "fallback",
                query,
                answer: "⚠️ Unable to connect to the FAQ Chatbot server. Please make sure `python app.py` is running on http://127.0.0.1:5000.",
                confidence: 0.0,
                category: "Connection Error"
            });
        }
    }

    chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        handleUserSubmit();
    });

    // Quick Starter Chips
    document.querySelectorAll(".quick-starter-chips .chip").forEach(chip => {
        chip.addEventListener("click", () => {
            AudioEngine.playPop();
            userInput.value = chip.getAttribute("data-query");
            handleUserSubmit();
        });
    });

    // --- Knowledge Base Sidebar Explorer ---
    async function loadKnowledgeBase() {
        try {
            const res = await fetch("/api/faqs");
            const data = await res.json();
            if (data.status === "success") {
                state.allFaqs = data.faqs || [];
                state.categories = data.categories || [];
                renderCategoryPills();
                renderFaqAccordion(state.allFaqs);
                populateDatalist();
                loadSidebarStats();
            }
        } catch (e) {
            faqAccordionContainer.innerHTML = `<div class="text-center text-danger" style="padding: 1rem;">Failed to load knowledge base.</div>`;
        }
    }

    function renderCategoryPills() {
        categoryPillsContainer.innerHTML = "";
        const counts = {};
        state.allFaqs.forEach(f => {
            const c = f.category || "General";
            counts[c] = (counts[c] || 0) + 1;
        });

        state.categories.forEach(cat => {
            const pill = document.createElement("button");
            pill.className = `cat-pill ${state.selectedCategory === cat ? "active" : ""}`;
            pill.innerHTML = `<span>${cat}</span> <span class="count">${counts[cat] || 0}</span>`;
            pill.addEventListener("click", () => {
                AudioEngine.playPop();
                if (state.selectedCategory === cat) {
                    state.selectedCategory = null;
                } else {
                    state.selectedCategory = cat;
                }
                renderCategoryPills();
                filterAndRenderFaqs();
            });
            categoryPillsContainer.appendChild(pill);
        });
    }

    resetCategoryFilter.addEventListener("click", () => {
        AudioEngine.playPop();
        state.selectedCategory = null;
        renderCategoryPills();
        filterAndRenderFaqs();
    });

    function filterAndRenderFaqs() {
        const searchTerm = faqSearchInput.value.toLowerCase().trim();
        let filtered = state.allFaqs;

        if (state.selectedCategory) {
            filtered = filtered.filter(f => f.category === state.selectedCategory);
        }

        if (searchTerm) {
            filtered = filtered.filter(f => {
                const q = (f.question || "").toLowerCase();
                const a = (f.answer || "").toLowerCase();
                const k = (f.keywords || []).join(" ").toLowerCase();
                const p = (f.patterns || []).join(" ").toLowerCase();
                return q.includes(searchTerm) || a.includes(searchTerm) || k.includes(searchTerm) || p.includes(searchTerm);
            });
        }

        renderFaqAccordion(filtered);
    }

    faqSearchInput.addEventListener("input", filterAndRenderFaqs);

    function renderFaqAccordion(faqs) {
        faqFilteredCount.textContent = faqs.length;
        if (faqs.length === 0) {
            faqAccordionContainer.innerHTML = `<div class="text-center" style="padding: 1.5rem; color: var(--text-muted); font-size: 0.8rem;">No matching FAQs found.</div>`;
            return;
        }

        faqAccordionContainer.innerHTML = "";
        faqs.forEach(faq => {
            const item = document.createElement("div");
            item.className = "faq-item";
            const tags = (faq.keywords || []).slice(0, 3).map(k => `<span class="tag-badge">#${k}</span>`).join("");

            item.innerHTML = `
                <div class="faq-item-header">
                    <div class="faq-item-title">
                        <i class="fa-solid fa-circle-question text-accent"></i>
                        <span>${faq.question}</span>
                    </div>
                    <i class="fa-solid fa-chevron-down faq-item-toggle"></i>
                </div>
                <div class="faq-item-body">
                    <p>${faq.answer}</p>
                    <div class="faq-meta-tags">${tags}</div>
                    <div class="faq-actions-row">
                        <button class="btn btn-secondary btn-sm ask-this-faq-btn" title="Ask this question in chat">
                            <i class="fa-solid fa-comment-dots"></i> Ask Chat
                        </button>
                        <button class="btn btn-secondary btn-sm delete-faq-btn text-danger" title="Delete FAQ from knowledge base">
                            <i class="fa-solid fa-trash-can"></i>
                        </button>
                    </div>
                </div>
            `;

            // Toggle accordion
            item.querySelector(".faq-item-header").addEventListener("click", () => {
                AudioEngine.playPop();
                item.classList.toggle("open");
            });

            // Ask this FAQ
            item.querySelector(".ask-this-faq-btn").addEventListener("click", (e) => {
                e.stopPropagation();
                AudioEngine.playPop();
                userInput.value = faq.question;
                if (window.innerWidth <= 900) sidebar.classList.remove("open");
                handleUserSubmit();
            });

            // Delete FAQ
            item.querySelector(".delete-faq-btn").addEventListener("click", async (e) => {
                e.stopPropagation();
                AudioEngine.playPop();
                if (confirm(`Are you sure you want to delete FAQ: "${faq.question}"?`)) {
                    try {
                        const res = await fetch(`/api/faqs/${faq.id}`, { method: "DELETE" });
                        const d = await res.json();
                        if (d.status === "success") {
                            showToast("FAQ deleted and NLP model retrained!", "success");
                            loadKnowledgeBase();
                        } else {
                            showToast(d.message || "Failed to delete FAQ", "error");
                        }
                    } catch (err) {
                        showToast("Error connecting to server.", "error");
                    }
                }
            });

            faqAccordionContainer.appendChild(item);
        });
    }

    function populateDatalist() {
        existingCategoriesList.innerHTML = "";
        state.categories.forEach(cat => {
            const opt = document.createElement("option");
            opt.value = cat;
            existingCategoriesList.appendChild(opt);
        });
    }

    async function loadSidebarStats() {
        try {
            const res = await fetch("/api/stats");
            const data = await res.json();
            if (data.status === "success") {
                const s = data.stats;
                sidebarFaqCount.textContent = s.total_knowledge_base_items;
                sidebarCategoryCount.textContent = state.categories.length;
                sidebarMatchRate.textContent = s.total_queries > 0 ? s.exact_match_rate : "100%";
            }
        } catch (e) {}
    }

    // --- Add FAQ Modal Logic ---
    openAddFaqModalBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        addFaqModal.classList.add("open");
    });
    closeAddFaqModalBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        addFaqModal.classList.remove("open");
    });
    cancelAddFaqBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        addFaqModal.classList.remove("open");
    });

    addFaqForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        AudioEngine.playPop();
        const category = document.getElementById("newFaqCategory").value.trim();
        const question = document.getElementById("newFaqQuestion").value.trim();
        const patterns = document.getElementById("newFaqPatterns").value.trim();
        const answer = document.getElementById("newFaqAnswer").value.trim();
        const keywords = document.getElementById("newFaqKeywords").value.trim();

        if (!question || !answer) {
            showToast("Question and Answer are required.", "error");
            return;
        }

        const saveBtn = document.getElementById("saveFaqBtn");
        saveBtn.disabled = true;
        saveBtn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Training...`;

        try {
            const res = await fetch("/api/faqs", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ category, question, patterns, answer, keywords })
            });
            const data = await res.json();
            saveBtn.disabled = false;
            saveBtn.innerHTML = `<i class="fa-solid fa-floppy-disk"></i> Train & Save FAQ`;

            if (data.status === "success") {
                showToast("🎉 New FAQ added & NLP model retrained!", "success");
                addFaqForm.reset();
                addFaqModal.classList.remove("open");
                loadKnowledgeBase();
            } else {
                showToast(data.message || "Failed to add FAQ.", "error");
            }
        } catch (err) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = `<i class="fa-solid fa-floppy-disk"></i> Train & Save FAQ`;
            showToast("Server connection error.", "error");
        }
    });

    // --- Analytics Modal Logic ---
    openAnalyticsModalBtn.addEventListener("click", async () => {
        AudioEngine.playPop();
        analyticsModal.classList.add("open");
        await renderAnalytics();
    });
    closeAnalyticsModalBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        analyticsModal.classList.remove("open");
    });

    async function renderAnalytics() {
        try {
            const res = await fetch("/api/stats");
            const data = await res.json();
            if (data.status === "success") {
                const s = data.stats;
                document.getElementById("statTotalQueries").textContent = s.total_queries;
                document.getElementById("statExactMatches").textContent = s.exact_matches;
                document.getElementById("statPartialMatches").textContent = s.partial_matches;
                document.getElementById("statAvgConfidence").textContent = s.avg_confidence_percentage;

                // Resolution Distribution Bars
                const total = s.total_queries || 1;
                const exactPct = Math.round((s.exact_matches / total) * 100);
                const partialPct = Math.round((s.partial_matches / total) * 100);
                const intentPct = Math.round((s.intent_matches / total) * 100);
                const fallbackPct = Math.round((s.fallbacks / total) * 100);

                document.getElementById("barExact").style.width = `${exactPct}%`;
                document.getElementById("barPartial").style.width = `${partialPct}%`;
                document.getElementById("barIntent").style.width = `${intentPct}%`;
                document.getElementById("barFallback").style.width = `${fallbackPct}%`;

                document.getElementById("legendExact").textContent = `${exactPct}%`;
                document.getElementById("legendPartial").textContent = `${partialPct}%`;
                document.getElementById("legendIntent").textContent = `${intentPct}%`;
                document.getElementById("legendFallback").textContent = `${fallbackPct}%`;

                // Recent queries table
                const tbody = document.getElementById("recentQueriesTbody");
                if (s.recent_queries && s.recent_queries.length > 0) {
                    tbody.innerHTML = s.recent_queries.map(q => `
                        <tr>
                            <td><code>${q.timestamp}</code></td>
                            <td><strong>${q.query}</strong></td>
                            <td><span class="tag-badge">${q.type}</span></td>
                            <td>${q.matched_question || "--"}</td>
                            <td><code>${Math.round((q.confidence || 0) * 100)}%</code></td>
                            <td>${q.latency_ms}ms</td>
                        </tr>
                    `).join("");
                } else {
                    tbody.innerHTML = `<tr><td colspan="6" class="text-center">No queries logged yet. Start chatting!</td></tr>`;
                }
            }
        } catch (e) {
            showToast("Failed to load analytics.", "error");
        }
    }

    // --- Header Utility Actions ---
    // Theme Switcher (Dark -> Light -> Midnight)
    function applyTheme(themeName) {
        document.documentElement.setAttribute("data-theme", themeName);
        state.theme = themeName;
        localStorage.setItem("faq_theme", themeName);
        const icon = themeToggleBtn.querySelector("i");
        if (themeName === "light") {
            icon.className = "fa-solid fa-sun";
        } else if (themeName === "midnight") {
            icon.className = "fa-solid fa-bolt text-success";
        } else {
            icon.className = "fa-solid fa-moon";
        }
    }
    applyTheme(state.theme);

    themeToggleBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        const nextTheme = state.theme === "dark" ? "light" : state.theme === "light" ? "midnight" : "dark";
        applyTheme(nextTheme);
        showToast(`Switched to ${nextTheme.toUpperCase()} theme`, "info");
    });

    // Sound Toggle
    function updateSoundBtn() {
        const icon = soundToggleBtn.querySelector("i");
        if (state.soundEnabled) {
            icon.className = "fa-solid fa-volume-high text-accent";
            soundToggleBtn.classList.add("active");
        } else {
            icon.className = "fa-solid fa-volume-xmark";
            soundToggleBtn.classList.remove("active");
        }
    }
    updateSoundBtn();
    soundToggleBtn.addEventListener("click", () => {
        state.soundEnabled = !state.soundEnabled;
        localStorage.setItem("faq_sound", state.soundEnabled);
        updateSoundBtn();
        if (state.soundEnabled) AudioEngine.playPop();
        showToast(`Sound FX ${state.soundEnabled ? "Enabled" : "Muted"}`, "info");
    });

    // TTS Auto-Speak Toggle
    function updateTtsBtn() {
        const icon = ttsToggleBtn.querySelector("i");
        if (state.ttsEnabled) {
            icon.className = "fa-solid fa-bullhorn text-accent";
            ttsToggleBtn.classList.add("active");
        } else {
            icon.className = "fa-solid fa-bullhorn";
            ttsToggleBtn.classList.remove("active");
        }
    }
    updateTtsBtn();
    ttsToggleBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        state.ttsEnabled = !state.ttsEnabled;
        localStorage.setItem("faq_tts", state.ttsEnabled);
        updateTtsBtn();
        showToast(`Auto Voice (TTS) ${state.ttsEnabled ? "Enabled" : "Disabled"}`, "info");
    });

    // Clear Chat
    clearChatBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        if (confirm("Are you sure you want to clear the current conversation?")) {
            messagesList.innerHTML = "";
            state.conversationHistory = [];
            if (welcomeHero) welcomeHero.style.display = "block";
            showToast("Conversation cleared", "info");
        }
    });

    // Export Chat Transcript
    exportChatBtn.addEventListener("click", () => {
        AudioEngine.playPop();
        if (state.conversationHistory.length === 0) {
            showToast("No messages to export yet!", "info");
            return;
        }

        let exportText = `====================================================\n`;
        exportText += `CodeAlpha AI FAQ Chatbot - Conversation Export\n`;
        exportText += `Export Date: ${new Date().toLocaleString()}\n`;
        exportText += `====================================================\n\n`;

        state.conversationHistory.forEach((msg, idx) => {
            if (msg.sender === "user") {
                exportText += `[${msg.time}] User: ${msg.text}\n\n`;
            } else {
                const conf = msg.data.confidence ? `${Math.round(msg.data.confidence * 100)}%` : "N/A";
                exportText += `[${msg.time}] Bot (Confidence: ${conf} | Category: ${msg.data.category || "General"}):\n${msg.data.answer}\n\n`;
            }
        });

        const blob = new Blob([exportText], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `CodeAlpha_Chat_Transcript_${Date.now()}.txt`;
        a.click();
        URL.revokeObjectURL(a);
        showToast("Transcript downloaded! 📄", "success");
    });

    // Mobile Sidebar Drawer
    if (openSidebarBtn) {
        openSidebarBtn.addEventListener("click", () => {
            AudioEngine.playPop();
            sidebar.classList.add("open");
        });
    }
    if (closeSidebarBtn) {
        closeSidebarBtn.addEventListener("click", () => {
            AudioEngine.playPop();
            sidebar.classList.remove("open");
        });
    }

    // Modal Close on backdrop click or ESC key
    window.addEventListener("click", (e) => {
        if (e.target === addFaqModal) addFaqModal.classList.remove("open");
        if (e.target === analyticsModal) analyticsModal.classList.remove("open");
    });
    window.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            addFaqModal.classList.remove("open");
            analyticsModal.classList.remove("open");
        }
    });

    // Initialize Voice and Knowledge Base on page load
    setupVoiceRecognition();
    loadKnowledgeBase();
});
