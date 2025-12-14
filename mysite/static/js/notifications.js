/**
 * Real-time WebSocket notification client
 * Handles:
 * - Connecting to the WebSocket server
 * - Receiving real-time notifications
 * - Updating the notification bell counter
 * - Displaying notifications in the dashboard
 * - Handling connection state and reconnection
 */

class NotificationClient {
  constructor(options = {}) {
    this.options = {
      reconnectInterval: options.reconnectInterval || 3000,
      maxReconnectAttempts: options.maxReconnectAttempts || 10,
      debug: options.debug || false,
      notificationContainer: options.notificationContainer || '.notifications',
      bellSelector: options.bellSelector || '[data-notification-bell]',
      ...options
    };

    this.ws = null;
    this.reconnectAttempts = 0;
    this.isConnecting = false;
    this.isManualClose = false;
    this.notificationQueue = [];
    
    // Get protocol (ws for http, wss for https)
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    this.wsUrl = `${protocol}//${window.location.host}/ws/notifications/`;
    
    this.log(`NotificationClient initialized with URL: ${this.wsUrl}`);
  }

  /**
   * Connect to the WebSocket server
   */
  connect() {
    if (this.isConnecting || this.ws?.readyState === WebSocket.OPEN) {
      return;
    }

    this.isConnecting = true;
    this.isManualClose = false;

    try {
      this.ws = new WebSocket(this.wsUrl);

      this.ws.onopen = () => this.onOpen();
      this.ws.onmessage = (event) => this.onMessage(event);
      this.ws.onerror = (event) => this.onError(event);
      this.ws.onclose = () => this.onClose();
    } catch (error) {
      this.log(`WebSocket connection error: ${error.message}`, 'error');
      this.isConnecting = false;
      this.scheduleReconnect();
    }
  }

  /**
   * Disconnect from the WebSocket server
   */
  disconnect() {
    this.isManualClose = true;
    if (this.ws) {
      this.ws.close();
    }
  }

  /**
   * Handle WebSocket open event
   */
  onOpen() {
    this.log('WebSocket connected');
    this.isConnecting = false;
    this.reconnectAttempts = 0;
    
    // Show connection indicator
    this.showConnectionStatus('connected');
    
    // Process any queued notifications
    this.processNotificationQueue();
  }

  /**
   * Handle incoming WebSocket message
   */
  onMessage(event) {
    try {
      const data = JSON.parse(event.data);
      this.log(`Message received: ${data.type}`, 'info');

      switch (data.type) {
        case 'notification_created':
          this.handleNotificationCreated(data);
          break;
        case 'notification_count_update':
          this.handleNotificationCountUpdate(data);
          break;
        default:
          this.log(`Unknown message type: ${data.type}`, 'warn');
      }
    } catch (error) {
      this.log(`Error parsing message: ${error.message}`, 'error');
    }
  }

  /**
   * Handle new notification event
   */
  handleNotificationCreated(data) {
    const { notification_id, title, message, notification_type, unread_count } = data;
    
    this.log(`New notification: ${title}`, 'info');
    
    // Queue notification for display
    this.notificationQueue.push({
      id: notification_id,
      title,
      message,
      type: notification_type,
      timestamp: new Date()
    });

    // Add to dashboard if container exists
    this.displayNotification(data);
    
    // Update bell counter
    this.updateBellCounter(unread_count);
    
    // Show browser notification if permission granted
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification(title, {
        body: message,
        icon: '/static/img/notification-icon.png'
      });
    }

