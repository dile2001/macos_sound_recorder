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
        # Working root is the current working directory; dropdowns will list its subfolders
        self.working_root = Path.cwd()
        # Default folder remains where we list and save audio files; updated when a terminal folder is chosen
        self.default_folder = self.working_root / "Russian"
        self.default_folder.mkdir(exist_ok=True)
        
        # Folder navigation state
        self.folder_nav_frame = None
        self.folder_comboboxes = []  # list[ttk.Combobox]
        self.folder_options = []     # list[list[Path]] aligned with comboboxes
        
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
        
        # Folder navigation (cascading dropdowns) above the file list
        self.folder_nav_frame = ttk.Frame(list_panel)
        self.folder_nav_frame.pack(fill=tk.X, pady=(0, 8))
        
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
        
        # Now that the listbox exists, build folder dropdowns (may trigger a list update)
        self._build_folder_dropdown(level=0, parent_path=self.working_root)
        
    def _list_subfolders(self, path: Path):
        try:
            return sorted([p for p in path.iterdir() if p.is_dir()])
        except Exception:
            return []

    def _build_folder_dropdown(self, level: int, parent_path: Path):
        # Remove any dropdowns deeper than the requested level
        while len(self.folder_comboboxes) > level:
            widget = self.folder_comboboxes.pop()
            widget.destroy()
            self.folder_options.pop()

        subfolders = self._list_subfolders(parent_path)
        if not subfolders:
            # Terminal folder at current parent; update file list to this folder
            self.default_folder = parent_path
            self.update_file_list()
            return

        # Create a new combobox for this level
        combo = ttk.Combobox(self.folder_nav_frame, state="readonly", width=40)
        combo.pack(side=tk.LEFT, padx=(0, 8))
        combo['values'] = [p.name for p in subfolders]
        self.folder_comboboxes.append(combo)
        self.folder_options.append(subfolders)

        # Preselect existing segment if default_folder aligns under this parent
        preselect_index = None
        try:
            if self.default_folder.is_relative_to(parent_path):
                parts = self.default_folder.relative_to(parent_path).parts
                if len(parts) > 0:
                    name = parts[0]
                    for idx, p in enumerate(subfolders):
                        if p.name == name:
                            preselect_index = idx
                            break
        except Exception:
            pass

        if preselect_index is not None:
            combo.current(preselect_index)
            selected_path = subfolders[preselect_index]
            # Build next level based on this preselection
            self._build_folder_dropdown(level + 1, selected_path)
        else:
            # No preselection; wait for user selection
            self.default_folder = parent_path
            self.update_file_list()

        def on_select(event):
            idx = combo.current()
            if idx < 0:
                return
            selected = subfolders[idx]
            # Recurse to build or update next level
            self._build_folder_dropdown(level + 1, selected)

        combo.bind('<<ComboboxSelected>>', on_select)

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
    
    def trim_silence(self, audio_array, threshold_db=-40, frame_length=2048):
        """
        Trim silence from the beginning and end of the audio array.
        
        Args:
            audio_array: numpy array of audio data (can be mono or stereo)
            threshold_db: Silence threshold in decibels (default: -40 dB)
            frame_length: Length of frames to analyze for silence detection
        
        Returns:
            Trimmed audio array
        """
        if len(audio_array) == 0:
            return audio_array
        
        # Convert to mono for analysis if stereo
        if len(audio_array.shape) > 1 and audio_array.shape[1] > 1:
            # Use RMS across channels for stereo
            mono = np.sqrt(np.mean(audio_array**2, axis=1))
        else:
            mono = audio_array.flatten()
        
        # If audio is too short, return as-is
        if len(mono) < frame_length:
            return audio_array
        
        # Convert threshold from dB to linear scale
        threshold_linear = 10 ** (threshold_db / 20)
        
        # Calculate RMS in frames
        hop_length = max(1, frame_length // 4)  # Ensure at least 1
        max_amplitude = np.max(np.abs(mono))
        if max_amplitude == 0:
            # All silence, return as-is
            return audio_array
        frame_threshold = threshold_linear * max_amplitude
        
        # Find first non-silent frame
        start_idx = 0
        for i in range(0, len(mono) - frame_length + 1, hop_length):
            frame = mono[i:i + frame_length]
            rms = np.sqrt(np.mean(frame**2))
            if rms > frame_threshold:
                start_idx = max(0, i - hop_length)  # Start a bit earlier to be safe
                break
        
        # Find last non-silent frame
        end_idx = len(mono)
        # Iterate backwards from the end
        for i in range(len(mono) - frame_length, -1, -hop_length):
            if i < 0:
                break
            frame = mono[i:i + frame_length]
            rms = np.sqrt(np.mean(frame**2))
            if rms > frame_threshold:
                end_idx = min(len(mono), i + frame_length + hop_length)  # End a bit later to be safe
                break
        
        # Ensure valid indices
        if start_idx >= end_idx:
            return audio_array
        
        # Trim the original audio array (preserving stereo if present)
        if len(audio_array.shape) > 1:
            return audio_array[start_idx:end_idx, :]
        else:
            return audio_array[start_idx:end_idx]
    
    def save_recording(self):
        if not self.audio_data:
            messagebox.showerror("Error", "No audio data to save")
            return
        
        # Concatenate all audio chunks
        audio_array = np.concatenate(self.audio_data, axis=0)
        
        # Trim silence from beginning and end
        audio_array = self.trim_silence(audio_array)
        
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