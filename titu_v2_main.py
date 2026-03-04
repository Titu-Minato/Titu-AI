
"""
Titu v2: Clap to start, greet, calculate with steps, and research deeper.
Keeps your original ML intent routing for Time/Date/Day, but adds rule-based skills for high-precision tasks.
"""
import re
import random
import json
import torch
from brain import NeuralNet
from NeuralNetwork import bag_of_words, tokenize
from speak import Say, Listen
from features import execution as exec_simple
from features import execute as exec_search
from tools_calculator import calculate_with_steps
from tools_research import research
from tools_tasks import do_task
import clap

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Load intents + model
with open("intents.json", 'r', encoding="utf-8") as f:
    intents = json.load(f)

FILE = "Traindata.pth"
data = torch.load(FILE, map_location=device)

input_size = data["input_size"]
hidden_size = data["hidden_size"]
output_size = data["output_size"]
all_words = data["all_words"]
tags = data["tags"]
model_state = data["model_state"]

model = NeuralNet(input_size, hidden_size, output_size).to(device)
model.load_state_dict(model_state)
model.eval()

def greet():
    Say("Hi, I'm Titu. How can I help you?")

# --------- High-precision tools (rule-based first) ---------
calc_patterns = re.compile(r"^(calculate|calc|compute|solve)\s+(.+)$", re.IGNORECASE)
wiki_patterns = re.compile(r"^(search|wikipedia|who is|what is|tell me about)\s+(.+)$", re.IGNORECASE)
task_patterns = re.compile(r"^(open|play|timer)\b(.+)?$", re.IGNORECASE)

def try_tools(user_text: str) -> bool:
    t = (user_text or "").strip()

    # Calculator with steps
    m = calc_patterns.match(t)
    if m:
        expr = m.group(2).strip()
        try:
            result, steps = calculate_with_steps(expr)
            Say("Here's the calculation step by step.")
            for s in steps:
                Say(s)
            Say(f"Final answer is {result}")
        except Exception as e:
            Say(f"I couldn't calculate that safely. Error: {e}")
        return True

    # Research
    m = wiki_patterns.match(t)
    if m:
        topic = m.group(2).strip()
        info = research(topic)
        Say(info["summary"][:1500])  # speak a truncated version
        return True

    # Tasks (open site, play on YouTube, timer)
    if task_patterns.match(t):
        msg = do_task(t)
        Say(msg)
        return True

    return False

# --------- ML Intent Fallback (for "Time", "Date", "Day", and small talk) ---------
def ml_route(user_text: str):
    sentence = tokenize(user_text)
    X = bag_of_words(sentence, all_words)
    import numpy as np
    X = X.reshape(1, X.shape[0])
    X = torch.from_numpy(X).to(device)

    output = model(X)
    _, predicted = torch.max(output, dim=1)
    tag = tags[predicted.item()]
    probs = torch.softmax(output, dim=1)
    prob = probs[0][predicted.item()]

    if prob.item() > 0.85:
        for intent in intents['intents']:
            if tag == intent["tag"]:
                reply = random.choice(intent["responses"])
                # Simple capability execution
                if any(k in reply for k in ("Time", "Date", "Day")):
                    exec_simple(reply)
                else:
                    Say(reply)
                return True
    return False

def main_loop():
    # Wait for clap activation
    try:
        status = clap.Tester().listen()  # non-blocking check once
        while status != "True-Mic":
            status = clap.Tester().listen()
        print("> Clap detected.")
    except Exception:
        # Fallback if mic/clap not working: start anyway
        print("> Clap detection unavailable, starting immediately.")

    greet()

    while True:
        user = Listen()
        if not user or user == "Error":
            continue

        # Exit command
        if user.lower() in ("bye", "quit", "exit", "stop"):
            Say("Goodbye!")
            break

        # 1) precise tools first
        handled = try_tools(user)
        if handled:
            continue

        # 2) ML intents as fallback
        handled = ml_route(user)
        if handled:
            continue

        # 3) If still not handled, try opening Google search
        if user.lower().startswith("google "):
            exec_search("Google", user)  # open in browser via pywhatkit.search
            Say("Opened Google results for your query.")
        else:
            Say("I'm not sure yet, but I can search the web if you say: 'search <your topic>' or 'open google for <query>'.")

if __name__ == "__main__":
    main_loop()
