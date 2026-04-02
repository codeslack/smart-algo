# file: app/websocket_proxy/heartbeat.py


import asyncio
import time

class HeartbeatManager:
    def __init__(self, adapter, interval=5, timeout=10):
        self.adapter = adapter
        self.interval = interval
        self.timeout = timeout
        self.last_beat = time.time()
        self._task = None

    def beat(self):
        """Update heartbeat timestamp when adapter responds."""
        self.last_beat = time.time()

    def start(self):
        if not self._task:
            self._task = asyncio.create_task(self._monitor())

    async def _monitor(self):
        while True:
            await asyncio.sleep(self.interval)
            if time.time() - self.last_beat > self.timeout:
                # Trigger reconnect
                self.adapter.stop()
                self.adapter.start()
                self.last_beat = time.time()