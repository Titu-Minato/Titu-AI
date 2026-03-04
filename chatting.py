from tkinter import *
import json
import random
from PIL import ImageTk
import subprocess

root = Tk()
root.title("Chatbot")
root.geometry('990x660+50+50')
root.resizable(0, 0)
root.configure(background="misty rose")

background_image = ImageTk.PhotoImage(file='chatbot.jpg')
background = Label(root, image=background_image, bd=0)
background.place(x=0, y=0, relwidth=1, relheight=1)

BG_COLOR = "#FFE4E1"
TEXT_COLOR = "#000000"

# Load intents from the JSON file
with open("intents.json") as file:
    data = json.load(file)

# Initialize chat history
chat_history = Text(root, width=120, bg=BG_COLOR, fg=TEXT_COLOR)
chat_history.grid(row=1, column=0, columnspan=2)

# User input field
user_input = Entry(root, width=120)
user_input.grid(row=2, column=0)


# Send function
def send():
    send = "You -> " + user_input.get()
    chat_history.insert(END, "\n" + send)
    user_message = user_input.get()
    for intent in data["intents"]:
        if user_message in intent["pattern"]:
            response = random.choice(intent["responses"])
            chat_history.insert(END, "\n" + "Bot -> " + response)
            break
    else:
        chat_history.insert(END, "\nBot -> Sorry, I didn't understand that.")
    user_input.delete(0, END)


def voice_action():
    import Titu


send_button = Button(root, text="Send", command=send)
send_button.grid(row=2, column=1)

voice_button = Button(root, text="Voice", command=voice_action)
voice_button.grid(row=3, column=1)

root.mainloop()
