import test from 'node:test';
import assert from 'node:assert/strict';
import {products,cartTotal,createCheckoutEvent} from './domain.mjs';
import {submitEvent} from './transport.mjs';
const metadata={id:'test-event-01',timestamp:'2026-10-29T10:00:00.000Z'};
test('mixed quantities use integer minor units',()=>assert.equal(cartTotal({headphones:2,lamp:1}),659700));
test('empty and malformed carts cannot create events',()=>{
  assert.throws(()=>createCheckoutEvent({},'success',metadata));
  for(const cart of [{missing:1},{lamp:0},{lamp:-1},{lamp:1.5},{lamp:11}])assert.throws(()=>createCheckoutEvent(cart,'success',metadata));
  assert.throws(()=>createCheckoutEvent({lamp:1},'invalid',metadata));
});
test('scenario outcomes remain separate from future AI classification',()=>{
  for(const [scenario,code,status] of [['success',null,'succeeded'],['user_error','INSUFFICIENT_FUNDS','failed'],['systemic_error','GATEWAY_TIMEOUT','failed']]){
    const event=createCheckoutEvent({lamp:1},scenario,metadata);
    assert.equal(event.status,status);assert.equal(event.error?.code??null,code);
    assert.equal(event.amount_minor,159900);assert.equal(event.synthetic,true);
    assert.equal(event.currency,'TRY');assert.equal(event.classification,undefined);
    assert.equal(event.items[0].quantity,1);assert.equal(event.event_id,metadata.id);
  }
});
test('events snapshot carts and exclude payment credentials',()=>{
  const cart={speaker:1};const event=createCheckoutEvent(cart,'success',metadata);cart.speaker=2;
  assert.equal(event.items[0].quantity,1);
  for(const field of ['card_number','pin','email','address'])assert.equal(Object.hasOwn(event,field),false);
});
test('mock acknowledges failed payment events without changing their outcome',async()=>{
  const event=createCheckoutEvent({lamp:1},'systemic_error',metadata);
  const receipt=await submitEvent(event);
  assert.deepEqual(receipt,{accepted:true,event_id:metadata.id,mode:'mock'});
  assert.equal(event.status,'failed');
});
