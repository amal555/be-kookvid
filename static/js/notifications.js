class NotificationManager {
    constructor() {
        this.socket = null;
        this.notificationCallback = null;
        this.notificationCountCallback = null;
        this.retryCount = 0;
        this.maxRetries = 5;
        this.retryDelay = 3000; // 3 seconds
        this.connected = false;
        this.messageQueue = [];
        
        // Initialize WebSocket connection
        this.initializeWebSocket();
        
        // Set up beforeunload handler to close the connection properly
        window.addEventListener('beforeunload', () => {
            if (this.socket) {
                this.socket.close();
            }
        });
    }
    
    /**
     * Get WebSocket URL
     */
    getWebSocketUrl() {
        // For development, use the Django dev server's WebSocket endpoint
        const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        
        // In development, use localhost:8000 for WebSockets regardless of the frontend port
        let host = '127.0.0.1:8001';
        
        // In production, you might want to use the same host as the page
        if (process.env.NODE_ENV === 'production') {
            host = window.location.host;
        }
        
        return `${protocol}${host}/ws/notifications/`;
    }
    
    /**
     * Initialize WebSocket connection
     */
    initializeWebSocket() {
        const wsUrl = this.getWebSocketUrl();
        console.log('Connecting to WebSocket at:', wsUrl);
        
        try {
            this.socket = new WebSocket(wsUrl);
            
            this.socket.onopen = () => {
                console.log('WebSocket connection established');
                this.connected = true;
                this.retryCount = 0; // Reset retry count on successful connection
                
                // Process any queued messages
                this.processMessageQueue();
                
                // Send authentication token if available
                this.authenticate();
            };
            
            this.socket.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleIncomingMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };
            
            this.socket.onclose = (event) => {
                console.log('WebSocket connection closed:', event);
                this.connected = false;
                this.scheduleReconnect();
            };
            
            this.socket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.connected = false;
            };
            
        } catch (error) {
            console.error('Error initializing WebSocket:', error);
            this.scheduleReconnect();
        }
    }
    
    /**
     * Schedule reconnection attempt
     */
    scheduleReconnect() {
        if (this.retryCount < this.maxRetries) {
            this.retryCount++;
            const delay = this.retryDelay * this.retryCount; // Exponential backoff
            console.log(`Reconnecting in ${delay/1000} seconds... (Attempt ${this.retryCount}/${this.maxRetries})`);
            
            setTimeout(() => {
                this.initializeWebSocket();
            }, delay);
        } else {
            console.error('Max reconnection attempts reached. Please refresh the page to try again.');
        }
    }
    
    /**
     * Send authentication token to the server
     */
    authenticate() {
        const token = this.getAuthToken();
        if (token) {
            this.sendMessage({
                type: 'authenticate',
                token: token
            });
        }
    }
    
    /**
     * Get authentication token from cookies or localStorage
     */
    getAuthToken() {
        // Try to get from localStorage
        let token = localStorage.getItem('auth_token');
        
        // If not in localStorage, try to get from cookies
        if (!token) {
            const match = document.cookie.match(/auth_token=([^;]+)/);
            if (match) {
                token = match[1];
                // Store in localStorage for future use
                localStorage.setItem('auth_token', token);
            }
        }
        
        return token;
    }
    
    /**
     * Send a message through the WebSocket
     * @param {Object} message - The message to send
     */
    sendMessage(message) {
        if (this.connected && this.socket && this.socket.readyState === WebSocket.OPEN) {
            try {
                this.socket.send(JSON.stringify(message));
            } catch (error) {
                console.error('Error sending WebSocket message:', error);
            }
        } else {
            // Queue the message if not connected
            this.messageQueue.push(message);
            console.log('WebSocket not connected, queuing message');
        }
    }
    
    /**
     * Process any queued messages
     */
    processMessageQueue() {
        while (this.messageQueue.length > 0 && this.connected) {
            const message = this.messageQueue.shift();
            this.sendMessage(message);
        }
    }
    
    /**
     * Handle incoming WebSocket messages
     * @param {Object} data - The parsed message data
     */
    handleIncomingMessage(data) {
        if (!data || !data.type) return;
        
        switch (data.type) {
            case 'notification':
                this.handleNewNotification(data.notification);
                break;
            case 'notification_count':
                this.handleNotificationCount(data.count);
                break;
            case 'error':
                console.error('WebSocket error:', data.message);
                break;
            default:
                console.log('Received unknown message type:', data.type, data);
        }
    }
    
    /**
     * Handle a new notification
     * @param {Object} notification - The notification data
     */
    handleNewNotification(notification) {
        console.log('New notification:', notification);
        
        // Update UI with the new notification
        if (this.notificationCallback && typeof this.notificationCallback === 'function') {
            this.notificationCallback(notification);
        }
        
        // Update notification count
        this.updateNotificationCount();
        
        // Show a notification to the user
        this.showDesktopNotification(notification);
    }
    
    /**
     * Update the notification count in the UI
     */
    updateNotificationCount() {
        // You can implement an API call to get the latest count or use the WebSocket
        // For now, we'll just trigger a callback if it exists
        if (this.notificationCountCallback && typeof this.notificationCountCallback === 'function') {
            // This would typically be an API call to get the latest count
            // For now, we'll just increment the count by 1
            this.notificationCountCallback('increment');
        }
    }
    
    /**
     * Show a desktop notification
     * @param {Object} notification - The notification data
     */
    showDesktopNotification(notification) {
        // Check if the browser supports notifications
        if (!('Notification' in window)) {
            console.log('This browser does not support desktop notifications');
            return;
        }
        
        // Check if notification permissions have been granted
        if (Notification.permission === 'granted') {
            this.createNotification(notification);
        } 
        // Otherwise, ask the user for permission
        else if (Notification.permission !== 'denied') {
            Notification.requestPermission().then(permission => {
                if (permission === 'granted') {
                    this.createNotification(notification);
                }
            });
        }
    }
    
    /**
     * Create and show a desktop notification
     * @param {Object} notification - The notification data
     */
    createNotification(notification) {
        const title = 'New Notification';
        const options = {
            body: notification.message,
            icon: notification.sender_avatar || '/static/images/logo.png',
            tag: `notification-${notification.id}`,
            data: notification,
            // You can add more options like 'vibrate', 'sound', etc.
        };
        
        const n = new Notification(title, options);
        
        // Handle click on the notification
        n.onclick = (event) => {
            event.preventDefault();
            window.focus();
            // You can add custom behavior when the notification is clicked
            // For example, navigate to a specific page
            if (notification.related_video) {
                window.location.href = `/videos/${notification.related_video.id}/`;
            } else if (notification.sender) {
                window.location.href = `/profile/${notification.sender.username}/`;
            }
            n.close();
        };
    }
    
    /**
     * Mark a notification as read
     * @param {string} notificationId - The ID of the notification to mark as read
     */
    markAsRead(notificationId) {
        this.sendMessage({
            type: 'mark_as_read',
            notification_id: notificationId
        });
    }
    
    /**
     * Mark all notifications as read
     */
    markAllAsRead() {
        this.sendMessage({
            type: 'mark_all_read'
        });
    }
    
    /**
     * Set a callback for new notifications
     * @param {Function} callback - The callback function
     */
    onNotification(callback) {
        this.notificationCallback = callback;
    }
    
    /**
     * Set a callback for notification count updates
     * @param {Function} callback - The callback function
     */
    onNotificationCount(callback) {
        this.notificationCountCallback = callback;
    }
}

// Create a singleton instance
const notificationManager = new NotificationManager();

// Export the instance
export default notificationManager;
