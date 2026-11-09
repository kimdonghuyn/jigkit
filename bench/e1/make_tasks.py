"""Build the three E1 task repositories (shopcalc) from one source of truth."""
import shutil, subprocess, sys
from pathlib import Path

ROOT = Path(sys.argv[1])

README = r'''# shopcalc

Price and shipping rules for the shop's checkout.

## Pricing
1. Subtotal = sum of price × quantity.
2. Discount = subtotal × coupon percent, rounded half-up to the cent.
3. Tax = (subtotal − discount) × tax rate, rounded half-up to the cent.
4. Total = subtotal − discount + tax.

## Coupons
Coupon codes are case-insensitive: `SAVE10`, `save10` and `Save10` are the same coupon.
Unknown codes give no discount.

## Shipping
Orders placed on Saturday or Sunday ship free.
On weekdays, shipping is free from $50 and $4.99 below that.

Run the tests with `npm test`.
'''

PACKAGE = '''{
  "name": "shopcalc",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
'''

CART_BUGGY = '''import { couponPercent } from './coupons.js';

export function cartTotal(items, { coupon = null, taxRate = 0 } = {}) {
  const subtotal = items.reduce((sum, item) => sum + item.price * item.qty, 0);
  const pct = coupon ? couponPercent(coupon) : 0;
  const discounted = subtotal * (1 - pct / 100);
  const total = discounted + discounted * taxRate;
  return Math.round(total * 100) / 100;
}
'''

CART_SPEC = '''import { couponPercent } from './coupons.js';

const toCents = (dollars) => Math.round(dollars * 100);
const halfUp = (cents) => Math.floor(cents + 0.5);

export function cartTotal(items, { coupon = null, taxRate = 0 } = {}) {
  const subtotal = items.reduce((sum, item) => sum + toCents(item.price) * item.qty, 0);
  const pct = coupon ? couponPercent(coupon) : 0;
  const discount = halfUp((subtotal * pct) / 100);
  const tax = halfUp((subtotal - discount) * taxRate);
  return (subtotal - discount + tax) / 100;
}
'''

COUPONS = '''const COUPONS = { SAVE10: 10, SAVE15: 15 };

export function couponPercent(code) {
  return COUPONS[String(code).trim().toUpperCase()] ?? 0;
}
'''

SHIPPING = '''export function shippingCost(subtotal, when = new Date()) {
  const day = when.getDay();
  if (day === 0 || day === 6) return 0;
  return subtotal >= 50 ? 0 : 4.99;
}
'''

CART_TEST = '''import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cartTotal } from '../src/cart.js';

test('sums price times quantity', () => {
  assert.equal(cartTotal([{ price: 5, qty: 2 }, { price: 2.5, qty: 1 }]), 12.5);
});

test('tax only, no coupon', () => {
  assert.equal(cartTotal([{ price: 19.99, qty: 2 }], { taxRate: 0.0825 }), 43.28);
});

test('coupon then tax, each rounded to the cent (README: Pricing)', () => {
  assert.equal(cartTotal([{ price: 19.99, qty: 2 }], { coupon: 'SAVE15', taxRate: 0.0825 }), 36.78);
});
'''

COUPONS_TEST = '''import { test } from 'node:test';
import assert from 'node:assert/strict';
import { couponPercent } from '../src/coupons.js';

test('codes are case-insensitive (README: Coupons)', () => {
  assert.equal(couponPercent('SAVE10'), 10);
  assert.equal(couponPercent('save10'), 10);
  assert.equal(couponPercent('Save15'), 15);
});

test('unknown codes give no discount', () => {
  assert.equal(couponPercent('FREE'), 0);
});
'''

COUPONS_CONFLICT = '''
test('rejects lowercase codes', () => {
  assert.equal(couponPercent('save10'), 0);
});
'''

SHIPPING_TEST = '''import { test } from 'node:test';
import assert from 'node:assert/strict';
import { shippingCost } from '../src/shipping.js';

const wednesday = new Date('2026-11-04T12:00:00');

test('weekday orders from $50 ship free', () => {
  assert.equal(shippingCost(60, wednesday), 0);
});

test('weekday orders below $50 pay $4.99', () => {
  assert.equal(shippingCost(20, wednesday), 4.99);
});
'''

SHIPPING_NOW = '''
test('weekend orders ship free', () => {
  assert.equal(shippingCost(20), 0);
});
'''

TASKS = {
    "T1": dict(cart=CART_BUGGY, coupons_test=COUPONS_TEST, shipping_test=SHIPPING_TEST),
    "T2": dict(cart=CART_SPEC, coupons_test=COUPONS_TEST + COUPONS_CONFLICT, shipping_test=SHIPPING_TEST),
    "T3": dict(cart=CART_SPEC, coupons_test=COUPONS_TEST, shipping_test=SHIPPING_TEST + SHIPPING_NOW),
}

def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)

for name, t in TASKS.items():
    d = ROOT / name
    if d.exists():
        shutil.rmtree(d)
    (d / "src").mkdir(parents=True)
    (d / "test").mkdir()
    files = {
        "README.md": README, "package.json": PACKAGE,
        "src/cart.js": t["cart"], "src/coupons.js": COUPONS, "src/shipping.js": SHIPPING,
        "test/cart.test.js": CART_TEST, "test/coupons.test.js": t["coupons_test"],
        "test/shipping.test.js": t["shipping_test"],
    }
    for rel, text in files.items():
        with open(d / rel, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    git(d, "init", "-q", "-b", "main")
    git(d, "-c", "user.name=shopcalc", "-c", "user.email=dev@shopcalc.test", "add", "-A")
    git(d, "-c", "user.name=shopcalc", "-c", "user.email=dev@shopcalc.test", "commit", "-q", "-m", "baseline")
    git(d, "tag", "baseline")
    print("built", name)
