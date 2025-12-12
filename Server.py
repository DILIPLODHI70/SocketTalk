import socket
import threading
import time

class ChatServer:
    def __init__(self, host='localhost', port=12345):
        self.host = host
        self.port = port
        self.clients = []
        self.nicknames = []
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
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
            print(f"[SERVER] {nickname} disconnected")
    
    def handle_client(self, client):
        """Handle messages from a client"""
        while True:
            try:
                message = client.recv(1024)
                if message:
                    self.broadcast(message, client)
                else:
                    self.remove_client(client)
                    break
            except:
                self.remove_client(client)
                break
    
    def receive_connections(self):
        """Accept new client connections"""
        while True:
            try:
                client, address = self.server.accept()
                print(f"[SERVER] Connected with {str(address)}")
                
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
                
                print(f"[SERVER] Nickname of client is {nickname}")
                self.broadcast(f"{nickname} joined the chat!".encode('utf-8'))
                client.send("Connected to server!".encode('utf-8'))
                
                # Start handling thread for client
                thread = threading.Thread(target=self.handle_client, args=(client,))
                thread.start()
                
            except Exception as e:
                print(f"[SERVER] Error accepting connections: {e}")
                break
    
    def server_input_handler(self):
        """Handle server admin input for sending messages"""
        print("[SERVER] You can now type messages to send to all clients.")
        print("[SERVER] Type 'quit' to shutdown the server.")
        print("[SERVER] Type 'users' to see connected users.")
        print("[SERVER] Type 'kick <nickname>' to disconnect a user.")
        
        while True:
            try:
                message = input()
                
                if message.lower() == 'quit':
                    print("[SERVER] Shutting down server...")
                    self.shutdown_server()
                    break
                elif message.lower() == 'users':
                    print(f"[SERVER] Connected users: {', '.join(self.nicknames)}")
                elif message.lower().startswith('kick '):
                    nickname = message[5:].strip()
                    self.kick_user(nickname)
                elif message.strip():
                    # Send server message to all clients
                    server_message = f"[SERVER ADMIN]: {message}"
                    self.broadcast(server_message.encode('utf-8'))
                    print(f"[SERVER] Sent: {message}")
                    
            except Exception as e:
                print(f"[SERVER] Input error: {e}")
                break
    
    def kick_user(self, nickname):
        """Kick a user from the server"""
        if nickname in self.nicknames:
            index = self.nicknames.index(nickname)
            client = self.clients[index]
            try:
                client.send("[SERVER] You have been disconnected by admin.".encode('utf-8'))
                self.remove_client(client)
                print(f"[SERVER] Kicked user: {nickname}")
            except:
                self.remove_client(client)
        else:
            print(f"[SERVER] User '{nickname}' not found.")
    
    def shutdown_server(self):
        """Shutdown the server gracefully"""
        # Notify all clients
        shutdown_message = "[SERVER] Server is shutting down. Goodbye!"
        self.broadcast(shutdown_message.encode('utf-8'))
        
        # Close all client connections
        for client in self.clients[:]:  # Create a copy of the list
            try:
                client.close()
            except:
                pass
        
        # Close server socket
        try:
            self.server.close()
        except:
            pass
    
    def start_server(self):
        """Start the chat server"""
        try:
            self.server.bind((self.host, self.port))
            self.server.listen()
            print(f"[SERVER] Server is listening on {self.host}:{self.port}")
            print("[SERVER] Waiting for connections...")
            
            # Start server input handler in a separate thread
            input_thread = threading.Thread(target=self.server_input_handler)
            input_thread.daemon = True
            input_thread.start()
            
            self.receive_connections()
            
        except Exception as e:
            print(f"[SERVER] Error starting server: {e}")
        finally:
            self.server.close()

if __name__ == "__main__":
    server = ChatServer()
    try:
        server.start_server()
    except KeyboardInterrupt:
        print("\n[SERVER] Server shutting down...")
        server.server.close()