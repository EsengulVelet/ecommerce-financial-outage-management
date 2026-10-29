import {products, scenarios, cartTotal, createCheckoutEvent} from './domain.mjs';
import {submitEvent} from './transport.mjs';

const $ = id => document.getElementById(id);
const money = value => new Intl.NumberFormat('en-US', {style:'currency',currency:'TRY'}).format(value / 100);
let cart = {}, latestEvent = null, busy = false, completed = false, filter = 'All';
const shapes = {
  headphones: '<path d="M62 105V79a48 48 0 0 1 96 0v26" fill="none" stroke="#36453c" stroke-width="17"/><path d="M62 86v-7a48 48 0 0 1 96 0v7" fill="none" stroke="#86967d" stroke-width="8"/><rect x="48" y="94" width="32" height="62" rx="14" fill="#36453c"/><rect x="140" y="94" width="32" height="62" rx="14" fill="#36453c"/><rect x="66" y="100" width="18" height="49" rx="8" fill="#899980"/><rect x="136" y="100" width="18" height="49" rx="8" fill="#899980"/>',
  lamp: '<ellipse cx="112" cy="158" rx="48" ry="9" fill="#64513c"/><path d="M112 153V76l-27-26" fill="none" stroke="#775f44" stroke-width="8" stroke-linecap="round"/><path d="M60 36q-35 5-35 42h84q-5-38-30-42z" fill="#b38c58"/><ellipse cx="67" cy="78" rx="42" ry="7" fill="#e5c994"/><circle cx="85" cy="50" r="6" fill="#775f44"/>',
  speaker: '<rect x="66" y="38" width="88" height="124" rx="24" fill="#526871"/><rect x="72" y="44" width="76" height="109" rx="19" fill="#728890"/><path d="M79 60h62M79 68h62M79 76h62M79 84h62M79 92h62M79 100h62M79 108h62M79 116h62M79 124h62M79 132h62" stroke="#3f5962" stroke-width="2" opacity=".6"/><circle cx="110" cy="146" r="3" fill="#c4d4ca"/><path d="M146 45q30-36 18-39" fill="none" stroke="#526871" stroke-width="5"/>',
  keyboard: '<g transform="translate(15 60) rotate(-8 95 40)"><rect width="190" height="79" rx="9" fill="#635c6e"/><rect x="4" y="3" width="182" height="70" rx="7" fill="#b6aebf"/><path d="M15 17h160M15 31h160M15 45h160M15 59h160" stroke="#e9e4ee" stroke-width="10" stroke-dasharray="9 5"/><rect x="58" y="54" width="70" height="10" rx="2" fill="#e9e4ee"/></g>',
};
function illustration(product) {return `<svg viewBox="0 0 220 190" aria-hidden="true"><ellipse cx="110" cy="169" rx="71" ry="6" fill="#000" opacity=".07"/>${shapes[product.icon]}</svg>`;}
function renderProducts() {
  $('products').innerHTML = products.filter(p => filter === 'All' || p.category === filter).map((p,i) => `<article class="product-card"><div class="product-art" style="background:${p.color}"><span class="product-index">OBJECT / 0${products.indexOf(p)+1}</span>${illustration(p)}</div><div class="product-info"><h3>${p.name}</h3><span class="price">${money(p.priceMinor)}</span></div><p class="product-desc">${p.description}</p><button class="add" data-add="${p.id}" ${busy || completed || (cart[p.id] || 0)>=10 ? 'disabled' : ''} aria-label="Add ${p.name} to bag"><span>Add to bag</span><span aria-hidden="true">＋</span></button></article>`).join('');
}
function renderCart() {
  const count = Object.values(cart).reduce((sum,q) => sum+q,0);
  $('bag-count').textContent = count;
  $('item-count').textContent = `${count} ${count===1?'item':'items'}`;
  $('cart-items').innerHTML = count ? Object.entries(cart).map(([id,q]) => {
    const p = products.find(p=>p.id===id);
    return `<div class="cart-item"><h3>${p.name}</h3><span class="price">${money(q*p.priceMinor)}</span><div class="quantity"><button data-quantity="${id}" data-delta="-1" aria-label="Decrease ${p.name} quantity" ${busy||completed?'disabled':''}>−</button><span aria-label="${q} in bag">${q}</span><button data-quantity="${id}" data-delta="1" aria-label="Increase ${p.name} quantity" ${busy||completed||q>=10?'disabled':''}>+</button></div><button class="remove" data-remove="${id}" ${busy||completed?'disabled':''} aria-label="Remove ${p.name}">Remove</button></div>`;
  }).join('') : '<p class="empty-bag">Your bag is waiting for something good.<br>Add an object to begin your checkout.</p>';
  $('subtotal').textContent = $('total').textContent = money(cartTotal(cart));
  $('pay').disabled = !count || busy || completed;
  $('scenario').disabled = $('delivery').disabled = busy || completed;
  $('pay').innerHTML = busy ? 'Processing simulation…' : completed ? 'Simulation complete' : 'Simulate payment <span>→</span>';
  renderProducts();
}
function clearResult() {$('result').hidden=true;}
function announce(message) {$('live-status').textContent=message;}
document.addEventListener('click', e => {
  const add=e.target.closest('[data-add]'), quantity=e.target.closest('[data-quantity]'), remove=e.target.closest('[data-remove]'), category=e.target.closest('[data-filter]');
  if(category){filter=category.dataset.filter; document.querySelectorAll('[data-filter]').forEach(b=>{const active=b===category;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});renderProducts();return;}
  if(busy||completed)return;
  if(add){const id=add.dataset.add;cart[id]=Math.min(10,(cart[id]||0)+1);clearResult();renderCart();announce(`${products.find(p=>p.id===id).name} added to bag.`);}
  if(quantity){const id=quantity.dataset.quantity;cart[id]=Math.max(0,Math.min(10,cart[id]+Number(quantity.dataset.delta)));if(!cart[id])delete cart[id];clearResult();renderCart();announce('Bag quantity updated.');}
  if(remove){delete cart[remove.dataset.remove];clearResult();renderCart();announce('Item removed from bag.');}
});
async function deliver(event) {
  $('retry-delivery').hidden=true;
  $('delivery-status').textContent='Delivering synthetic event…';
  try {
    const receipt = await submitEvent(event);
    if(!receipt.accepted || receipt.event_id !== event.event_id)throw new Error('Event was not acknowledged.');
    $('delivery-status').textContent = receipt.mode==='mock' ? 'Event accepted by the local mock. No backend request was sent.' : 'Event acknowledged by the backend.';
    announce(`${$('result-title').textContent} Event delivery accepted.`);
  } catch {
    $('delivery-status').textContent='Event delivery failed. The payment simulation above is unchanged. Retry sends the same event ID.';
    $('retry-delivery').hidden=false;announce('Event delivery failed. Retry is available.');
  }
}
$('checkout-form').addEventListener('submit', async e=>{
  e.preventDefault();if(busy||completed||!Object.keys(cart).length)return;
  const scenario=$('scenario').value;
  latestEvent=createCheckoutEvent(cart,scenario,{id:crypto.randomUUID(),timestamp:new Date().toISOString()});
  latestEvent.delivery_option=$('delivery').value;
  busy=true;renderCart();
  const success=scenario==='success';
  $('result').className=scenario;
  $('result-icon').textContent=success?'✓':scenario==='user_error'?'!':'↻';
  $('result-title').textContent=success?'Order simulated successfully':scenario==='user_error'?'Payment declined':'Payment service unavailable';
  $('result-message').textContent=success?'Your demo order is confirmed. No money was charged.':scenario==='user_error'?'The test card has insufficient balance. Choose another scenario and try again.':'The demo gateway timed out. Your bag is saved so you can retry.';
  $('result').hidden=false;
  $('new-order').hidden=!success;
  $('event-empty').hidden=true;$('event-output').hidden=false;
  $('event-json').textContent=JSON.stringify(latestEvent,null,2);
  $('event-meta').textContent=`${latestEvent.status.toUpperCase()} · ${latestEvent.event_id}`;
  await deliver(latestEvent);
  completed=success;busy=false;renderCart();$('result').focus();
});
$('retry-delivery').addEventListener('click',async()=>{if(busy||!latestEvent)return;busy=true;renderCart();await deliver(latestEvent);busy=false;renderCart();});
$('new-order').addEventListener('click',()=>{if(busy)return;cart={};completed=false;clearResult();renderCart();announce('Ready for a new order.');$('collection-title').scrollIntoView();});
$('download').addEventListener('click',()=>{if(!latestEvent)return;const url=URL.createObjectURL(new Blob([JSON.stringify(latestEvent,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`${latestEvent.event_id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
renderCart();
