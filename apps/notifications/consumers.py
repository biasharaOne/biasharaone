import json
from channels.generic.websocket import AsyncWebsocketConsumer


class NotificationConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time notifications.
    Clients connect to /ws/notifications/
    """
    async def connect(self):
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()
            return

        # Join a private group for this specific user
        self.group_name = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        
        # If the user is a staff/admin, they might also join a tenant group for shared events
        if self.user.tenant_id:
            await self.channel_layer.group_add(f"tenant_{self.user.tenant_id}", self.channel_name)

        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
        
        if hasattr(self, "user") and self.user.tenant_id:
            await self.channel_layer.group_discard(f"tenant_{self.user.tenant_id}", self.channel_name)

    async def receive(self, text_data):
        """Handle incoming messages from the client (if any)."""
        pass

    async def notification_message(self, event):
        """
        Handler for messages called 'notification.message' in the channel layer.
        Sends the data to the client's WebSocket.
        """
        await self.send(text_data=json.dumps(event))