    // Play notification sound (optional)
    this.playNotificationSound();
  }

  /**
   * Handle notification count update
   */
  handleNotificationCountUpdate(data) {
    const { unread_count } = data;
    this.log(`Updating notification count: ${unread_count}`, 'info');
    this.updateBellCounter(unread_count);
  }

  /**
   * Display notification in the dashboard
   */
  displayNotification(data) {
    const container = document.querySelector(this.options.notificationContainer);
    if (!container) {
      this.log('Notification container not found', 'warn');
      return;
    }

    const { notification_id, title, message, notification_type } = data;

    // Create notification element
    const notifElement = document.createElement('div');
    notifElement.className = 'notification';
    notifElement.role = 'listitem';
    notifElement.setAttribute('data-notification-id', notification_id);
    notifElement.innerHTML = `
      <div style="width:36px;height:36px;border-radius:6px;background:#111;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
        <span style="font-size:18px;">🔔</span>
      </div>
      <div style="flex:1;">
        <div style="font-weight:700;">${this.escapeHtml(title)}</div>
        <div class="muted" style="margin-top:6px;font-size:0.9rem;">${this.escapeHtml(message)}</div>
      </div>
      <div class="time">just now</div>
      <button class="notification-close" data-notification-id="${notification_id}" style="background:none;border:none;color:#999;cursor:pointer;padding:0;margin-left:8px;">×</button>
    `;

    // Insert at the top of the container
    const emptyState = container.querySelector('.muted');
    if (emptyState) {
      emptyState.remove();
    }

    container.insertBefore(notifElement, container.firstChild);

    // Add close handler
    const closeBtn = notifElement.querySelector('.notification-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        notifElement.remove();
        this.markNotificationRead(notification_id);
      });
    }

    // Auto-remove old notifications (keep only 10)
    const notifications = container.querySelectorAll('.notification');
    if (notifications.length > 10) {
      for (let i = 10; i < notifications.length; i++) {
        notifications[i].remove();
      }
    }
  }

  /**
   * Update the notification bell counter
   */
  updateBellCounter(count) {
    const bellElements = document.querySelectorAll(this.options.bellSelector);
    
    bellElements.forEach(bell => {
      // Find or create counter element
      let counter = bell.querySelector('[data-unread-count]');
      
      if (!counter) {
        counter = document.createElement('span');
        counter.setAttribute('data-unread-count', '');
        counter.style.cssText = `
          position: absolute;
          top: -5px;
          right: -8px;
          background: #c62828;
          color: white;
          border-radius: 50%;
          width: 20px;
          height: 20px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: bold;
          pointer-events: none;
        `;
        
        // Make bell container position relative if needed
        if (getComputedStyle(bell).position === 'static') {
          bell.style.position = 'relative';
        }
        
        bell.appendChild(counter);
      }
      
      // Update counter text
      if (count > 0) {
        counter.textContent = count > 99 ? '99+' : count;
        counter.style.display = 'flex';
      } else {
        counter.style.display = 'none';
      }
    });
  }

  /**
   * Mark a notification as read
   */
  markNotificationRead(notificationId) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.log('WebSocket not connected, cannot mark as read', 'warn');
      return;
    }

    this.ws.send(JSON.stringify({
      type: 'mark_as_read',
      notification_id: notificationId
    }));
  }

  /**
   * Request current notification count
   */
  requestNotificationCount() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.log('WebSocket not connected, cannot request count', 'warn');
      return;
    }

    this.ws.send(JSON.stringify({
      type: 'get_count'
    }));
  }

  /**
   * Handle WebSocket error
   */
  onError(event) {
    this.log(`WebSocket error: ${event.message || 'Unknown error'}`, 'error');
  }

  /**
   * Handle WebSocket close event
   */
  onClose() {
    this.log('WebSocket disconnected');
    this.isConnecting = false;
    this.showConnectionStatus('disconnected');

    // Attempt to reconnect unless manually closed
    if (!this.isManualClose) {
      this.scheduleReconnect();
    }
  }

  /**
   * Schedule a reconnection attempt
   */
  scheduleReconnect() {
    if (this.reconnectAttempts >= this.options.maxReconnectAttempts) {
      this.log('Max reconnection attempts reached', 'error');
      this.showConnectionStatus('failed');
      return;
    }

    this.reconnectAttempts++;
    const delay = this.options.reconnectInterval * Math.pow(1.5, this.reconnectAttempts - 1);
    
    this.log(`Reconnecting in ${Math.round(delay / 1000)}s (attempt ${this.reconnectAttempts})`);
    
    setTimeout(() => {
      if (!this.isManualClose) {
        this.connect();
      }
    }, delay);
  }

  /**
   * Process queued notifications
   */
  processNotificationQueue() {
    while (this.notificationQueue.length > 0) {
      const notification = this.notificationQueue.shift();
      this.log(`Processing queued notification: ${notification.title}`);
    }
  }

  /**
   * Play notification sound
   */
  playNotificationSound() {
    try {
      // Create a simple beep sound using Web Audio API
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();

      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);

      oscillator.frequency.value = 800;
      oscillator.type = 'sine';

      gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);

      oscillator.start(audioContext.currentTime);
      oscillator.stop(audioContext.currentTime + 0.2);
    } catch (error) {
      this.log(`Could not play notification sound: ${error.message}`, 'warn');
    }
  }

  /**
   * Show connection status indicator
   */
  showConnectionStatus(status) {
    const indicator = document.querySelector('[data-connection-status]');
    if (indicator) {
      indicator.setAttribute('data-connection-status', status);
      indicator.title = `Connection: ${status}`;
    }
  }

  /**
   * Utility: Escape HTML to prevent XSS
   */
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  /**
   * Utility: Console logging with prefix
   */
  log(message, level = 'log') {
    if (!this.options.debug && level === 'log') {
      return;
    }
    const timestamp = new Date().toLocaleTimeString();
    console[level](`[NotificationClient ${timestamp}] ${message}`);
  }

  /**
   * Request browser notification permission
   */
  static requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  }
}

/**
 * Initialize notification client when DOM is ready
 */
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeNotifications);
} else {
  initializeNotifications();
}

function initializeNotifications() {
  // Request browser notification permission
  NotificationClient.requestNotificationPermission();

  // Initialize global notification client
  window.notificationClient = new NotificationClient({
    debug: false,
    bellSelector: '[data-notification-bell]',
    notificationContainer: '.notifications'
  });

  // Connect to WebSocket
  window.notificationClient.connect();

  // Reconnect on page visibility change
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) {
      window.notificationClient.log('Page became visible, checking connection');
      if (!window.notificationClient.ws || window.notificationClient.ws.readyState === WebSocket.CLOSED) {
        window.notificationClient.connect();
      }
      // Request fresh count
      window.notificationClient.requestNotificationCount();
    }
  });
}
