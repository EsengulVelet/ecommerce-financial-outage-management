export const products = Object.freeze([
  { id: 'headphones', name: 'Studio headphones', category: 'Audio', priceMinor: 249900, color: '#dfdfd4', icon: 'headphones', description: 'A little less noise. A lot more focus.' },
  { id: 'lamp', name: 'Arc desk lamp', category: 'Workspace', priceMinor: 159900, color: '#e7d6bf', icon: 'lamp', description: 'A warm light for your next big idea.' },
  { id: 'speaker', name: 'Pocket speaker', category: 'Audio', priceMinor: 129900, color: '#d2dde0', icon: 'speaker', description: 'Good sound, wherever the day takes you.' },
  { id: 'keyboard', name: 'Everyday keyboard', category: 'Workspace', priceMinor: 189900, color: '#ded8e3', icon: 'keyboard', description: 'Make room for a better daily rhythm.' },
]);
export const scenarios = Object.freeze({
  success: { label: 'Successful payment', status: 'succeeded', code: null, message: 'Simulated payment approved.', httpStatus: 200 },
  user_error: { label: 'Insufficient balance', status: 'failed', code: 'INSUFFICIENT_FUNDS', message: 'Simulated card balance is insufficient.', httpStatus: 402 },
  systemic_error: { label: 'Payment gateway timeout', status: 'failed', code: 'GATEWAY_TIMEOUT', message: 'Simulated payment gateway timed out.', httpStatus: 504 },
});
export function cartTotal(cart) {
  let total = 0;
  for (const [id, quantity] of Object.entries(cart)) {
    const product = products.find(p => p.id === id);
    if (!product || !Number.isInteger(quantity) || quantity < 1 || quantity > 10) throw new Error('Invalid cart item.');
    total += product.priceMinor * quantity;
  }
  return total;
}
export function createCheckoutEvent(cart, scenario, {id, timestamp}) {
  const outcome = scenarios[scenario];
  if (!outcome) throw new Error('Unknown scenario.');
  if (!Object.keys(cart).length) throw new Error('Add a product before checking out.');
  if (!id || !Number.isFinite(Date.parse(timestamp))) throw new Error('Invalid event metadata.');
  return {
    schema_version: '0.1', event_id: id, occurred_at: timestamp,
    source: 'checkout-simulator', operation: 'payment', synthetic: true,
    scenario, status: outcome.status,
    amount_minor: cartTotal(cart), currency: 'TRY',
    items: Object.entries(cart).map(([product_id, quantity]) => ({product_id, quantity, unit_price_minor: products.find(p => p.id === product_id).priceMinor})),
    error: outcome.code ? {code: outcome.code, message: outcome.message, http_status: outcome.httpStatus} : null,
  };
}
