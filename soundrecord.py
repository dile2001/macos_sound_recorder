import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
import queue
import time
import sounddevice as sd
import soundfile as sf
import numpy as np
from pathlib import Path

class AudioRecorderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Audio Recorder")
        self.root.geometry("600x400")
        
        # Configuration
        self.recording = False
        self.audio_data = None
        self.sample_rate = 44100
        self.default_folder = Path.cwd() / "Russian"
        self.default_folder.mkdir(exist_ok=True)
        
        # Create GUI
        self.setup_gui()
        
        # Update file list
        self.update_file_list()
        
    def setup_gui(self):
        # Create main panels
        control_panel = ttk.Frame(self.root, padding="10")
        control_panel.pack(fill=tk.X, padx=10, pady=5)
        
        list_panel = ttk.LabelFrame(self.root, text="Recorded Files", padding="10")
        list_panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Control buttons - very explicit placement
        self.record_button = ttk.Button(control_panel, text="Start Recording", 
                                       command=self.toggle_recording, width=15)
        self.record_button.pack(side=tk.LEFT, padx=5)
        
        self.save_button = ttk.Button(control_panel, text="Save Recording", 
                                     command=self.save_recording, state=tk.DISABLED, width=15)
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_var = tk.StringVar(value="Ready to record")
        status_label = ttk.Label(control_panel, textvariable=self.status_var)
        status_label.pack(side=tk.LEFT, padx=20)
        
        # Playback buttons
        self.play_button = ttk.Button(control_panel, text="Play", 
                                     command=self.play_selected_file, state=tk.DISABLED, width=10)
        self.play_button.pack(side=tk.RIGHT, padx=5)
        
        self.stop_button = ttk.Button(control_panel, text="Stop", 
                                     command=self.stop_playback, width=10)
        self.stop_button.pack(side=tk.RIGHT, padx=5)
        
        # File list with scrollbar
        list_frame = ttk.Frame(list_panel)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Listbox
        self.file_listbox = tk.Listbox(
            list_frame, 
            yscrollcommand=scrollbar.set,
            selectmode=tk.SINGLE,
            height=15
        )
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.file_listbox.bind('<<ListboxSelect>>', self.on_file_select)
        self.file_listbox.bind('<Double-Button-1>', self.play_selected_file)
        
        scrollbar.config(command=self.file_listbox.yview)
        
        # Empty list message
        self.empty_label = ttk.Label(
            list_frame, 
            text="No recordings found. Start recording to create some!",
            foreground="gray"
        )
        
    def update_file_list(self):
        self.file_listbox.delete(0, tk.END)
        try:
            files = sorted(self.default_folder.iterdir())
            audio_files = []
            for file in files:
                if file.suffix.lower() in ['.wav', '.mp3', '.ogg', '.flac']:
                    audio_files.append(file.name)
            
            if audio_files:
                for file in audio_files:
                    self.file_listbox.insert(tk.END, file)
                self.empty_label.pack_forget()
            else:
                self.empty_label.pack(expand=True)
        except Exception as e:
            print(f"Error reading directory: {e}")
    
    def toggle_recording(self):
        if not self.recording:
            # Start recording
            self.recording = True
            self.record_button.config(text="Stop Recording")
            self.save_button.config(state=tk.DISABLED)
            self.status_var.set("Recording...")
            
            # Start recording in a separate thread
            self.audio_data = []
            self.recording_thread = threading.Thread(target=self.record_audio)
            self.recording_thread.daemon = True
            self.recording_thread.start()
        else:
            # Stop recording
            self.recording = False
            self.record_button.config(text="Start Recording")
            self.save_button.config(state=tk.NORMAL)
            self.status_var.set("Recording stopped. Ready to save.")
    
    def record_audio(self):
        # This function runs in a separate thread
        try:
            with sd.InputStream(samplerate=self.sample_rate, channels=2, callback=self.audio_callback):
                while self.recording:
                    time.sleep(0.1)
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            self.recording = False
            self.record_button.config(text="Start Recording")
    
    def audio_callback(self, indata, frames, time, status):
        if status:
            print(status)
        # Append audio data to our buffer
        if self.recording:
            self.audio_data.append(indata.copy())
    
    def save_recording(self):
        if not self.audio_data:
            messagebox.showerror("Error", "No audio data to save")
            return
        
        # Concatenate all audio chunks
        audio_array = np.concatenate(self.audio_data, axis=0)
        
        # Ask for filename
        file_path = filedialog.asksaveasfilename(
            initialdir=self.default_folder,
            defaultextension=".wav",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                # Save audio file
                sf.write(file_path, audio_array, self.sample_rate)
                self.status_var.set(f"Saved: {os.path.basename(file_path)}")
                self.update_file_list()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file: {str(e)}")
    
    def on_file_select(self, event):
        selection = self.file_listbox.curselection()
        if selection:
            self.play_button.config(state=tk.NORMAL)
        else:
            self.play_button.config(state=tk.DISABLED)
    
    def play_selected_file(self, event=None):
        selection = self.file_listbox.curselection()
        if not selection:
            return
        
        filename = self.file_listbox.get(selection[0])
        file_path = self.default_folder / filename
        
        # Stop any current playback
        sd.stop()
        
        # Play audio in a separate thread
        def play_audio():
            try:
                data, fs = sf.read(file_path, dtype='float32')
                self.status_var.set(f"Playing: {filename}")
                sd.play(data, fs)
                sd.wait()
                self.status_var.set("Ready to record")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to play audio: {str(e)}")
        
        playback_thread = threading.Thread(target=play_audio)
        playback_thread.daemon = True
        playback_thread.start()
    
    def stop_playback(self):
        sd.stop()
        self.status_var.set("Playback stopped")

def main():
    root = tk.Tk()
    app = AudioRecorderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()