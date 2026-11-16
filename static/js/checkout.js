/**
 * Gestion du parcours de commande et du suivi de statut.
 */

(function () {
  'use strict';

  function formatFCFA(num) {
    const n = Number(num) || 0;
    return n.toLocaleString('fr-FR').replace(/[\u202f\u00a0]/g, ' ') + ' FCFA';
  }

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // 1. PAGE DE COMMANDE (/commande/)
    // ==========================================
    const checkoutForm = document.getElementById('checkout');
    if (checkoutForm) {
      const cart = (window.ChronoCart && window.ChronoCart.getCart()) || [];
      const sumItems = document.getElementById('sumItems');
      const sumSub = document.getElementById('sumSub');
      const sumFee = document.getElementById('sumFee');
      const sumTotal = document.getElementById('sumTotal');
      const payTotal = document.getElementById('payTotal');

      // Récupérer les frais de livraison depuis le dataset ou réglages
      const deliveryFee = parseInt(checkoutForm.dataset.deliveryFee || '0', 10);

      function updateSummary() {
        const currentCart = (window.ChronoCart && window.ChronoCart.getCart()) || [];
        if (!currentCart.length) {
          if (sumItems) {
            sumItems.innerHTML = '<p class="py-4 text-[14px] text-black/50">Votre panier est vide. <a href="/boutique/" class="underline text-ink">Visiter la boutique</a></p>';
          }
          if (sumSub) sumSub.textContent = '0 FCFA';
          if (sumFee) sumFee.textContent = deliveryFee === 0 ? 'Offerte' : formatFCFA(deliveryFee);
          if (sumTotal) sumTotal.textContent = '0 FCFA';
          if (payTotal) payTotal.textContent = '0 FCFA';
          return;
        }

        const subtotal = currentCart.reduce(function (sum, item) {
          return sum + (item.price || 0) * (item.qty || 1);
        }, 0);
        const total = subtotal + deliveryFee;

        if (sumItems) {
          sumItems.innerHTML = currentCart.map(function (item) {
            const color = item.color ? ` <span class="text-black/50">(${item.color})</span>` : '';
            return `
              <div class="flex items-start justify-between gap-4 py-3 text-[14px]">
                <div>
                  <span class="font-medium text-ink">${item.name}</span>${color}
                  <span class="text-black/50 block text-[13px]">Qté : ${item.qty}</span>
                </div>
                <span class="shrink-0 font-medium">${formatFCFA(item.price * item.qty)}</span>
              </div>
            `;
          }).join('');
        }

        if (sumSub) sumSub.textContent = formatFCFA(subtotal);
        if (sumFee) sumFee.textContent = deliveryFee === 0 ? 'Offerte' : formatFCFA(deliveryFee);
        if (sumTotal) sumTotal.textContent = formatFCFA(total);
        if (payTotal) payTotal.textContent = formatFCFA(total);
      }

      updateSummary();
      document.addEventListener('cart:updated', updateSummary);

      function showError(field, message) {
        const errEl = document.querySelector(`[data-err="${field}"]`);
        const input = checkoutForm.querySelector(`[name="${field}"]`);
        if (errEl) {
          errEl.textContent = message;
          errEl.classList.remove('hidden');
        }
        if (input) {
          input.setAttribute('aria-invalid', 'true');
        }
      }

      function clearErrors() {
        document.querySelectorAll('[data-err]').forEach(function (el) {
          el.textContent = '';
          el.classList.add('hidden');
        });
        checkoutForm.querySelectorAll('[aria-invalid]').forEach(function (el) {
          el.removeAttribute('aria-invalid');
        });
      }

      function validateForm() {
        clearErrors();
        let valid = true;

        const name = checkoutForm.name.value.trim();
        const phone = checkoutForm.phone.value.trim();
        const district = checkoutForm.district.value.trim();
        const address = checkoutForm.address.value.trim();

        if (!name) {
          showError('name', 'Veuillez renseigner votre nom complet.');
          valid = false;
        }

        if (!phone) {
          showError('phone', 'Le numéro de téléphone est obligatoire.');
          valid = false;
        } else {
          const cleanPhone = phone.replace(/[\s\-\.\(\)]/g, '');
          const unprefix = cleanPhone.replace(/^\+?229/, '');
          if (unprefix.length === 8) {
            showError('phone', 'Depuis le 30 novembre 2024, les numéros béninois comportent 10 chiffres (ajoutez 01 devant).');
            valid = false;
          } else if (unprefix.length !== 10 || !unprefix.startsWith('01')) {
            showError('phone', 'Numéro invalide. Format attendu : 10 chiffres débutant par 01 (ex. 01 40 51 19 67).');
            valid = false;
          }
        }

        if (!district) {
          showError('district', 'Veuillez préciser votre quartier ou votre ville.');
          valid = false;
        }

        if (!address) {
          showError('address', 'Veuillez indiquer une adresse ou un repère de livraison.');
          valid = false;
        }

        const currentCart = (window.ChronoCart && window.ChronoCart.getCart()) || [];
        if (!currentCart.length) {
          alert('Votre panier est vide. Veuillez ajouter au moins une montre avant de commander.');
          valid = false;
        }

        return valid;
      }

      async function submitOrder(method) {
        if (!validateForm()) return;

        const currentCart = (window.ChronoCart && window.ChronoCart.getCart()) || [];
        const payload = {
          name: checkoutForm.name.value.trim(),
          phone: checkoutForm.phone.value.trim(),
          email: checkoutForm.email ? checkoutForm.email.value.trim() : '',
          district: checkoutForm.district.value.trim(),
          address: checkoutForm.address.value.trim(),
          note: checkoutForm.note ? checkoutForm.note.value.trim() : '',
          method: method,
          items: currentCart,
        };

        const submitBtns = checkoutForm.querySelectorAll('button[data-method]');
        submitBtns.forEach(function (btn) {
          btn.disabled = true;
          btn.classList.add('opacity-50', 'pointer-events-none');
        });

        try {
          const csrfToken = getCookie('csrftoken') || (checkoutForm.querySelector('[name=csrfmiddlewaretoken]') || {}).value;
          const resp = await fetch('/commande/', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify(payload),
          });

          const data = await resp.json();
          if (data.success && data.redirect_url) {
            // Vider le panier car la commande est enregistrée
            if (window.ChronoCart) {
              window.ChronoCart.clearCart();
            }
            window.location.href = data.redirect_url;
          } else {
            alert(data.error || "Une erreur est survenue lors de l'enregistrement de votre commande.");
            submitBtns.forEach(function (btn) {
              btn.disabled = false;
              btn.classList.remove('opacity-50', 'pointer-events-none');
            });
          }
        } catch (err) {
          console.error('Erreur commande :', err);
          alert("Erreur de connexion avec le serveur. Veuillez vérifier votre connexion.");
          submitBtns.forEach(function (btn) {
            btn.disabled = false;
            btn.classList.remove('opacity-50', 'pointer-events-none');
          });
        }
      }

      document.querySelectorAll('button[data-method]').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
          e.preventDefault();
          const method = btn.dataset.method;
          submitOrder(method);
        });
      });
    }

    // ==========================================
    // 2. PAGE DE STATUT DE COMMANDE (/commande/<ref>/)
    // ==========================================
    const orderStatusSection = document.getElementById('orderStatusSection');
    if (orderStatusSection) {
      const orderRef = orderStatusSection.dataset.orderRef;
      const initialStatus = orderStatusSection.dataset.orderPaymentStatus;

      // Si le paiement est validé ou si c'est une commande WhatsApp, vider le panier
      if (initialStatus === 'paye' || initialStatus === 'whatsapp') {
        if (window.ChronoCart) {
          window.ChronoCart.clearCart();
        }
      }

      // Si le statut est en attente, polling régulier de /commande/<ref>/etat/
      if (initialStatus === 'en_attente') {
        let elapsedSeconds = 0;
        const maxSeconds = 120; // 2 minutes au maximum comme spécifié

        const interval = setInterval(async function () {
          elapsedSeconds += 3;
          if (elapsedSeconds >= maxSeconds) {
            clearInterval(interval);
            return;
          }

          try {
            const resp = await fetch(`/commande/${encodeURIComponent(orderRef)}/etat/`);
            if (resp.ok) {
              const data = await resp.json();
              if (data.payment_status && data.payment_status !== 'en_attente') {
                clearInterval(interval);
                window.location.reload();
              }
            }
          } catch (e) {
            console.warn('Erreur polling statut commande :', e);
          }
        }, 3000);
      }
    }
  });
})();
