// future-search.js

// Mobile nav toggle and GSAP animations (from-visible style)
document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.getElementById("fsNavToggle");
  const nav = document.getElementById("fsNav");
  const yearEl = document.getElementById("fsYear");

  if (navToggle && nav) {
    navToggle.addEventListener("click", () => {
      nav.classList.toggle("fs-open");
    });
  }

  if (yearEl) {
    yearEl.textContent = new Date().getFullYear();
  }

  // GSAP animations: animate transforms only (no opacity in CSS or JS)
  if (window.gsap) {
    gsap.registerPlugin(ScrollTrigger);

    // Hero intro timeline: elements are visible on load, we animate from a small
    // translate/scale to their natural positions so there's no first-fold flash.
    const heroTl = gsap.timeline();
    heroTl
      .from(".fs-header", {
        y: -40,
        duration: 0.5,
        ease: "power2.out"
      })
      .from(
        ".fs-hero-copy",
        { y: 30, duration: 0.7, ease: "power3.out" },
        "-=0.15"
      )
      .from(
        ".fs-hero-visual",
        { y: 40, scale: 0.996, duration: 0.8, ease: "power3.out" },
        "-=0.45"
      );

    // Generic reveal on scroll — animate transforms only (no opacity toggles in CSS)
    const revealEls = document.querySelectorAll(".fs-reveal");
    revealEls.forEach((el) => {
      gsap.from(el, {
        y: 24,
        duration: 0.6,
        ease: "power2.out",
        scrollTrigger: {
          trigger: el,
          start: "top 82%",
          toggleActions: "play none none reverse"
        }
      });
    });

    // Subtle parallax for hero floating card
    const floating = document.querySelector(".fs-hero-floating-card");
    if (floating) {
      gsap.to(floating, {
        y: -8,
        repeat: -1,
        yoyo: true,
        duration: 2.4,
        ease: "sine.inOut"
      });
    }
  }

  // Simple fake submit handling for CTA form (no backend wired)
  const ctaForm = document.querySelector(".fs-cta-form");
  if (ctaForm) {
    ctaForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const btn = ctaForm.querySelector("button[type='submit']");
      if (btn) {
        const original = btn.textContent;
        btn.textContent = "Submitted";
        btn.disabled = true;
        setTimeout(() => {
          btn.textContent = original;
          btn.disabled = false;
          ctaForm.reset();
        }, 1800);
      }
    });
  }
});
