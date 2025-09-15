import tkinter as tk  # import the tkinter library

def say_hello():
    label.config(text="Hello, Tkinter!")
# Create the main window
root = tk.Tk()

# Set the window title
root.title("My First Tkinter App")

# Set window size (width x height)
root.geometry("300x200")
label = tk.Label(root, text="Welcome to Tkinter!", font=("Arial", 14))
label.pack(pady=20)  # pack adds it to the window with some padding

# Create a button
button = tk.Button(root, text="Click Me", command=say_hello)
button.pack(pady=10)
# Start the event loop (keeps window open)
root.mainloop()
