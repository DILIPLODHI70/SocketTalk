import tkinter as tk
from tkinter import scrolledtext, messagebox
import socket
import threading
import time

class ChatServerGUI:
    def __init__(self):
        self.host = 'localhost'
        self.port = 12345
        self.clients = []
        self.nicknames = []
        self.server = None
        self.server_running = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Chat Server - Admin Panel")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        # Configure grid weights
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create the GUI widgets"""
        # Server control frame
        control_frame = tk.Frame(self.root)
        control_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        control_frame.grid_columnconfigure(1, weight=1)
        control_frame.grid_columnconfigure(3, weight=1)
        
        # Server settings
        tk.Label(control_frame, text="Host:").grid(row=0, column=0, padx=5)
        self.host_entry = tk.Entry(control_frame, width=15)
        self.host_entry.insert(0, self.host)
        self.host_entry.grid(row=0, column=1, sticky="ew", padx=5)
        
        tk.Label(control_frame, text="Port:").grid(row=0, column=2, padx=5)
        self.port_entry = tk.Entry(control_frame, width=8)
        self.port_entry.insert(0, str(self.port))
        self.port_entry.grid(row=0, column=3, sticky="w", padx=5)
        
        # Start/Stop button
        self.server_btn = tk.Button(control_frame, text="Start Server", 
                                   command=self.toggle_server, bg="#4CAF50", fg="white")
        self.server_btn.grid(row=0, column=4, padx=10)
        
        # Users frame
        users_frame = tk.Frame(self.root)
        users_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        users_frame.grid_columnconfigure(0, weight=1)
        
        tk.Label(users_frame, text="Connected Users:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        users_control_frame = tk.Frame(users_frame)
        users_control_frame.grid(row=1, column=0, sticky="ew")
        users_control_frame.grid_columnconfigure(0, weight=1)
        
        self.users_listbox = tk.Listbox(users_control_frame, height=4)
        self.users_listbox.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        self.kick_btn = tk.Button(users_control_frame, text="Kick User", 
                                 command=self.kick_selected_user, bg="#f44336", fg="white", state=tk.DISABLED)
        self.kick_btn.grid(row=0, column=1)
        
        # Server log display
        log_frame = tk.Frame(self.root)
        log_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)
        log_frame.grid_rowconfigure(0, weight=1)
        log_frame.grid_columnconfigure(0, weight=1)
        
        tk.Label(log_frame, text="Server Log:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        self.log_display = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            state=tk.DISABLED,
            height=15,
            bg="#f5f5f5",
            fg="#333333"
        )
        self.log_display.grid(row=1, column=0, sticky="nsew")
        
        # Message input frame
        message_frame = tk.Frame(self.root)
        message_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=5)
        message_frame.grid_columnconfigure(0, weight=1)
        
        tk.Label(message_frame, text="Send Message to All Clients:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        input_frame = tk.Frame(message_frame)
        input_frame.grid(row=1, column=0, sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)
        
        self.message_entry = tk.Entry(input_frame, state=tk.DISABLED)
        self.message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.message_entry.bind("<Return>", self.send_server_message)
        
        self.send_btn = tk.Button(input_frame, text="Send", 
                                command=self.send_server_message, state=tk.DISABLED,
                                bg="#2196F3", fg="white")
        self.send_btn.grid(row=0, column=1)
        
        # Status bar
        self.status_label = tk.Label(self.root, text="Server Stopped", 
                                   relief=tk.SUNKEN, anchor=tk.W, bg="#ffcccc")
        self.status_label.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 5))
        
    def log_message(self, message):
        """Log a message to the server display"""
        self.log_display.config(state=tk.NORMAL)
        timestamp = time.strftime("%H:%M:%S")
        self.log_display.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_display.config(state=tk.DISABLED)
        self.log_display.see(tk.END)
        
    def update_users_list(self):
        """Update the users listbox"""
        self.users_listbox.delete(0, tk.END)
        for nickname in self.nicknames:
            self.users_listbox.insert(tk.END, nickname)
            
    def broadcast(self, message, sender_client=None):
        """Send message to all connected clients except sender"""
        for client in self.clients:
            if client != sender_client:
                try:
                    client.send(message)
                except:
                    self.remove_client(client)
    
    def remove_client(self, client):
        """Remove a client from the server"""
        if client in self.clients:
            index = self.clients.index(client)
            self.clients.remove(client)
            nickname = self.nicknames[index]
            self.nicknames.remove(nickname)
            self.broadcast(f"{nickname} left the chat!".encode('utf-8'))
            client.close()
            self.log_message(f"{nickname} disconnected")
            self.root.after(0, self.update_users_list)  # Update UI in main thread
    
    def handle_client(self, client):
        """Handle messages from a client"""
        while self.server_running:
            try:
                message = client.recv(1024)
                if message:
                    self.broadcast(message, client)
                    decoded_message = message.decode('utf-8')
                    self.root.after(0, lambda: self.log_message(f"Message: {decoded_message}"))
                else:
                    self.remove_client(client)
                    break
            except:
                self.remove_client(client)
                break
    
    def receive_connections(self):
        """Accept new client connections"""
        while self.server_running:
            try:
                self.server.settimeout(1.0)  # Set timeout to check server_running periodically
                client, address = self.server.accept()
                self.log_message(f"Connected with {str(address)}")
                
                # Request nickname
                client.send("NICK".encode('utf-8'))
                nickname = client.recv(1024).decode('utf-8')
                
                # Check if nickname is already taken
                if nickname in self.nicknames:
                    client.send("NICK_TAKEN".encode('utf-8'))
                    client.close()
                    continue
                
                self.nicknames.append(nickname)
                self.clients.append(client)
                
                self.log_message(f"Nickname of client is {nickname}")
                self.broadcast(f"{nickname} joined the chat!".encode('utf-8'))
                client.send("Connected to server!".encode('utf-8'))
                
                # Update users list in main thread
                self.root.after(0, self.update_users_list)
                
                # Start handling thread for client
                thread = threading.Thread(target=self.handle_client, args=(client,))
                thread.daemon = True
                thread.start()
                
            except socket.timeout:
                continue  # Check if server is still running
            except Exception as e:
                if self.server_running:
                    self.log_message(f"Error accepting connections: {e}")
                break
    
    def start_server(self):
        """Start the chat server"""
        try:
            self.host = self.host_entry.get()
            self.port = int(self.port_entry.get())
            
            self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server.bind((self.host, self.port))
            self.server.listen()
            
            self.server_running = True
            self.log_message(f"Server started on {self.host}:{self.port}")
            
            # Start connection handler in separate thread
            connection_thread = threading.Thread(target=self.receive_connections)
            connection_thread.daemon = True
            connection_thread.start()
            
            return True
            
        except ValueError:
            messagebox.showerror("Error", "Invalid port number!")
            return False
        except Exception as e:
            messagebox.showerror("Server Error", f"Could not start server:\n{str(e)}")
            return False
    
    def stop_server(self):
        """Stop the chat server"""
        self.server_running = False
        
        # Notify all clients
        if self.clients:
            shutdown_message = "[SERVER] Server is shutting down. Goodbye!"
            self.broadcast(shutdown_message.encode('utf-8'))
        
        # Close all client connections
        for client in self.clients[:]:
            try:
                client.close()
            except:
                pass
        
        # Close server socket
        if self.server:
            try:
                self.server.close()
            except:
                pass
            
        self.clients.clear()
        self.nicknames.clear()
        self.update_users_list()
        self.log_message("Server stopped")
        
    def toggle_server(self):
        """Start or stop the server"""
        if not self.server_running:
            if self.start_server():
                # Update UI
                self.server_btn.config(text="Stop Server", bg="#f44336")
                self.host_entry.config(state=tk.DISABLED)
                self.port_entry.config(state=tk.DISABLED)
                self.message_entry.config(state=tk.NORMAL)
                self.send_btn.config(state=tk.NORMAL)
                self.kick_btn.config(state=tk.NORMAL)
                self.status_label.config(text=f"Server Running on {self.host}:{self.port}", bg="#ccffcc")
                self.message_entry.focus()
        else:
            self.stop_server()
            # Update UI
            self.server_btn.config(text="Start Server", bg="#4CAF50")
            self.host_entry.config(state=tk.NORMAL)
            self.port_entry.config(state=tk.NORMAL)
            self.message_entry.config(state=tk.DISABLED)
            self.send_btn.config(state=tk.DISABLED)
            self.kick_btn.config(state=tk.DISABLED)
            self.status_label.config(text="Server Stopped", bg="#ffcccc")
    
    def send_server_message(self, event=None):
        """Send message from server to all clients"""
        if not self.server_running:
            return
            
        message = self.message_entry.get()
        if message.strip():
            try:
                server_message = f"[SERVER ADMIN]: {message}"
                self.broadcast(server_message.encode('utf-8'))
                self.log_message(f"Admin sent: {message}")
                self.message_entry.delete(0, tk.END)
            except Exception as e:
                self.log_message(f"Error sending message: {str(e)}")
    
    def kick_selected_user(self):
        """Kick the selected user"""
        selection = self.users_listbox.curselection()
        if selection:
            nickname = self.users_listbox.get(selection[0])
            self.kick_user(nickname)
        else:
            messagebox.showwarning("Warning", "Please select a user to kick.")
    
    def kick_user(self, nickname):
        """Kick a user from the server"""
        if nickname in self.nicknames:
            index = self.nicknames.index(nickname)
            client = self.clients[index]
            try:
                client.send("[SERVER] You have been disconnected by admin.".encode('utf-8'))
                self.remove_client(client)
                self.log_message(f"Kicked user: {nickname}")
            except:
                self.remove_client(client)
        else:
            self.log_message(f"User '{nickname}' not found.")
    
    def on_closing(self):
        """Handle window closing"""
        if self.server_running:
            self.stop_server()
        self.root.destroy()
        
    def run(self):
        """Start the server application"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

if __name__ == "__main__":
    server = ChatServerGUI()
    server.run()