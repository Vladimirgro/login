/**
 * Interacciones de UI: Sidebar toggle, user dropdown y alertas flash
 */
document.addEventListener('DOMContentLoaded', () => {
  // 1. Sidebar Collapse/Expand Toggle
  const sidebar = document.getElementById('sidebar');
  const sidebarToggleBtn = document.getElementById('sidebarToggleBtn');
  const mobileMenuBtn = document.getElementById('mobileMenuBtn');

  if (sidebarToggleBtn && sidebar) {
    // Restaurar estado preferido por el usuario
    const isCollapsed = localStorage.getItem('rbac_sidebar_collapsed') === 'true';
    if (isCollapsed) {
      sidebar.classList.add('collapsed');
    }

    sidebarToggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('collapsed');
      localStorage.setItem('rbac_sidebar_collapsed', sidebar.classList.contains('collapsed'));
    });
  }

  if (mobileMenuBtn && sidebar) {
    let overlay = document.querySelector('.sidebar-overlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.className = 'sidebar-overlay';
      document.body.appendChild(overlay);
    }

    const toggleMobileMenu = () => {
      const isOpen = sidebar.classList.toggle('mobile-open');
      overlay.classList.toggle('show', isOpen);
    };

    mobileMenuBtn.addEventListener('click', toggleMobileMenu);
    overlay.addEventListener('click', () => {
      sidebar.classList.remove('mobile-open');
      overlay.classList.remove('show');
    });
  }

  // 2. User Dropdown Toggle
  const trigger = document.getElementById('userDropdownTrigger');
  const dropdownMenu = document.getElementById('userDropdownMenu');

  if (trigger && dropdownMenu) {
    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      dropdownMenu.classList.toggle('show');
    });

    document.addEventListener('click', (e) => {
      if (!dropdownMenu.contains(e.target) && !trigger.contains(e.target)) {
        dropdownMenu.classList.remove('show');
      }
    });
  }

  // 3. Auto-dismiss Flash Alerts
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-10px)';
      alert.style.transition = 'all 0.4s ease';
      setTimeout(() => alert.remove(), 400);
    }, 6000);
  });
});
