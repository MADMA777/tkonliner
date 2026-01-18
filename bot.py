import json
import time
import threading
import websocket
import requests
import sys
import os

class SimpleOnliner:
    def __init__(self):
        self.config = self.load_config()
        self.tokens = []
    
    def load_config(self):
        """Load simple config"""
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            return config
        except:
            # Default config
            default_config = {
                "status": "online",
                "custom_text": "Playing walter commands",
                "website": "https://discord.gg/kohinoor",
                "details": "walter commands"
            }
            with open("config.json", "w") as f:
                json.dump(default_config, f, indent=2)
            return default_config
    
    def load_tokens(self):
        """Load tokens from tokens.txt"""
        try:
            with open("tokens.txt", "r") as f:
                self.tokens = [line.strip() for line in f if line.strip()]
            return len(self.tokens)
        except:
            print("[ERROR] tokens.txt not found!")
            return 0
    
    def keep_online(self, token):
        """Keep one token online with proper heartbeat"""
        while True:
            try:
                ws = websocket.WebSocket()
                ws.connect("wss://gateway.discord.gg/?encoding=json&v=9", timeout=10)
                
                # Get heartbeat interval
                hello_msg = ws.recv()
                hello_data = json.loads(hello_msg)
                
                if hello_data["op"] == 10:  # Hello OP code
                    heartbeat_interval = hello_data["d"]["heartbeat_interval"] / 1000
                    
                    # Send Identify
                    identify = {
                        "op": 2,
                        "d": {
                            "token": token,
                            "properties": {
                                "$os": sys.platform,
                                "$browser": "Chrome",
                                "$device": "PC"
                            },
                            "presence": {
                                "status": self.config["status"],
                                "since": 0,
                                "activities": [{
                                    "name": self.config["custom_text"],
                                    "type": 0,
                                    "details": self.config["details"],
                                    "state": self.config["website"]
                                }],
                                "afk": False
                            }
                        }
                    }
                    
                    ws.send(json.dumps(identify))
                    print(f"[✓] Online | {token[:20]}...")
                    
                    last_heartbeat = time.time()
                    sequence = None
                    
                    # Main loop for heartbeats
                    while True:
                        try:
                            # Receive messages
                            if ws.connected:
                                try:
                                    msg = ws.recv()
                                    if msg:
                                        data = json.loads(msg)
                                        
                                        # Update sequence
                                        if data.get("s"):
                                            sequence = data["s"]
                                        
                                        # Heartbeat request
                                        if data["op"] == 1:
                                            heartbeat_response = {
                                                "op": 1,
                                                "d": sequence
                                            }
                                            ws.send(json.dumps(heartbeat_response))
                                            last_heartbeat = time.time()
                                            # print(f"[HB] Sent heartbeat for {token[:10]}...")
                                        
                                        # Reconnect request
                                        elif data["op"] == 7:
                                            print(f"[!] Reconnect requested for {token[:20]}...")
                                            break
                                        
                                        # Invalid session
                                        elif data["op"] == 9:
                                            print(f"[!] Invalid session for {token[:20]}...")
                                            time.sleep(5)
                                            break
                                    
                                except websocket.WebSocketTimeoutException:
                                    pass
                                except Exception as e:
                                    if "timed out" not in str(e):
                                        print(f"[ERROR] Receiving: {token[:20]}... - {e}")
                            
                            # Send heartbeat at regular intervals
                            current_time = time.time()
                            if current_time - last_heartbeat > heartbeat_interval:
                                heartbeat_data = {
                                    "op": 1,
                                    "d": sequence
                                }
                                ws.send(json.dumps(heartbeat_data))
                                last_heartbeat = current_time
                            
                            time.sleep(1)
                            
                        except websocket.WebSocketConnectionClosedException:
                            print(f"[!] Connection closed for {token[:20]}...")
                            break
                        except Exception as e:
                            print(f"[ERROR] In loop: {token[:20]}... - {e}")
                            break
                    
                    ws.close()
                    
            except Exception as e:
                print(f"[ERROR] Connection failed: {token[:20]}... - {e}")
            
            # Reconnect after delay
            print(f"[↻] Reconnecting {token[:20]}... in 5 seconds")
            time.sleep(5)
    
    def start(self):
        """Start everything"""
        print("\n" + "="*50)
        print("       DISCORD TOKEN ONLINER v2.0")
        print("           WITH HEARTBEAT SYSTEM")
        print("="*50)
        
        # Load tokens
        count = self.load_tokens()
        if count == 0:
            print("[!] Please add tokens to tokens.txt")
            return
        
        print(f"[+] Found {count} tokens")
        print("[+] Starting heartbeat system...")
        print("[!] Press Ctrl+C to stop\n")
        
        # Start threads
        threads = []
        for token in self.tokens:
            t = threading.Thread(target=self.keep_online, args=(token,), daemon=True)
            t.start()
            threads.append(t)
            time.sleep(0.5)
        
        # Monitor
        try:
            online_count = 0
            while True:
                # Check active connections (simple count)
                online_count = sum(1 for t in threads if t.is_alive())
                print(f"[STATUS] {online_count}/{count} tokens online | {time.strftime('%H:%M:%S')}", end="\r")
                time.sleep(2)
                
                # Restart dead threads
                for i, t in enumerate(threads):
                    if not t.is_alive():
                        print(f"\n[!] Restarting thread for token {i+1}")
                        new_t = threading.Thread(target=self.keep_online, args=(self.tokens[i],), daemon=True)
                        new_t.start()
                        threads[i] = new_t
                        
        except KeyboardInterrupt:
            print("\n\n[!] Shutting down...")
            print("[+] All connections closed")

# Run
if __name__ == "__main__":
    onliner = SimpleOnliner()
    onliner.start()