import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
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
        self.default_folder = Path.home() / "RecordedAudio"
        self.default_folder.mkdir(exist_ok=True)
        
        # Check available devices
        self.setup_audio_device()
        
        # Create GUI
        self.setup_gui()
        
        # Update file list
        self.update_file_list()
        
    def setup_audio_device(self):
        """Try to find a suitable audio device"""
        try:
            devices = sd.query_devices()
            print("Available audio devices:")
            for i, device in enumerate(devices):
                print(f"{i}: {device['name']} (max inputs: {device['max_input_channels']})")
            
            # Try to find a device with input channels
            self.device_id = None
            for i, device in enumerate(devices):
                if device['max_input_channels'] > 0:
                    self.device_id = i
                    print(f"Selected device: {i} - {device['name']}")
                    break
            
            if self.device_id is None:
                print("No input devices found. Using default device.")
                self.device_id = None
                
        except Exception as e:
            print(f"Error querying devices: {e}")
            print("Using default device")
            self.device_id = None
    
    def setup_gui(self):
        # Central widget
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Control buttons
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=5)
        
        self.record_button = ttk.Button(control_frame, text="Start Recording", 
                                       command=self.toggle_recording, width=15)
        self.record_button.pack(side=tk.LEFT, padx=5)
        
        self.save_button = ttk.Button(control_frame, text="Save Recording", 
                                     command=self.save_recording, state=tk.DISABLED, width=15)
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_var = tk.StringVar(value="Ready to record")
        status_label = ttk.Label(control_frame, textvariable=self.status_var)
        status_label.pack(side=tk.LEFT, padx=20)
        
        # Playback buttons
        playback_frame = ttk.Frame(control_frame)
        playback_frame.pack(side=tk.RIGHT)
        
        self.play_button = ttk.Button(playback_frame, text="Play", 
                                     command=self.play_selected_file, state=tk.DISABLED, width=10)
        self.play_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(playback_frame, text="Stop", 
                                     command=self.stop_playback, width=10)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # File list
        list_frame = ttk.LabelFrame(main_frame, text="Recorded Files")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Listbox
        self.file_listbox = tk.Listbox(
            list_frame, 
            yscrollcommand=scrollbar.set,
            selectmode=tk.SINGLE
        )
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.file_listbox.bind('<<ListboxSelect>>', self.on_file_select)
        self.file_listbox.bind('<Double-Button-1>', self.play_selected_file)
        
        scrollbar.config(command=self.file_listbox.yview)
        
    def update_file_list(self):
        self.file_listbox.delete(0, tk.END)
        try:
            files = sorted(self.default_folder.iterdir())
            for file in files:
                if file.suffix.lower() in ['.wav', '.flac', '.ogg']:
                    self.file_listbox.insert(tk.END, file.name)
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
            print(f"Starting recording with device: {self.device_id}")
            
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=2,
                device=self.device_id,
                callback=self.audio_callback
            ):
                while self.recording:
                    time.sleep(0.1)
                    
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            self.recording = False
            self.record_button.config(text="Start Recording")
            # Show error in GUI thread
            self.root.after(0, lambda: messagebox.showerror("Recording Error", f"Failed to start recording: {str(e)}"))
    
    def audio_callback(self, indata, frames, time, status):
        if status:
            print(f"Audio callback status: {status}")
        # Append audio data to our buffer
        if self.recording:
            self.audio_data.append(indata.copy())
    
    def save_recording(self):
        if not self.audio_data or len(self.audio_data) == 0:
            messagebox.showerror("Error", "No audio data to save")
            return
        
        # Concatenate all audio chunks
        audio_array = np.concatenate(self.audio_data, axis=0)
        
        # Ask for filename
        file_path = filedialog.asksaveasfilename(
            initialdir=self.default_folder,
            defaultextension=".wav",
            filetypes=[("WAV files", "*.wav"), ("FLAC files", "*.flac")]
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
        
        # Play audio in a separate thread
        def play_audio():
            try:
                data, fs = sf.read(file_path, dtype='float32')
                self.status_var.set(f"Playing: {filename}")
                sd.play(data, fs)
                sd.wait()
                self.status_var.set("Ready to record")
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to play audio: {str(e)}"))
        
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