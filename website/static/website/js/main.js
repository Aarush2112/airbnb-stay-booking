document.addEventListener('DOMContentLoaded', function () {
  // Mobile navigation toggle
  const header = document.querySelector('.site-header');
  const toggleBtn = document.querySelector('.nav-toggle');

  if (header && toggleBtn) {
    toggleBtn.addEventListener('click', function () {
      const expanded = header.classList.toggle('nav-open');
      toggleBtn.setAttribute('aria-expanded', expanded ? 'true' : 'false');
      toggleBtn.textContent = expanded ? '✕' : '☰';
    });

    // Close mobile nav on Escape key
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && header.classList.contains('nav-open')) {
        header.classList.remove('nav-open');
        toggleBtn.setAttribute('aria-expanded', 'false');
        toggleBtn.textContent = '☰';
      }
    });

    // Close when clicking outside header
    document.addEventListener('click', function (e) {
      if (header.classList.contains('nav-open') && !header.contains(e.target)) {
        header.classList.remove('nav-open');
        toggleBtn.setAttribute('aria-expanded', 'false');
        toggleBtn.textContent = '☰';
      }
    });
  }

  // Live nightly price estimator & date logic on stay detail page
  const checkInInput = document.getElementById('id_check_in');
  const checkOutInput = document.getElementById('id_check_out');
  const estimateBox = document.getElementById('price-estimate');

  if (checkInInput && checkOutInput && estimateBox) {
    const rate = parseFloat(estimateBox.dataset.rate || '0');

    // Restrict check-in date to today or later
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const todayStr = `${year}-${month}-${day}`;

    if (!checkInInput.getAttribute('min')) {
      checkInInput.setAttribute('min', todayStr);
    }

    const updateEstimate = function () {
      // Keep checkout min aligned with checkin
      if (checkInInput.value) {
        checkOutInput.setAttribute('min', checkInInput.value);
      }

      if (!checkInInput.value || !checkOutInput.value || !rate) {
        estimateBox.style.display = 'none';
        estimateBox.classList.remove('has-error');
        return;
      }

      const start = new Date(checkInInput.value);
      const end = new Date(checkOutInput.value);
      const diffDays = Math.round((end - start) / (1000 * 60 * 60 * 24));

      if (diffDays > 0) {
        const nightWord = diffDays === 1 ? 'night' : 'nights';
        const formattedTotal = (diffDays * rate).toLocaleString();
        estimateBox.textContent = `${diffDays} ${nightWord} × $${rate} = $${formattedTotal} estimated total`;
        estimateBox.classList.remove('has-error');
        estimateBox.style.display = 'block';
      } else {
        estimateBox.textContent = 'Check-out date must be after check-in date.';
        estimateBox.classList.add('has-error');
        estimateBox.style.display = 'block';
      }
    };

    checkInInput.addEventListener('change', updateEstimate);
    checkInInput.addEventListener('input', updateEstimate);
    checkOutInput.addEventListener('change', updateEstimate);
    checkOutInput.addEventListener('input', updateEstimate);

    // Initial evaluation if fields are pre-filled (e.g. after form validation reload)
    updateEstimate();
  }
});
