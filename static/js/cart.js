/**
 * Gestion du panier client dans le navigateur (localStorage).
 * Clé unique : 'chrono_shop_cart'.
 */

(function () {
  'use strict';

  const STORAGE_KEY = 'chrono_shop_cart';

  function getCart() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    } catch (e) {
      return [];
    }
  }

  function saveCart(cart) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(cart));
    } catch (e) {
      console.error('Erreur sauvegarde panier', e);
    }
  }

  function formatFCFA(num) {
    const n = Number(num) || 0;
    return n.toLocaleString('fr-FR').replace(/[\u202f\u00a0]/g, ' ') + ' FCFA';
  }

  function escapeHtml(s) {
    return String(s || '').replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function getShopConfig() {
    const el = document.getElementById('shop-config');
    if (!el) return { whatsapp: '2290140511967', shopName: 'Boutique' };
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return { whatsapp: '2290140511967', shopName: 'Boutique' };
    }
  }

  function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.style.opacity = '1';
    toast.style.transform = 'translate(-50%, 0)';
    clearTimeout(toast._timer);
    toast._timer = setTimeout(function () {
      toast.style.opacity = '0';
      toast.style.transform = 'translate(-50%, 1rem)';
    }, 2400);
  }

  function renderCart() {
    const cart = getCart();
    const count = cart.reduce(function (sum, item) { return sum + (item.qty || 1); }, 0);
    const subtotal = cart.reduce(function (sum, item) { return sum + (item.price || 0) * (item.qty || 1); }, 0);

    // Mettre à jour les compteurs
    document.querySelectorAll('.cart-count').forEach(function (el) {
      el.textContent = count;
      el.style.display = count > 0 ? '' : 'none';
    });

    const totalEl = document.getElementById('cartTotal');
    if (totalEl) {
      totalEl.textContent = formatFCFA(subtotal);
    }

    const itemsContainer = document.getElementById('cartItems');
    if (itemsContainer) {
      if (!cart.length) {
        itemsContainer.innerHTML = '<p class="text-[14px] text-black/60 py-6 text-center">Votre panier est vide.<br>Ajoutez une montre pour commencer.</p>';
      } else {
        itemsContainer.innerHTML = cart.map(function (item, index) {
          const colorText = item.color ? `<span class="text-[12px] text-black/50 block">${escapeHtml(item.color)}</span>` : '';
          return `
            <div class="flex items-center gap-3 py-3 border-b border-black/5">
              <div class="flex-1 min-w-0">
                <p class="font-medium text-[14px] text-ink truncate">${escapeHtml(item.name)}</p>
                ${colorText}
                <p class="text-[13px] text-black/60">${formatFCFA(item.price)}</p>
              </div>
              <div class="flex items-center gap-2">
                <button type="button" data-cart-action="dec" data-index="${index}" class="h-7 w-7 rounded-full border border-black/15 text-sm flex items-center justify-center hover:bg-black/5" aria-label="Retirer une unité">−</button>
                <span class="w-5 text-center text-[13px] font-medium">${item.qty}</span>
                <button type="button" data-cart-action="inc" data-index="${index}" class="h-7 w-7 rounded-full border border-black/15 text-sm flex items-center justify-center hover:bg-black/5" aria-label="Ajouter une unité">+</button>
              </div>
            </div>
          `;
        }).join('');
      }
    }

    // Bouton payer en ligne
    const payBtn = document.getElementById('payBtn');
    if (payBtn) {
      if (count === 0) {
        payBtn.setAttribute('aria-disabled', 'true');
        payBtn.classList.add('pointer-events-none', 'opacity-40');
      } else {
        payBtn.removeAttribute('aria-disabled');
        payBtn.classList.remove('pointer-events-none', 'opacity-40');
      }
    }

    // Bouton WhatsApp du tiroir
    const orderBtn = document.getElementById('orderBtn');
    if (orderBtn) {
      const cfg = getShopConfig();
      if (cart.length > 0) {
        const lines = cart.map(function (i) {
          const c = i.color ? ` (${i.color})` : '';
          return `- ${i.qty} × ${i.name}${c} [${formatFCFA(i.price * i.qty)}]`;
        }).join('\n');
        const msg = `Bonjour ${cfg.shopName}, je souhaite commander :\n${lines}\n\nTotal : ${formatFCFA(subtotal)}\nNom : \nAdresse de livraison à Cotonou/environs : `;
        orderBtn.href = `https://wa.me/${cfg.whatsapp}?text=${encodeURIComponent(msg)}`;
      } else {
        orderBtn.href = `https://wa.me/${cfg.whatsapp}?text=${encodeURIComponent('Bonjour, je souhaite des informations sur vos montres.')}`;
      }
    }

    // Émettre un événement global pour synchroniser d'autres composants
    document.dispatchEvent(new CustomEvent('cart:updated', { detail: { cart: cart, count: count, total: subtotal } }));
  }

  function addToCart(item) {
    if (!item || !item.name) return;
    const cart = getCart();
    const existing = cart.find(function (i) {
      return i.name === item.name && (i.color || '') === (item.color || '');
    });

    if (existing) {
      if (existing.qty < 5) existing.qty += 1;
    } else {
      cart.push({
        id: item.id || null,
        slug: item.slug || '',
        name: item.name,
        color: item.color || '',
        price: Number(item.price) || 0,
        qty: 1,
      });
    }

    saveCart(cart);
    renderCart();
    showToast(`${item.name}${item.color ? ' (' + item.color + ')' : ''} ajouté au panier`);
  }

  function openCart(open) {
    const drawer = document.getElementById('drawer');
    const overlay = document.getElementById('overlay');
    if (!drawer || !overlay) return;

    if (open) {
      drawer.classList.remove('translate-x-full');
      overlay.classList.remove('hidden');
      document.body.style.overflow = 'hidden';
    } else {
      drawer.classList.add('translate-x-full');
      overlay.classList.add('hidden');
      document.body.style.overflow = '';
    }
  }

  // Écouteurs d'événements
  document.addEventListener('click', function (e) {
    // Bouton ajout au panier [data-add]
    const addBtn = e.target.closest('[data-add]');
    if (addBtn) {
      e.preventDefault();
      e.stopPropagation();
      const name = addBtn.dataset.name;
      const price = addBtn.dataset.price;
      const slug = addBtn.dataset.slug || '';
      const color = addBtn.dataset.color || '';
      addToCart({ name: name, price: price, slug: slug, color: color });
      return;
    }

    // Ouvrir le panier
    if (e.target.closest('.open-cart')) {
      e.preventDefault();
      openCart(true);
      return;
    }

    // Fermer le panier
    if (e.target.closest('#closeCart') || e.target.closest('#overlay')) {
      e.preventDefault();
      openCart(false);
      return;
    }

    // Modifier quantité dans le tiroir
    const actionBtn = e.target.closest('[data-cart-action]');
    if (actionBtn) {
      const idx = parseInt(actionBtn.dataset.index, 10);
      const action = actionBtn.dataset.cartAction;
      const cart = getCart();
      if (cart[idx]) {
        if (action === 'inc') {
          if (cart[idx].qty < 5) cart[idx].qty += 1;
        } else if (action === 'dec') {
          cart[idx].qty -= 1;
          if (cart[idx].qty <= 0) cart.splice(idx, 1);
        }
        saveCart(cart);
        renderCart();
      }
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') openCart(false);
  });

  // Initialisation au chargement
  document.addEventListener('DOMContentLoaded', function () {
    renderCart();

    // Menu mobile toggle
    const menuBtn = document.getElementById('menuBtn');
    const mobileMenu = document.getElementById('mobileMenu');
    if (menuBtn && mobileMenu) {
      menuBtn.addEventListener('click', function () {
        const isHidden = mobileMenu.classList.toggle('hidden');
        menuBtn.setAttribute('aria-expanded', String(!isHidden));
      });
      document.querySelectorAll('.nav-mobile').forEach(function (link) {
        link.addEventListener('click', function () {
          mobileMenu.classList.add('hidden');
          menuBtn.setAttribute('aria-expanded', 'false');
        });
      });
    }

    // Ouvrir le panier si ?cart=1 dans l'URL
    if (/[?&]cart=1/.test(window.location.search)) {
      openCart(true);
    }
  });

  // API globale
  window.ChronoCart = {
    getCart: getCart,
    saveCart: saveCart,
    clearCart: function () {
      saveCart([]);
      renderCart();
    },
    addToCart: addToCart,
    openCart: openCart,
    formatFCFA: formatFCFA,
    renderCart: renderCart,
  };
})();
