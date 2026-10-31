// Served by FastAPI on the same origin; no browser credentials or CORS setup.
// Manual retries reuse the event ID. Never silently fall back to a local mock.
export async function submitEvent(event) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetch('/api/v1/events', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(event), signal: controller.signal,
      credentials: 'omit',
    });
    if (!response.ok) throw new Error(`Event delivery failed (${response.status}).`);
    const receipt = await response.json();
    if (receipt.accepted !== true || receipt.event_id !== event.event_id || receipt.mode !== 'api') {
      throw new Error('Invalid backend acknowledgement.');
    }
    return receipt;
  } finally {
    clearTimeout(timeout);
  }
}
