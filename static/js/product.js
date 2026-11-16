/**
 * Interactions sur la fiche produit : sélection de couleur, photo principale, boutons d'achat.
 */

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const productDataEl = document.getElementById('product-data');
    if (!productDataEl) return;

    let productData = {};
    try {
      productData = JSON.parse(productDataEl.textContent);
    } catch (e) {
      return;
    }

    const mainImg = document.getElementById('mainImg');
    const colorNameEl = document.getElementById('colorName');
    const dColorEl = document.getElementById('dColor');
    const payNowBtn = document.getElementById('payNowBtn');
    const addToCartBtn = document.getElementById('addToCartBtn');
    const buyWaBtn = document.getElementById('buyWaBtn');

    let activeColor = (productData.colors && productData.colors[0]) || { name: 'Standard', image_url: productData.image_url };

    function selectColor(colorObj) {
      activeColor = colorObj;

      if (colorNameEl) colorNameEl.textContent = colorObj.name || '';
      if (dColorEl) dColorEl.textContent = colorObj.name || 'Standard';

      // Transition fluide sur la photo
      if (mainImg) {
        mainImg.style.opacity = '0';
        setTimeout(function () {
          if (colorObj.image_url) {
            mainImg.src = colorObj.image_url;
            mainImg.style.display = '';
          } else if (productData.image_url) {
            mainImg.src = productData.image_url;
            mainImg.style.display = '';
          } else {
            mainImg.style.display = 'none';
          }
          mainImg.style.opacity = '1';
        }, 150);
      }

      // Mise à jour de l'état actif sur les vignettes
      document.querySelectorAll('.thumb').forEach(function (thumb) {
        const isCurrent = thumb.dataset.colorName === colorObj.name;
        thumb.setAttribute('aria-pressed', String(isCurrent));
      });

      // Mettre à jour le lien WhatsApp
      if (buyWaBtn) {
        const shopConfigEl = document.getElementById('shop-config');
        let shopConfig = { whatsapp: '2290140511967' };
        if (shopConfigEl) {
          try { shopConfig = JSON.parse(shopConfigEl.textContent); } catch (e) {}
        }
        const text = `Bonjour, je souhaite commander la montre ${productData.name} en couleur ${colorObj.name || 'Standard'} (Prix : ${productData.price_fcfa}).`;
        buyWaBtn.href = `https://wa.me/${shopConfig.whatsapp}?text=${encodeURIComponent(text)}`;
      }
    }

    // Écouteur sur les vignettes
    document.querySelectorAll('.thumb').forEach(function (thumb) {
      thumb.addEventListener('click', function () {
        const cName = thumb.dataset.colorName;
        const cImg = thumb.dataset.imageUrl;
        selectColor({ name: cName, image_url: cImg });
      });
    });

    // Bouton Payer maintenant (principal) : ajoute la montre dans la couleur choisie et ouvre /commande/
    if (payNowBtn) {
      payNowBtn.addEventListener('click', function () {
        if (!productData.is_available) return;
        if (window.ChronoCart) {
          window.ChronoCart.addToCart({
            id: productData.id,
            slug: productData.slug,
            name: productData.name,
            color: activeColor.name || '',
            price: productData.price,
          });
        }
        window.location.href = '/commande/';
      });
    }

    // Bouton Ajouter au panier (secondaire)
    if (addToCartBtn) {
      addToCartBtn.addEventListener('click', function () {
        if (!productData.is_available) return;
        if (window.ChronoCart) {
          window.ChronoCart.addToCart({
            id: productData.id,
            slug: productData.slug,
            name: productData.name,
            color: activeColor.name || '',
            price: productData.price,
          });
          window.ChronoCart.openCart(true);
        }
      });
    }

    // Initialisation
    if (productData.colors && productData.colors.length > 0) {
      selectColor(productData.colors[0]);
    }
  });
})();
