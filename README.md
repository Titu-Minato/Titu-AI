# 🤖 TITU AI — Your AI Best Friend (Jarvis-Style Assistant)

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web_UI-green?style=for-the-badge&logo=flask&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-Neural_Net-red?style=for-the-badge&logo=pytorch&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**A voice-first AI assistant that talks like your best friend.**

*Clap to wake • Speak to command • Say bye to sleep*

</div>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎤 **Voice First** | Continuous voice recognition — speak, don't type |
| 👏 **Clap Detection** | Clap your hands to wake Titu from sleep mode |
| 💤 **Wake/Sleep System** | Say "bye" to freeze, clap to wake up again |
| 🧠 **Neural Network** | Custom PyTorch model trained on conversational intents |
| 🔥 **Best Friend Persona** | Talks casually like your buddy with mixed Hindi-English |
| 🧮 **Calculator** | Smart math with step-by-step solutions |
| 🔍 **Research** | Wikipedia & DuckDuckGo integrated search |
| 🌐 **Open Websites** | "Open YouTube", "Open Google", etc. |
| 🎵 **Play Music** | "Play Despacito" — opens on YouTube |
| ⏰ **Time/Date** | Real-time clock and calendar |
| 📧 **Email Automation** | Send emails via Gmail SMTP with natural language |
| 🗣️ **Text-to-Speech** | Browser-based TTS for spoken responses |
| 🖥️ **Jarvis UI** | Futuristic dark theme with animated orb and particles |

## 🚀 Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/YOUR_USERNAME/Titu-AI.git
cd Titu-AI
pip install -r requirements.txt
```

### 2. Configure (Optional)
Create a `.env` file:
```env
# For advanced AI conversations (optional)
GEMINI_API_KEY=your_key_here

# For email feature (optional)
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password
```

### 3. Train the Model
```bash
python main.py --train
```

### 4. Run
```bash
python main.py          # 🌐 Web UI (opens browser)
python main.py --cli    # 💻 Terminal chat
```

## 🏗️ Project Structure

```
chatbot/
├── main.py              # Entry point (web, CLI, train modes)
├── config.py            # Configuration settings
├── requirements.txt     # Dependencies
├── .env                 # API keys (create this yourself)
│
├── core/
│   ├── chat_engine.py   # Central routing (tools → AI → ML fallback)
│   ├── llm_engine.py    # Gemini LLM integration
│   ├── brain.py         # PyTorch neural network
│   ├── nlp.py           # Tokenization & bag of words
│   └── trainer.py       # Model training script
│
├── data/
│   └── intents.json     # Conversational intents (best-friend style)
│
├── models/
│   └── Traindata.pth    # Trained model weights (generated)
│
├── tools/
│   ├── calculator.py    # Math operations
│   ├── research.py      # Wikipedia/DuckDuckGo search
│   ├── tasks.py         # Open websites, play music, timers
│   ├── features.py      # Time, date, day utilities
│   ├── voice.py         # Server-side speech recognition
│   ├── clap_detector.py # Background clap detection
│   └── email_sender.py  # Gmail SMTP automation
│
├── templates/
│   └── index.html       # Jarvis web UI
│
└── static/
    ├── css/style.css    # Dark theme styling
    └── js/app.js        # Voice loop & wake/sleep logic
```

## 🎯 How It Works

```
SLEEPING (💤) ──── Clap / "Wake up Titu" ────→ AWAKE (🟢)
                                                    │
                                               Listen via mic
                                                    │
                                               Process speech
                                                    │
                                               Respond + Speak
                                                    │
                                               Loop back to Listen
                                                    │
                                         "Bye" / "Goodbye" ────→ SLEEPING (💤)
```

## 📋 Requirements

- Python 3.10+
- PyTorch
- Flask
- SpeechRecognition
- PyAudio (for clap detection)
- Working microphone

## 🤝 Contributing

Pull requests welcome! Feel free to add new tools, intents, or improve the UI.

## 📄 License

MIT License — use it however you want!

---

<div align="center">
  <strong>Made with ❤️ by Titu</strong>
</div>
