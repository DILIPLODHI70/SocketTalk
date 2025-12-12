import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog
import socket
import threading

class ChatClient:
    def __init__(self):
        self.client_socket = None
        self.nickname = None
        self.connected = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Chat Application")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        # Configure grid weights for responsive design
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create the GUI widgets"""
        # Connection frame
        connection_frame = tk.Frame(self.root)
        connection_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        connection_frame.grid_columnconfigure(1, weight=1)
        connection_frame.grid_columnconfigure(3, weight=1)
        
        # Server connection inputs
        tk.Label(connection_frame, text="Server:").grid(row=0, column=0, padx=5)
        self.server_entry = tk.Entry(connection_frame, width=15)
        self.server_entry.insert(0, "localhost")
        self.server_entry.grid(row=0, column=1, sticky="ew", padx=5)
        
        tk.Label(connection_frame, text="Port:").grid(row=0, column=2, padx=5)
        self.port_entry = tk.Entry(connection_frame, width=8)
        self.port_entry.insert(0, "12345")
        self.port_entry.grid(row=0, column=3, sticky="w", padx=5)
        
        # Connect/Disconnect button
        self.connect_btn = tk.Button(connection_frame, text="Connect", 
                                   command=self.toggle_connection, bg="#4CAF50", fg="white")
        self.connect_btn.grid(row=0, column=4, padx=10)
        
        # Chat display area
        chat_frame = tk.Frame(self.root)
        chat_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        chat_frame.grid_rowconfigure(0, weight=1)
        chat_frame.grid_columnconfigure(0, weight=1)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame, 
            wrap=tk.WORD, 
            state=tk.DISABLED,
            height=20,
            bg="#f0f0f0",
            fg="#333333"
        )
        self.chat_display.grid(row=0, column=0, sticky="nsew")
        
        # Message input frame
        input_frame = tk.Frame(self.root)
        input_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=5)
        input_frame.grid_columnconfigure(0, weight=1)
        
        self.message_entry = tk.Entry(input_frame, state=tk.DISABLED)
        self.message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.message_entry.bind("<Return>", self.send_message)
        
        self.send_btn = tk.Button(input_frame, text="Send", 
                                command=self.send_message, state=tk.DISABLED,
                                bg="#2196F3", fg="white")
        self.send_btn.grid(row=0, column=1)
        
        # Status bar
        self.status_label = tk.Label(self.root, text="Disconnected", 
                                   relief=tk.SUNKEN, anchor=tk.W, bg="#ffcccc")
        self.status_label.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 5))
        
    def display_message(self, message):
        """Display a message in the chat area"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, message + "\n")
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
        
    def get_nickname(self):
        """Get nickname from user"""
        while True:
            nickname = simpledialog.askstring("Nickname", "Choose a nickname:")
            if nickname:
                if len(nickname.strip()) > 0:
                    return nickname.strip()
                else:
                    messagebox.showerror("Error", "Nickname cannot be empty!")
            else:
                return None
                
    def connect_to_server(self):
        """Connect to the chat server"""
        try:
            host = self.server_entry.get()
            port = int(self.port_entry.get())
            
            # Get nickname
            self.nickname = self.get_nickname()
            if not self.nickname:
                return False
                
            # Create socket and connect
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((host, port))
            
            return True
            
        except ValueError:
            messagebox.showerror("Error", "Invalid port number!")
            return False
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not connect to server:\n{str(e)}")
            return False
            
    def handle_server_messages(self):
        """Handle incoming messages from server"""
        while self.connected:
            try:
                message = self.client_socket.recv(1024).decode('utf-8')
                
                if message == 'NICK':
                    self.client_socket.send(self.nickname.encode('utf-8'))
                elif message == 'NICK_TAKEN':
                    messagebox.showerror("Error", "Nickname already taken! Please try another.")
                    self.disconnect_from_server()
                    break
                else:
                    self.display_message(message)
                    
            except Exception as e:
                if self.connected:  # Only show error if we're supposed to be connected
                    self.display_message(f"Error receiving message: {str(e)}")
                break
                
    def send_message(self, event=None):
        """Send message to server"""
        if not self.connected:
            return
            
        message = self.message_entry.get()
        if message.strip():
            try:
                full_message = f"{self.nickname}: {message}"
                self.client_socket.send(full_message.encode('utf-8'))
                self.display_message(f"You: {message}")
                self.message_entry.delete(0, tk.END)
            except Exception as e:
                self.display_message(f"Error sending message: {str(e)}")
                
    def toggle_connection(self):
        """Connect or disconnect from server"""
        if not self.connected:
            if self.connect_to_server():
                self.connected = True
                
                # Start receiving thread
                receive_thread = threading.Thread(target=self.handle_server_messages)
                receive_thread.daemon = True
                receive_thread.start()
                
                # Update UI
                self.connect_btn.config(text="Disconnect", bg="#f44336")
                self.message_entry.config(state=tk.NORMAL)
                self.send_btn.config(state=tk.NORMAL)
                self.server_entry.config(state=tk.DISABLED)
                self.port_entry.config(state=tk.DISABLED)
                self.status_label.config(text=f"Connected as {self.nickname}", bg="#ccffcc")
                
                self.display_message("=== Connected to server ===")
                self.message_entry.focus()
        else:
            self.disconnect_from_server()
            
    def disconnect_from_server(self):
        """Disconnect from server"""
        self.connected = False
        
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
            self.client_socket = None
            
        # Update UI
        self.connect_btn.config(text="Connect", bg="#4CAF50")
        self.message_entry.config(state=tk.DISABLED)
        self.send_btn.config(state=tk.DISABLED)
        self.server_entry.config(state=tk.NORMAL)
        self.port_entry.config(state=tk.NORMAL)
        self.status_label.config(text="Disconnected", bg="#ffcccc")
        
        self.display_message("=== Disconnected from server ===")
        
    def on_closing(self):
        """Handle window closing"""
        if self.connected:
            self.disconnect_from_server()
        self.root.destroy()
        
    def run(self):
        """Start the client application"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

if __name__ == "__main__":
    client = ChatClient()
    client.run()