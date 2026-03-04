/* ───────────────────────────────────────────────────────────────
   TITU AI — Voice-First Jarvis Frontend (v3.0)
   States: SLEEPING (waiting for clap/wake) ↔ AWAKE (listening loop)
   ─────────────────────────────────────────────────────────────── */

(() => {
    "use strict";

    // ── DOM refs ─────────────────────────────────────────────────
    const chatMessages = document.getElementById("chatMessages");
    const chatArea = document.getElementById("chatArea");
    const userInput = document.getElementById("userInput");
    const btnSend = document.getElementById("btnSend");
    const btnMic = document.getElementById("btnMic");
    const btnWake = document.getElementById("btnWake");
    const btnSleep = document.getElementById("btnSleep");
    const orbContainer = document.getElementById("orbContainer");
    const orbLabel = document.getElementById("orbLabel");
    const activityLog = document.getElementById("activityLog");
    const statusText = document.getElementById("statusText");
    const stateBadge = document.getElementById("stateBadge");
    const statusDot = document.getElementById("statusDot");
    const sysMode = document.getElementById("sysMode");
    const btnNewChat = document.getElementById("btnNewChat");

    // ── State ────────────────────────────────────────────────────
    let tituState = "sleeping"; // "sleeping" | "awake"
    let isListening = false;
    let isSending = false;
    let clapPollInterval = null;
    let voiceLoopActive = false;

    // ── Particle Background ──────────────────────────────────────
    const canvas = document.getElementById("particles");
    const ctx = canvas.getContext("2d");
    let particles = [];
    const PARTICLE_COUNT = 60;

    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();

    class Particle {
        constructor() { this.reset(); }
        reset() {
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * canvas.height;
            this.vx = (Math.random() - 0.5) * 0.3;
            this.vy = (Math.random() - 0.5) * 0.3;
            this.r = Math.random() * 1.5 + 0.5;
            this.alpha = Math.random() * 0.4 + 0.1;
        }
        update() {
            this.x += this.vx; this.y += this.vy;
            if (this.x < 0 || this.x > canvas.width || this.y < 0 || this.y > canvas.height) this.reset();
        }
        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(0, 195, 255, ${this.alpha})`;
            ctx.fill();
        }
    }
    function initParticles() {
        particles = [];
        for (let i = 0; i < PARTICLE_COUNT; i++) particles.push(new Particle());
    }
    function drawConnections() {
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 120) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.strokeStyle = `rgba(0, 195, 255, ${0.06 * (1 - dist / 120)})`;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();
                }
            }
        }
    }
    function animateParticles() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => { p.update(); p.draw(); });
        drawConnections();
        requestAnimationFrame(animateParticles);
    }
    initParticles();
    animateParticles();

    // ── Helpers ──────────────────────────────────────────────────
    function getTimeStr() {
        return new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", hour12: true });
    }
    function addLog(msg) {
        const entry = document.createElement("div");
        entry.className = "log-entry";
        entry.innerHTML = `<span class="log-time">${getTimeStr()}</span><span class="log-msg">${msg}</span>`;
        activityLog.prepend(entry);
        while (activityLog.children.length > 30) activityLog.lastChild.remove();
    }
    function scrollToBottom() {
        chatArea.scrollTop = chatArea.scrollHeight;
    }
    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    // ── Messages ─────────────────────────────────────────────────
    function addMessage(text, sender = "bot") {
        const msg = document.createElement("div");
        msg.className = `message ${sender}-message`;
        const avatar = sender === "bot" ? "T" : "U";
        const formattedText = sender === "bot" ? text.replace(/\n/g, "<br>") : escapeHtml(text);
        msg.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-text">${sender === "bot" ? formattedText : escapeHtml(text)}</div>
                <div class="message-time">${getTimeStr()}</div>
            </div>
        `;
        chatMessages.appendChild(msg);
        scrollToBottom();
    }

    let typingEl = null;
    function showTyping() {
        typingEl = document.createElement("div");
        typingEl.className = "message bot-message";
        typingEl.innerHTML = `<div class="message-avatar">T</div><div class="message-content"><div class="typing-indicator"><span></span><span></span><span></span></div></div>`;
        chatMessages.appendChild(typingEl);
        scrollToBottom();
    }
    function hideTyping() {
        if (typingEl) { typingEl.remove(); typingEl = null; }
    }

    // ── UI State Updates ─────────────────────────────────────────
    function setOrbState(state, label) {
        orbContainer.className = "orb-container " + state;
        orbLabel.textContent = label;
    }

    function updateUIState(newState) {
        tituState = newState;
        if (newState === "sleeping") {
            setOrbState("sleeping", "💤 SLEEPING");
            stateBadge.textContent = "💤 SLEEPING";
            stateBadge.style.background = "rgba(100, 100, 100, 0.2)";
            stateBadge.style.borderColor = "rgba(100, 100, 100, 0.4)";
            stateBadge.style.color = "#888";
            statusDot.style.background = "#888";
            statusDot.style.boxShadow = "0 0 8px #888";
            btnWake.querySelector(".wake-text").textContent = "CLAP TO WAKE";
            btnMic.classList.remove("active");
            sysMode.textContent = "Sleeping 💤";
        } else {
            setOrbState("", "🟢 AWAKE");
            stateBadge.textContent = "🟢 AWAKE";
            stateBadge.style.background = "rgba(16, 185, 129, 0.1)";
            stateBadge.style.borderColor = "rgba(16, 185, 129, 0.3)";
            stateBadge.style.color = "#10b981";
            statusDot.style.background = "#10b981";
            statusDot.style.boxShadow = "0 0 8px #10b981";
            btnWake.querySelector(".wake-text").textContent = "AWAKE ✓";
            sysMode.textContent = "Voice First 🎤";
        }
    }

    // ── Browser TTS ──────────────────────────────────────────────
    function speakText(text) {
        return new Promise((resolve) => {
            if (!("speechSynthesis" in window)) { resolve(); return; }
            const clean = text
                .replace(/[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F1E0}-\u{1F1FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu, "")
                .replace(/[*_~`#]/g, "").replace(/<br>/g, ". ").trim();
            if (!clean) { resolve(); return; }
            speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(clean);
            utter.rate = 1.05;
            utter.pitch = 1;
            utter.lang = "en-IN";
            utter.onend = resolve;
            utter.onerror = resolve;
            speechSynthesis.speak(utter);
        });
    }

    // ── Send message (text or voice) ─────────────────────────────
    async function sendMessage(text) {
        text = (text || "").trim();
        if (!text || isSending) return;

        isSending = true;
        addMessage(text, "user");
        addLog(`You: ${text.substring(0, 40)}${text.length > 40 ? "…" : ""}`);
        userInput.value = "";

        setOrbState("thinking", "THINKING");
        showTyping();

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text }),
            });
            const data = await res.json();
            hideTyping();

            const reply = data.reply || "Hmm, something went wrong bro 😅";
            addMessage(reply, "bot");
            addLog(`Titu: ${reply.substring(0, 40)}${reply.length > 40 ? "…" : ""}`);

            // Check if state changed (sleep/wake command)
            if (data.action === "sleep") {
                updateUIState("sleeping");
                await speakText(reply);
                startClapPolling();
                isSending = false;
                voiceLoopActive = false;
                return;
            }
            if (data.action === "wake") {
                updateUIState("awake");
            }

            // Speak the reply, THEN resume listening
            await speakText(reply);
            setOrbState("", tituState === "awake" ? "🟢 AWAKE" : "💤 SLEEPING");

        } catch (err) {
            hideTyping();
            addMessage("Yaar, network error! 😬", "bot");
            setOrbState("", "ERROR");
            addLog("Error: network failure");
        } finally {
            isSending = false;
        }
    }

    // ── Voice Recognition (one shot) ─────────────────────────────
    async function listenOnce() {
        if (isListening || isSending) return null;
        isListening = true;
        btnMic.classList.add("active");
        setOrbState("listening", "🎤 LISTENING");
        addLog("🎤 Listening...");

        try {
            const res = await fetch("/api/voice", { method: "POST" });
            const data = await res.json();
            btnMic.classList.remove("active");
            isListening = false;

            if (data.success && data.text) {
                addLog(`Heard: "${data.text}"`);
                return data.text;
            } else {
                addLog("Voice: " + (data.error || "no input"));
                return null;
            }
        } catch (err) {
            btnMic.classList.remove("active");
            isListening = false;
            addLog("Voice error: " + err.message);
            return null;
        }
    }

    // ── Continuous Voice Loop ────────────────────────────────────
    async function voiceLoop() {
        if (voiceLoopActive) return;
        voiceLoopActive = true;
        addLog("🔄 Voice loop started");

        while (voiceLoopActive && tituState === "awake") {
            const text = await listenOnce();
            if (text && voiceLoopActive && tituState === "awake") {
                await sendMessage(text);
            }
            // Small delay before next listen
            await new Promise(r => setTimeout(r, 300));
        }

        voiceLoopActive = false;
        addLog("Voice loop stopped");
    }

    // ── Wake Titu ────────────────────────────────────────────────
    async function wakeTitu() {
        if (tituState === "awake") return;

        stopClapPolling();
        await fetch("/api/wake", { method: "POST" });
        updateUIState("awake");
        addLog("🟢 Titu is AWAKE!");
        addMessage("I'm awake bro! 🔥 Go ahead, talk to me — I'm listening!", "bot");
        await speakText("I'm awake bro! Go ahead, talk to me!");

        // Start continuous listening
        voiceLoop();
    }

    // ── Sleep Titu ───────────────────────────────────────────────
    async function sleepTitu() {
        if (tituState === "sleeping") return;

        voiceLoopActive = false;
        await fetch("/api/sleep", { method: "POST" });
        updateUIState("sleeping");
        addLog("💤 Titu is SLEEPING");
        addMessage("Alright buddy, I'm going to sleep! 💤 Clap when you need me!", "bot");
        await speakText("Alright buddy, I'm going to sleep! Clap when you need me!");
        startClapPolling();
    }

    // ── Clap Detection Polling ───────────────────────────────────
    function startClapPolling() {
        stopClapPolling();
        // Start clap detector on server
        fetch("/api/clap/start", { method: "POST" });

        clapPollInterval = setInterval(async () => {
            try {
                const res = await fetch("/api/clap/poll");
                const data = await res.json();
                if (data.clap && tituState === "sleeping") {
                    addLog("👏 Clap detected! Waking up...");
                    wakeTitu();
                }
            } catch (_) { }
        }, 500);
    }

    function stopClapPolling() {
        if (clapPollInterval) {
            clearInterval(clapPollInterval);
            clapPollInterval = null;
        }
        fetch("/api/clap/stop", { method: "POST" }).catch(() => { });
    }

    // ── New Chat ─────────────────────────────────────────────────
    async function newChat() {
        try {
            await fetch("/api/reset", { method: "POST" });
            chatMessages.innerHTML = "";
            addMessage("Fresh start! 🔄 What's up buddy?", "bot");
            addLog("Chat history cleared");
        } catch (e) { }
    }

    // ── Event Listeners ──────────────────────────────────────────
    btnSend.addEventListener("click", () => sendMessage(userInput.value));
    userInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendMessage(userInput.value);
        }
    });

    // Mic button: single voice listen (or wake if sleeping)
    btnMic.addEventListener("click", async () => {
        if (tituState === "sleeping") {
            wakeTitu();
            return;
        }
        if (!voiceLoopActive) {
            const text = await listenOnce();
            if (text) sendMessage(text);
        }
    });

    btnWake.addEventListener("click", () => wakeTitu());
    btnSleep.addEventListener("click", () => sleepTitu());

    if (btnNewChat) {
        btnNewChat.addEventListener("click", (e) => {
            e.preventDefault();
            newChat();
        });
    }

    // Quick command buttons (text-based)
    document.querySelectorAll(".cmd-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            const cmd = btn.dataset.cmd;
            if (cmd) sendMessage(cmd);
        });
    });

    // ── Initialize ───────────────────────────────────────────────
    updateUIState("sleeping");
    addLog("System initialized");
    addLog("Titu is sleeping — clap to wake! 👏");

    // Start listening for claps immediately
    startClapPolling();

})();
