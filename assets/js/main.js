/* Criticalspeed.com — interactions */
(function () {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const header = document.querySelector('.site-header');
  const toTop = document.querySelector('.to-top');

  // Sticky header shadow + back-to-top
  const onScroll = () => {
    const y = window.scrollY;
    header && header.classList.toggle('scrolled', y > 10);
    toTop && toTop.classList.toggle('show', y > 700);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // Mobile menu
  const burger = document.querySelector('.burger');
  const mobile = () => window.matchMedia('(max-width: 1060px)').matches;
  if (burger) {
    burger.addEventListener('click', () => {
      const open = document.body.classList.toggle('menu-open');
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      burger.innerHTML = open
        ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>'
        : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>';
    });
    document.addEventListener('click', (ev) => {
      if (document.body.classList.contains('menu-open') && !ev.target.closest('.nav') && !ev.target.closest('.burger')) {
        burger.click();
      }
    });
  }

  // Dropdowns: click to toggle (mobile accordion + keyboard on desktop)
  document.querySelectorAll('.has-menu > .nav-link').forEach((btn) => {
    btn.addEventListener('click', () => {
      const item = btn.parentElement;
      const open = !item.classList.contains('open');
      document.querySelectorAll('.has-menu.open').forEach((el) => {
        if (el !== item) { el.classList.remove('open'); el.firstElementChild.setAttribute('aria-expanded', 'false'); }
      });
      item.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') {
      document.querySelectorAll('.has-menu.open').forEach((el) => el.classList.remove('open'));
      if (document.body.classList.contains('menu-open') && burger) burger.click();
    }
  });
  document.addEventListener('click', (ev) => {
    if (!mobile() && !ev.target.closest('.has-menu')) {
      document.querySelectorAll('.has-menu.open').forEach((el) => el.classList.remove('open'));
    }
  });

  // Reveal on scroll
  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('in'));
  }

  // Count-up stats
  const counters = document.querySelectorAll('.count');
  const run = (el) => {
    const to = parseInt(el.dataset.to, 10) || 0;
    if (reduce) { el.textContent = to.toLocaleString(); return; }
    const dur = 1600; const t0 = performance.now();
    const tick = (t) => {
      const k = Math.min(1, (t - t0) / dur);
      el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3))).toLocaleString();
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  if ('IntersectionObserver' in window) {
    const co = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { run(en.target); co.unobserve(en.target); } });
    }, { threshold: 0.6 });
    counters.forEach((c) => co.observe(c));
  } else {
    counters.forEach(run);
  }

  // Subtle 3D tilt on cards (pointer devices only)
  if (!reduce && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    document.querySelectorAll('.tier, .disc-card, .feat, .camp-card').forEach((card) => {
      card.addEventListener('pointermove', (ev) => {
        const r = card.getBoundingClientRect();
        const x = (ev.clientX - r.left) / r.width - 0.5;
        const y = (ev.clientY - r.top) / r.height - 0.5;
        card.style.transform = `perspective(900px) translateY(-8px) rotateX(${(-y * 5).toFixed(2)}deg) rotateY(${(x * 6).toFixed(2)}deg)`;
      });
      card.addEventListener('pointerleave', () => { card.style.transform = ''; });
    });

    // Hero parallax on Cal cutout
    const cal = document.querySelector('.hero-visual');
    const hero = document.querySelector('.hero');
    if (cal && hero) {
      hero.addEventListener('pointermove', (ev) => {
        const x = ev.clientX / window.innerWidth - 0.5;
        const y = ev.clientY / window.innerHeight - 0.5;
        cal.style.transform = `translate(${x * -14}px, ${y * -8}px)`;
      });
      hero.addEventListener('pointerleave', () => { cal.style.transform = ''; });
    }
  }

  // Application form → opens an email to CoachCal with the answers
  const form = document.getElementById('apply');
  if (form) {
    const msg = form.querySelector('.form-msg');
    const now = form.querySelector('textarea[name="now"]');
    const cc = form.querySelector('.count-chars');
    if (now && cc) now.addEventListener('input', () => { cc.textContent = `${now.value.length} / 180`; });
    form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      let ok = true;
      form.querySelectorAll('[required]').forEach((f) => {
        const bad = !f.value.trim() || (f.type === 'email' && !/^\S+@\S+\.\S+$/.test(f.value));
        f.classList.toggle('invalid', bad);
        if (bad) ok = false;
      });
      const progs = [...form.querySelectorAll('input[name="programs"]:checked')].map((c) => c.value);
      if (!progs.length) ok = false;
      if (!ok) {
        msg.className = 'form-msg';
        msg.textContent = 'Please fill in every field and pick at least one program.';
        return;
      }
      const d = new FormData(form);
      const body = [
        `Name: ${d.get('first')} ${d.get('last')}`,
        `Email: ${d.get('email')}`,
        `Phone: ${d.get('phone')}`,
        `Programs: ${progs.join(', ')}`,
        '',
        `Where I am now in my health goals:\n${d.get('now')}`,
        '',
        `What I'd like to achieve:\n${d.get('goal')}`,
        '',
        `Competitions I'd like to do:\n${d.get('races')}`,
      ].join('\n');
      const subject = `Program Application — ${d.get('first')} ${d.get('last')}`;
      window.location.href = `mailto:${form.dataset.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      msg.className = 'form-msg ok';
      msg.textContent = 'Thanks! Your email app should open with your application ready to send to CoachCal.';
    });
  }
})();
