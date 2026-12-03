document.addEventListener('click',e=>{const b=e.target.closest('[data-confirm]');if(b&&!confirm(b.dataset.confirm))e.preventDefault();});

// Add courses asynchronously: update only the cart badge, never reload the catalog.
document.addEventListener('submit', async (event) => {
  const form = event.target.closest('.js-cart-add-form');
  if (!form) return;
  event.preventDefault();

  const button = form.querySelector('.js-cart-add-button');
  const badge = document.getElementById('cart-count');
  const toast = document.getElementById('cart-toast');
  if (!button || form.dataset.pending === 'true') return;

  const originalText = button.textContent.trim();
  form.dataset.pending = 'true';
  button.disabled = true;
  button.textContent = 'Adding…';
  button.setAttribute('aria-busy', 'true');

  try {
    const response = await fetch(form.action, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json' }
    });
    if (response.redirected) {
      window.location.assign(response.url);
      return;
    }
    const data = await response.json();
    if (!response.ok || !data.ok) throw new Error(data.message || 'Could not update your cart.');

    if (badge) badge.textContent = String(data.cart_count);
    button.textContent = data.status === 'added' ? '✓ Added to Cart' :
      (data.status === 'already_enrolled' ? 'Already Enrolled' : '✓ In Cart');
    showCartToast(data.message, data.status === 'added' ? 'success' : 'info');
  } catch (error) {
    button.textContent = originalText;
    showCartToast(error.message || 'Something went wrong. Please try again.', 'error');
  } finally {
    form.dataset.pending = 'false';
    button.disabled = false;
    button.removeAttribute('aria-busy');
    if (button.textContent === 'Adding…') button.textContent = originalText;
  }
});

let cartToastTimer;
function showCartToast(message, type = 'success') {
  const toast = document.getElementById('cart-toast');
  if (!toast) return;
  toast.textContent = message;
  toast.className = `cart-toast is-visible ${type}`;
  window.clearTimeout(cartToastTimer);
  cartToastTimer = window.setTimeout(() => toast.classList.remove('is-visible'), 2600);
}
