from fastapi import WebSocket
from typing import Dict

class ConnectionManager:
    def __init__(self):
        # order_id → list of connected websockets
        # Multiple people can track same order (customer + restaurant)
        self.active_connections: Dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, order_id: str):
        await websocket.accept()
        if order_id not in self.active_connections:
            self.active_connections[order_id] = []
        self.active_connections[order_id].append(websocket)
        print(f"WebSocket connected for order: {order_id}")

    def disconnect(self, websocket: WebSocket, order_id: str):
        if order_id in self.active_connections:
            self.active_connections[order_id].remove(websocket)
            if not self.active_connections[order_id]:
                del self.active_connections[order_id]
        print(f"WebSocket disconnected for order: {order_id}")

    async def send_to_order(self, order_id: str, message: dict):
        """Push message to all clients watching this order."""
        if order_id not in self.active_connections:
            return
        import json
        disconnected = []
        for websocket in self.active_connections[order_id]:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception:
                disconnected.append(websocket)

        # Clean up broken connections
        for ws in disconnected:
            self.active_connections[order_id].remove(ws)


# Single instance shared across the app
manager = ConnectionManager()