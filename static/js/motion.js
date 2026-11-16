/**
 * Animations avec Lenis et GSAP ScrollTrigger.
 * Respecte strictement 'prefers-reduced-motion: reduce'.
 */

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // 1. Duplication des éléments de mosaïque pour la fluidité continue du défilement infini
    if (!prefersReducedMotion) {
      document.querySelectorAll('.mcol').forEach(function (col) {
        const children = Array.from(col.children);
        children.forEach(function (child) {
          const clone = child.cloneNode(true);
          clone.setAttribute('aria-hidden', 'true');
          col.appendChild(clone);
        });
      });
    }

    // 2. Si l'utilisateur préfère réduire les animations ou si les librairies sont absentes, s'arrêter ici
    if (prefersReducedMotion || !window.gsap || !window.Lenis) {
      return;
    }

    try {
      if (window.ScrollTrigger) {
        gsap.registerPlugin(ScrollTrigger);
      }

      // Initialisation de Lenis
      const lenis = new Lenis({
        duration: 1.2,
        easing: function (t) { return Math.min(1, 1.001 - Math.pow(2, -10 * t)); },
        smoothWheel: true,
      });

      if (window.ScrollTrigger) {
        lenis.on('scroll', ScrollTrigger.update);
        gsap.ticker.add(function (time) {
          lenis.raf(time * 1000);
        });
        gsap.ticker.lagSmoothing(0);
      } else {
        function raf(time) {
          lenis.raf(time);
          requestAnimationFrame(raf);
        }
        requestAnimationFrame(raf);
      }

      // Liens d'ancrage fluides
      document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
        anchor.addEventListener('click', function (e) {
          const href = anchor.getAttribute('href');
          if (href && href.length > 1) {
            const target = document.querySelector(href);
            if (target) {
              e.preventDefault();
              lenis.scrollTo(target);
            }
          }
        });
      });

      // Animation des marques
      const marques = document.getElementById('marques');
      if (marques && window.ScrollTrigger) {
        const triggerConfig = { trigger: '#marques', start: 'top 75%', once: true };
        gsap.from('#marquesTitle .tw', {
          opacity: 0,
          filter: 'blur(6px)',
          y: 12,
          duration: 0.4,
          stagger: 0.08,
          ease: 'power1.inOut',
          scrollTrigger: triggerConfig
        });
        gsap.from('#marques .tp', {
          opacity: 0,
          duration: 0.5,
          delay: 0.5,
          scrollTrigger: triggerConfig
        });
        gsap.from('#brandsTrack', {
          opacity: 0,
          y: 20,
          duration: 0.6,
          delay: 0.65,
          scrollTrigger: triggerConfig
        });
      }

      // Texte du manifesto qui se révèle mot par mot au défilement
      const manifesto = document.getElementById('manifesto');
      if (manifesto && window.ScrollTrigger) {
        const text = manifesto.textContent.trim();
        const words = text.split(/\s+/);
        manifesto.innerHTML = words.map(function (w) {
          return `<span class="mw" style="opacity: 0.18; transition: opacity 0.2s;">${w}</span>`;
        }).join(' ');

        gsap.to('#manifesto .mw', {
          opacity: 1,
          stagger: 0.1,
          ease: 'none',
          scrollTrigger: {
            trigger: manifesto,
            start: 'top 80%',
            end: 'bottom 45%',
            scrub: true,
          }
        });
      }
    } catch (err) {
      console.warn('Initialisation motion non critique :', err);
    }
  });
})();
