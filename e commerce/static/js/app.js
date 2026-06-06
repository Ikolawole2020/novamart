const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

function toast(msg, kind = 'success') {
    const wrap = document.createElement('div');
    wrap.className = `toast ${kind} animate-in`;
    wrap.textContent = msg;
    document.body.appendChild(wrap);
    wrap.style.position = 'fixed';
    wrap.style.top = '88px';
    wrap.style.right = '18px';
    wrap.style.zIndex = 300;
    setTimeout(() => { wrap.style.opacity = '0'; wrap.style.transition = 'opacity .25s ease'; }, 2200);
    setTimeout(() => { wrap.remove(); }, 2500);
}

async function apiPost(url, data) {
    const body = new URLSearchParams();
    for (const [k, v] of Object.entries(data)) body.append(k, v);
    const res = await fetch(url, { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' }, body });
    if (!res.ok) {
        let err = '';
        try { err = await res.text(); } catch { }
        throw new Error(err || `Request failed: ${res.status}`);
    }
    return await res.json();
}

function setCartCount(n) {
    const el = $('#cart-count');
    if (el) el.textContent = n;
}

async function addToCart(productId, qty = 1) {
    try {
        const result = await apiPost('/cart/add', { product_id: productId, qty });
        setCartCount(result.cart_count);
        toast('Added to cart', 'success');
    } catch (e) {
        toast('Could not add item', 'warning');
    }
}

// Add-to-cart buttons
$$('.add-to-cart').forEach(btn => {
    btn.addEventListener('click', () => {
        const pid = btn.dataset.productId;
        const qty = Number(btn.dataset.qty || 1);
        addToCart(pid, qty);
    });
});

// Product page quantity controls
const qtyInput = $('#qty-input');
if (qtyInput) {
    const minus = $('#qty-minus');
    const plus = $('#qty-plus');
    const clamp = (n) => Math.max(1, Math.min(99, n));
    if (minus) minus.addEventListener('click', () => { qtyInput.value = clamp(Number(qtyInput.value || 1) - 1); });
    if (plus) plus.addEventListener('click', () => { qtyInput.value = clamp(Number(qtyInput.value || 1) + 1); });
    const addBtn = $(`.add-to-cart[data-product-id="${$('.add-to-cart')?.dataset?.productId}"]`);
    // override click on product page add button if present
    const productAdd = $('.product-page .add-to-cart');
    if (productAdd) {
        productAdd.addEventListener('click', async () => {
            const pid = productAdd.dataset.productId;
            await addToCart(pid, Number(qtyInput.value || 1));
        });
    }
}

// Cart page inline quantity + remove
const cart = $('#main .cart-items');
if (cart) {
    cart.addEventListener('click', async (e) => {
        const btn = e.target.closest('button');
        if (!btn) return;

        const row = e.target.closest('.cart-row');
        if (!row) return;
        const pid = row.dataset.productId;

        if (btn.classList.contains('inc') || btn.classList.contains('dec')) {
            const input = row.querySelector('.qty-input');
            const current = Number(input.value || 1);
            const next = btn.classList.contains('inc') ? current + 1 : current - 1;
            if (next <= 0) {
                await apiPost('/cart/update', { product_id: pid, qty: 0 });
                location.reload();
                return;
            }
            await apiPost('/cart/update', { product_id: pid, qty: Math.max(1, Math.min(99, next)) });
            location.reload();
        }

        if (btn.classList.contains('remove')) {
            await apiPost('/cart/update', { product_id: pid, qty: 0 });
            toast('Removed from cart', 'success');
            location.reload();
        }
    });
}

// Drawer behavior
const openCart = $('#open-cart');
const drawer = $('#cart-drawer');
const backdrop = $('#drawer-backdrop');
const closeCart = $('#close-cart');

function setDrawer(open) {
    if (!drawer || !backdrop) return;
    if (open) {
        drawer.hidden = false;
        backdrop.hidden = false;
        document.body.style.overflow = 'hidden';
    } else {
        drawer.hidden = true;
        backdrop.hidden = true;
        document.body.style.overflow = '';
    }
}

if (openCart) { openCart.addEventListener('click', () => setDrawer(true)); }
if (closeCart) { closeCart.addEventListener('click', () => setDrawer(false)); }
if (backdrop) { backdrop.addEventListener('click', () => setDrawer(false)); }

// Close drawer on ESC
window.addEventListener('keydown', (e) => { if (e.key === 'Escape') setDrawer(false); });

