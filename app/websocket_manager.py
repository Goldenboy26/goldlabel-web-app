"""
WebSocket Manager for Real-time Communication

This module handles WebSocket connections for real-time features including:
- Active user tracking
- Real-time notifications
- Dashboard updates
"""

import json
import asyncio
from typing import Dict, List, Set, Optional
from datetime import datetime, timedelta
import logging

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, crud

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and real-time communication."""

    def __init__(self):
        # Active connections: {user_id: {websocket_id: websocket}}
        self.active_connections: Dict[int, Dict[str, WebSocket]] = {}
        # Connection metadata: {websocket_id: {"user_id": int, "username": str, "connected_at": datetime}}
        self.connection_metadata: Dict[str, Dict] = {}
        # Notification subscribers: {user_id: set of websocket_ids}
        self.notification_subscribers: Dict[int, Set[str]] = {}

    async def connect(self, websocket: WebSocket, user: models.User) -> str:
        """Connect a new WebSocket for a user."""
        await websocket.accept()

        # Generate unique connection ID
        connection_id = f"{user.id}_{id(websocket)}_{datetime.utcnow().timestamp()}"

        # Store connection
        if user.id not in self.active_connections:
            self.active_connections[user.id] = {}
        self.active_connections[user.id][connection_id] = websocket

        # Store metadata
        self.connection_metadata[connection_id] = {
            "user_id": user.id,
            "username": user.username,
            "connected_at": datetime.utcnow(),
            "last_activity": datetime.utcnow()
        }

        logger.info(f"User {user.username} connected with ID {connection_id}")

        # Broadcast user status update
        await self.broadcast_user_status(user.id, "online")

        return connection_id

    def disconnect(self, connection_id: str):
        """Disconnect a WebSocket connection."""
        if connection_id in self.connection_metadata:
            metadata = self.connection_metadata[connection_id]
            user_id = metadata["user_id"]
            username = metadata["username"]

            # Remove connection
            if user_id in self.active_connections and connection_id in self.active_connections[user_id]:
                del self.active_connections[user_id][connection_id]

            # Clean up empty user connections
            if user_id in self.active_connections and not self.active_connections[user_id]:
                del self.active_connections[user_id]

            # Clean up metadata
            del self.connection_metadata[connection_id]

            # Remove from notification subscribers
            if user_id in self.notification_subscribers and connection_id in self.notification_subscribers[user_id]:
                self.notification_subscribers[user_id].remove(connection_id)

            logger.info(f"User {username} disconnected (ID: {connection_id})")

            # Broadcast offline status (async)
            asyncio.create_task(self.broadcast_user_status(user_id, "offline"))

    async def send_personal_message(self, message: dict, user_id: int):
        """Send a message to all connections of a specific user."""
        if user_id in self.active_connections:
            for connection_id, websocket in self.active_connections[user_id].items():
                try:
                    await websocket.send_json(message)
                    # Update last activity
                    if connection_id in self.connection_metadata:
                        self.connection_metadata[connection_id]["last_activity"] = datetime.utcnow()
                except Exception as e:
                    logger.error(f"Failed to send message to user {user_id}, connection {connection_id}: {e}")
                    # Remove broken connection
                    self.disconnect(connection_id)

    async def broadcast(self, message: dict, exclude_user_id: Optional[int] = None):
        """Broadcast a message to all connected users except optionally excluded user."""
        for user_id, connections in self.active_connections.items():
            if exclude_user_id and user_id == exclude_user_id:
                continue

            for connection_id, websocket in connections.items():
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to broadcast to user {user_id}, connection {connection_id}: {e}")
                    self.disconnect(connection_id)

    async def broadcast_to_role(self, message: dict, role_name: str):
        """Broadcast a message to all users with a specific role."""
        # This would require role checking - simplified version
        await self.broadcast(message)

    async def broadcast_user_status(self, user_id: int, status: str):
        """Broadcast user online/offline status."""
        # Get user info
        db = next(get_db())
        user = crud.get_user(db, user_id)
        db.close()

        if user:
            message = {
                "type": "user_status",
                "user_id": user_id,
                "username": user.username,
                "status": status,
                "timestamp": datetime.utcnow().isoformat()
            }
            await self.broadcast(message)

    async def send_notification(self, user_id: int, notification: dict):
        """Send a notification to a specific user."""
        message = {
            "type": "notification",
            "data": notification,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.send_personal_message(message, user_id)

    async def broadcast_notification(self, notification: dict, exclude_user_id: Optional[int] = None):
        """Broadcast a notification to all users."""
        message = {
            "type": "notification",
            "data": notification,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast(message, exclude_user_id)

    def get_active_users(self) -> List[Dict]:
        """Get list of currently active users."""
        active_users = []
        for user_id, connections in self.active_connections.items():
            if connections:  # Has active connections
                # Get metadata from first connection
                connection_id = next(iter(connections.keys()))
                metadata = self.connection_metadata.get(connection_id, {})
                active_users.append({
                    "user_id": user_id,
                    "username": metadata.get("username", "Unknown"),
                    "connected_at": metadata.get("connected_at"),
                    "last_activity": metadata.get("last_activity"),
                    "connection_count": len(connections)
                })
        return active_users

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return sum(len(connections) for connections in self.active_connections.values())

    def get_user_count(self) -> int:
        """Get number of users with active connections."""
        return len(self.active_connections)

    async def cleanup_inactive_connections(self, max_inactive_minutes: int = 30):
        """Clean up connections that haven't had activity for too long."""
        current_time = datetime.utcnow()
        to_remove = []

        for connection_id, metadata in self.connection_metadata.items():
            last_activity = metadata.get("last_activity")
            if last_activity and (current_time - last_activity) > timedelta(minutes=max_inactive_minutes):
                to_remove.append(connection_id)

        for connection_id in to_remove:
            logger.info(f"Cleaning up inactive connection: {connection_id}")
            self.disconnect(connection_id)

    def subscribe_notifications(self, connection_id: str, user_id: int):
        """Subscribe a connection to notifications."""
        if user_id not in self.notification_subscribers:
            self.notification_subscribers[user_id] = set()
        self.notification_subscribers[user_id].add(connection_id)

    def unsubscribe_notifications(self, connection_id: str, user_id: int):
        """Unsubscribe a connection from notifications."""
        if user_id in self.notification_subscribers:
            self.notification_subscribers[user_id].discard(connection_id)
            if not self.notification_subscribers[user_id]:
                del self.notification_subscribers[user_id]


# Global connection manager instance
manager = ConnectionManager()


async def notify_user_registration(new_user: models.User):
    """Notify admins when a new user registers."""
    db = next(get_db())
    admin_users = db.query(models.User).join(models.User.roles).filter(models.Role.name == "admin").all()
    db.close()

    notification = {
        "title": "New User Registration",
        "message": f"User '{new_user.username}' has registered",
        "type": "user_registration",
        "user_id": new_user.id,
        "timestamp": datetime.utcnow().isoformat()
    }

    for admin in admin_users:
        await manager.send_notification(admin.id, notification)


async def notify_user_login(user: models.User):
    """Notify when a user logs in."""
    notification = {
        "title": "User Login",
        "message": f"User '{user.username}' logged in",
        "type": "user_login",
        "user_id": user.id,
        "timestamp": datetime.utcnow().isoformat()
    }

    # Send to all admins
    await manager.broadcast_to_role(notification, "admin")


async def cleanup_task():
    """Background task to clean up inactive connections."""
    while True:
        await asyncio.sleep(300)  # Run every 5 minutes
        await manager.cleanup_inactive_connections()
