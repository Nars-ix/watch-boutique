/**
 * Gestion des filtres et recherche du catalogue / boutique.
 */

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    // 1. Barre de recherche globale (navbar)
    const searchBtn = document.getElementById('searchBtn');
    const searchBar = document.getElementById('searchBar');
    const searchInput = document.getElementById('searchInput');

    if (searchBtn && searchBar) {
      searchBtn.addEventListener('click', function (e) {
        e.preventDefault();
        searchBar.classList.toggle('hidden');
        if (!searchBar.classList.contains('hidden') && searchInput) {
          searchInput.focus();
        }
      });
    }

    // 2. Sur la page Boutique (/boutique/) : formulaire serveur
    const boutiqueForm = document.getElementById('boutiqueFilterForm');
    if (boutiqueForm) {
      const sortSelect = boutiqueForm.querySelector('select[name="tri"]');
      const dispoCheck = boutiqueForm.querySelector('input[name="dispo"]');

      if (sortSelect) {
        sortSelect.addEventListener('change', function () {
          boutiqueForm.submit();
        });
      }

      if (dispoCheck) {
        dispoCheck.addEventListener('change', function () {
          boutiqueForm.submit();
        });
      }

      // Boutons de catégorie
      document.querySelectorAll('[data-filter-btn]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          const val = btn.dataset.filterBtn;
          const input = boutiqueForm.querySelector('input[name="cat"]');
          if (input) {
            input.value = val === 'Tous' ? '' : val;
            boutiqueForm.submit();
          }
        });
      });
    }

    // 3. Sur la section Boutique de l'accueil (#boutique) : filtrage dynamique direct des cartes
    const homeBoutique = document.getElementById('homeBoutique');
    if (homeBoutique) {
      const cards = homeBoutique.querySelectorAll('.product-card');
      const noResult = document.getElementById('noResult');
      let currentFilter = 'Tous';
      let currentQuery = '';

      function applyHomeFilters() {
        let visibleCount = 0;
        cards.forEach(function (card) {
          const cardCat = card.dataset.cat || '';
          const cardName = (card.dataset.name || '').toLowerCase();

          const matchesCat = currentFilter === 'Tous' || cardCat.includes(currentFilter);
          const matchesQ = !currentQuery || cardName.includes(currentQuery);

          if (matchesCat && matchesQ) {
            card.style.display = '';
            visibleCount++;
          } else {
            card.style.display = 'none';
          }
        });

        if (noResult) {
          noResult.classList.toggle('hidden', visibleCount > 0);
        }
      }

      document.querySelectorAll('#filters .filter-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          currentFilter = btn.dataset.filter || 'Tous';
          document.querySelectorAll('#filters .filter-btn').forEach(function (b) {
            const active = (b.dataset.filter === currentFilter);
            b.className = 'filter-btn border-b pb-1 text-[14px] transition ' +
              (active ? 'border-black text-black' : 'border-transparent text-black/45 hover:text-black');
          });
          applyHomeFilters();
        });
      });

      if (searchInput) {
        searchInput.addEventListener('input', function () {
          currentQuery = searchInput.value.trim().toLowerCase();
          applyHomeFilters();
        });

        searchInput.addEventListener('keydown', function (e) {
          if (e.key === 'Enter') {
            const el = document.getElementById('boutique');
            if (el) el.scrollIntoView({ behavior: 'smooth' });
          }
        });
      }
    }
  });
})();
