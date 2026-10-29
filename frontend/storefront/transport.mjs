// Stage 2 integration seam. Replace only this implementation with a backend POST.
// Reject on delivery failure; never report a payment outcome as an ingestion receipt.
export async function submitEvent(event) {
  await new Promise(resolve => setTimeout(resolve, 450));
  return {accepted: true, event_id: event.event_id, mode: 'mock'};
}
