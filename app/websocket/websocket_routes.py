import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.websocket.connection_manager import manager
from app.websocket.pubsub_listener import listen_order_events, listen_location_events

router = APIRouter(prefix="/ws", tags=["WebSocket"])


@router.websocket("/order/{order_id}")
async def order_tracking(websocket: WebSocket, order_id: str):
    """
    Customer connects here to track their order status.
    Stays alive until order is delivered or cancelled.

    Frontend connects like:
    const ws = new WebSocket("ws://localhost:8000/ws/order/ORDER_ID")
    """
    await manager.connect(websocket, order_id)

    # Start both listeners as background tasks
    order_task    = asyncio.create_task(listen_order_events(order_id))
    location_task = asyncio.create_task(listen_location_events(order_id))

    try:
        # Keep connection alive — wait for client to disconnect
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(websocket, order_id)
        order_task.cancel()
        location_task.cancel()
        print(f"Client disconnected from order: {order_id}")


@router.websocket("/restaurant/{restaurant_id}")
async def restaurant_dashboard(websocket: WebSocket, restaurant_id: str):
    """
    Restaurant connects here to get live incoming order notifications.

    Frontend connects like:
    const ws = new WebSocket("ws://localhost:8000/ws/restaurant/RESTAURANT_ID")
    """
    await manager.connect(websocket, f"restaurant:{restaurant_id}")

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, f"restaurant:{restaurant_id}")
        print(f"Restaurant disconnected: {restaurant_id}")