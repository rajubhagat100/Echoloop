type WebSocketEventCallback = (event: {
  timestamp: string;
  runId?: string;
  entityId?: string;
  type: string;
  payload: any;
}) => void;

class MockWebSocketServer {
  private listeners: Map<string, WebSocketEventCallback[]> = new Map();
  private globalListeners: WebSocketEventCallback[] = [];

  constructor() {
    // Periodically generate background activity to simulate production traffic
    this.startBackgroundTraffic();
  }

  // Subscribe to specific event types
  on(eventType: string, callback: WebSocketEventCallback) {
    if (!this.listeners.has(eventType)) {
      this.listeners.set(eventType, []);
    }
    this.listeners.get(eventType)!.push(callback);
    return () => {
      const callbacks = this.listeners.get(eventType) || [];
      this.listeners.set(eventType, callbacks.filter(cb => cb !== callback));
    };
  }

  // Subscribe to all events
  onMessage(callback: WebSocketEventCallback) {
    this.globalListeners.push(callback);
    return () => {
      this.globalListeners = this.globalListeners.filter(cb => cb !== callback);
    };
  }

  // Trigger/Publish an event
  publish(type: string, payload: any, runId?: string, entityId?: string) {
    const event = {
      timestamp: new Date().toLocaleTimeString(),
      runId,
      entityId,
      type,
      payload
    };

    // Notify type-specific listeners
    const callbacks = this.listeners.get(type) || [];
    callbacks.forEach(cb => cb(event));

    // Notify global listeners
    this.globalListeners.forEach(cb => cb(event));
  }

  private startBackgroundTraffic() {
    // Every 45 seconds, simulate a random pipeline event in the background (unless in active demo simulation)
    setInterval(() => {
      const randomTrigger = Math.random();
      if (randomTrigger < 0.25) {
        // Mock a failure capture event
        const fcId = `FC-${Math.floor(Math.random() * 50) + 1000}`;
        this.publish("failure.created", {
          message: `New failed call detected: ${fcId}`,
          severity: Math.random() > 0.6 ? "High" : "Medium",
          customer: "Auto Collector"
        }, undefined, fcId);
      } else if (randomTrigger < 0.5) {
        // Mock a general pipeline complete
        const runId = `PR-${Math.floor(Math.random() * 100) + 2000}`;
        this.publish("pipeline.stage.completed", {
          stage: "Regression",
          status: "Completed",
          details: "Autoguard test completed."
        }, runId);
      }
    }, 45000);
  }
}

export const wsMock = new MockWebSocketServer();
