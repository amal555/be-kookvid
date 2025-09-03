from collections import defaultdict
from typing import Set, Dict, List, Optional
import threading
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

class PresenceTracker:
    """
    Tracks online users across different channels/groups.
    Thread-safe for use with Django Channels consumers.
    """
    def __init__(self):
        # Maps user_id to set of channel names
        self.users: Dict[str, Set[str]] = defaultdict(set)
        self._lock = threading.RLock()  # Reentrant lock for thread safety

    def user_connected(self, user_id: str, channel_name: str) -> bool:
        """
        Add a user's channel to the online list.
        Returns True if this is the first connection for the user, False otherwise.
        """
        with self._lock:
            self.users[user_id].add(channel_name)
            return len(self.users[user_id]) == 1  # Return True if first connection

    def user_disconnected(self, user_id: str, channel_name: str) -> bool:
        """
        Remove a user's channel from online list.
        Returns True if the user went offline, False if they still have other connections.
        """
        with self._lock:
            if user_id in self.users:
                self.users[user_id].discard(channel_name)
                if not self.users[user_id]:
                    del self.users[user_id]
                    return True  # User went offline
            return False  # User still has other connections

    def is_online(self, user_id: str) -> bool:
        """Check if a user is currently online"""
        with self._lock:
            return user_id in self.users

    def get_online_users(self) -> List[str]:
        """Get list of all online user IDs"""
        with self._lock:
            return list(self.users.keys())
            
    def get_user_channels(self, user_id: str) -> List[str]:
        """Get all channel names for a specific user"""
        with self._lock:
            return list(self.users.get(user_id, set()))
            
    def get_online_count(self) -> int:
        """Get total number of online users"""
        with self._lock:
            return len(self.users)
            
    def clear(self) -> None:
        """Clear all online users (for testing/cleanup)"""
        with self._lock:
            self.users.clear()

# Singleton instance
presence = PresenceTracker()
