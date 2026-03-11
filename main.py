"""
Titu AI — Entry Point
Modes:
    python main.py          → Launch Jarvis web UI (default)
    python main.py --train  → Train both models (PyTorch + SmartNLP)
    python main.py --cli    → Text-only CLI chat
    python main.py --agent  → Pure background agent mode (real Jarvis)
"""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg


def run_web():
    """Launch Flask web server with the Jarvis UI."""
    from flask import Flask, render_template, request, jsonify
    from core.chat_engine import ChatEngine

    app = Flask(__name__)
    engine = ChatEngine()

    # ── Titu State Machine ────────────────────────────────────────
    # States: "sleeping" (frozen, waiting for wake) | "awake" (listening)
    titu_state = {"mode": "sleeping"}

    # Clap detector instance
    clap_detector = None
    clap_events = []

    def _on_clap():
        clap_events.append(True)

    def _start_clap():
        nonlocal clap_detector
        try:
            from tools.clap_detector import ClapDetector
            if clap_detector and clap_detector.is_running:
                return
            clap_events.clear()
            clap_detector = ClapDetector(on_clap=_on_clap)
            clap_detector.start()
        except Exception as e:
            print(f"  ✗ Clap detector error: {e}")

    def _stop_clap():
        nonlocal clap_detector
        if clap_detector:
            clap_detector.stop()
            clap_detector = None
        clap_events.clear()

    # ── Routes ────────────────────────────────────────────────────

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/chat", methods=["POST"])
    def chat():
        data = request.get_json(force=True)
        user_msg = data.get("message", "").strip()

        # Check for sleep commands
        lower = user_msg.lower()
        sleep_words = ["goodbye", "bye", "alvida", "goodnight", "good night",
                       "go to sleep", "sleep titu", "freeze"]
        wake_words = ["wake up titu", "hey titu", "wake up", "start titu",
                       "jaag ja", "uth ja"]

        if any(w in lower for w in sleep_words):
            titu_state["mode"] = "sleeping"
            _start_clap()  # Start listening for clap to wake up
            reply = engine.respond(user_msg)
            return jsonify({
                "reply": reply,
                "state": "sleeping",
                "action": "sleep",
            })

        if any(w in lower for w in wake_words):
            titu_state["mode"] = "awake"
            _stop_clap()
            return jsonify({
                "reply": "I'm awake bro! 🔥 What do you need?",
                "state": "awake",
                "action": "wake",
            })

        reply = engine.respond(user_msg)
        return jsonify({
            "reply": reply,
            "state": titu_state["mode"],
        })

    @app.route("/api/reset", methods=["POST"])
    def reset():
        engine.llm.reset_chat()
        return jsonify({"status": "ok"})

    @app.route("/api/status", methods=["GET"])
    def status():
        return jsonify({
            "ml": engine._ml_available,
            "llm": engine.llm.available,
            "bot_name": cfg.BOT_NAME,
            "state": titu_state["mode"],
            "clap_active": clap_detector.is_running if clap_detector else False,
        })

    # ── Voice endpoint ────────────────────────────────────────────
    @app.route("/api/voice", methods=["POST"])
    def voice():
        """Listen from server microphone and return transcribed text."""
        if titu_state["mode"] == "sleeping":
            return jsonify({"success": False, "text": "", "error": "Titu is sleeping! Clap or say 'wake up Titu' to wake me."})
        try:
            from tools.voice import listen_from_mic
            result = listen_from_mic(timeout=5, phrase_limit=8)
            return jsonify(result)
        except Exception as e:
            return jsonify({"success": False, "text": "", "error": str(e)})

    # ── Wake / Sleep controls ─────────────────────────────────────
    @app.route("/api/wake", methods=["POST"])
    def wake():
        titu_state["mode"] = "awake"
        _stop_clap()
        return jsonify({"state": "awake"})

    @app.route("/api/sleep", methods=["POST"])
    def sleep():
        titu_state["mode"] = "sleeping"
        _start_clap()
        return jsonify({"state": "sleeping"})

    # ── Clap poll ─────────────────────────────────────────────────
    @app.route("/api/clap/start", methods=["POST"])
    def clap_start():
        _start_clap()
        return jsonify({"status": "started"})

    @app.route("/api/clap/stop", methods=["POST"])
    def clap_stop():
        _stop_clap()
        return jsonify({"status": "stopped"})

    @app.route("/api/clap/poll", methods=["GET"])
    def clap_poll():
        if clap_events:
            clap_events.clear()
            return jsonify({"clap": True})
        return jsonify({"clap": False})

    # ── Email endpoint ────────────────────────────────────────────
    @app.route("/api/send-email", methods=["POST"])
    def send_email_route():
        data = request.get_json(force=True)
        from tools.email_sender import send_email
        result = send_email(
            to_email=data.get("to", ""),
            subject=data.get("subject", ""),
            body=data.get("body", ""),
        )
        return jsonify({"reply": result})

    # ── Memory API ────────────────────────────────────────────────
    @app.route("/api/memory", methods=["GET"])
    def get_memory():
        import tools.memory as mem
        facts = mem.get_all_facts("default")
        recent = mem.get_recent_conversations("default", days=7, limit=20)
        return jsonify({"facts": facts, "recent": recent})

    @app.route("/api/memory/clear", methods=["POST"])
    def clear_memory_route():
        import tools.memory as mem
        mem.clear_memory("default")
        return jsonify({"status": "cleared"})

    print(f"\n  ╔══════════════════════════════════════╗")
    print(f"  ║   TITU AI — Jarvis Interface         ║")
    print(f"  ║   http://localhost:{cfg.FLASK_PORT}              ║")
    print(f"  ╚══════════════════════════════════════╝\n")

    import webbrowser
    webbrowser.open(f"http://localhost:{cfg.FLASK_PORT}")
    app.run(host=cfg.FLASK_HOST, port=cfg.FLASK_PORT, debug=cfg.FLASK_DEBUG)


def run_cli():
    """Simple text-based CLI chat."""
    from core.chat_engine import ChatEngine

    engine = ChatEngine()
    print("\n  ╔══════════════════════════════════════╗")
    print("  ║   TITU AI — CLI Mode                 ║")
    print("  ║   Type 'exit' or 'quit' to stop      ║")
    print("  ╚══════════════════════════════════════╝\n")

    while True:
        try:
            user = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user.lower() in ("exit", "quit", "bye"):
            print("Titu > See ya later buddy! Take care 🤙\n")
            break
        reply = engine.respond(user)
        print(f"Titu > {reply}\n")


def run_agent():
    """Launch Titu as a pure background agent (real Jarvis mode, no web UI)."""
    from core.agent import TituAgent
    agent = TituAgent()
    agent.start()
    print("  Agent running. Press Ctrl+C to stop.")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        agent.stop()
        print("\n  Titu stopped. Goodbye!")


def run_train():
    """Train both the PyTorch and SmartNLP models."""
    from core.trainer import train
    train()


if __name__ == "__main__":
    args = sys.argv[1:]

    if "--train" in args:
        run_train()
    elif "--cli" in args:
        run_cli()
    elif "--agent" in args:
        run_agent()
    else:
        run_web()
