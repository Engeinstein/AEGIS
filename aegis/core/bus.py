import asyncio
import json
from typing import Dict, List, Callable, Any, Optional
from datetime import datetime


class EventBus:
    """
    Asynchronous in-process and distributed message bus.
    Facilitates decoupled real-time event broadcasting between layers.
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], Any]]] = {}

    def subscribe(self, topic: str, handler: Callable[[Dict[str, Any]], Any]):
        """Registers an async or sync callback for a topic."""
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Callable[[Dict[str, Any]], Any]):
        """Unregisters a callback."""
        if topic in self._subscribers and handler in self._subscribers[topic]:
            self._subscribers[topic].remove(handler)

    async def publish(self, topic: str, payload: Dict[str, Any]):
        """Publishes an event payload to all subscribed handlers asynchronously."""
        if topic not in self._subscribers:
            return

        tasks = []
        for handler in self._subscribers[topic]:
            if asyncio.iscoroutinefunction(handler):
                tasks.append(asyncio.create_task(handler(payload)))
            else:
                try:
                    handler(payload)
                except Exception as e:
                    print(f"Error in sync event bus handler on {topic}: {e}")

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


# Global event bus singleton
bus = EventBus()
