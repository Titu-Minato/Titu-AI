from tkinter import *
from PIL import ImageTk


def Registration():
    root.destroy()
    import signup


# Create the main window
root = Tk()

root.geometry('990x660+50+50')
root.resizable(0, 0)
root.title('Home Page')
bgImage = ImageTk.PhotoImage(file='main.jpg')
bgLabel = Label(root, image=bgImage)
bgLabel.grid(row=0, column=0)

# Add a button to open a new window
button = Button(root, text="Registration Page", command=Registration, cursor='hand2')
button.place(x=740, y=630)

# Run the Tkinter event loop
root.mainloop()
