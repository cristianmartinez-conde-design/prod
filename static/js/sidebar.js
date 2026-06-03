document.addEventListener('DOMContentLoaded', function() {
    const sidebar = document.querySelector('.sidebar');
    const sidebarOverlay = document.querySelector('.sidebar-overlay');
    const mobileToggle = document.getElementById('mobile-sidebar-toggle');
    const desktopToggle = document.querySelector('.sidebar-toggle');
    const submenuTriggers = document.querySelectorAll('.has-submenu > .nav-link');

    // Toggle desktop sidebar (solo en desktop)
    desktopToggle?.addEventListener('click', () => {
        if (window.innerWidth > 768) {
            sidebar.classList.toggle('collapsed');
            desktopToggle.classList.toggle('collapsed');
            localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
        }
    });

    // Restaurar el estado del sidebar al cargar la página (solo en desktop)
    const sidebarCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    if (sidebarCollapsed && window.innerWidth > 768) {
        sidebar.classList.add('collapsed');
        desktopToggle?.classList.add('collapsed');
    }

    // Toggle submenu
    submenuTriggers.forEach(trigger => {
        trigger.addEventListener('click', (e) => {
            const parent = trigger.parentElement;
            const submenu = parent.querySelector('.submenu');
            
            // Si el enlace tiene un href válido, no prevenir el comportamiento por defecto
            if (trigger.getAttribute('href') && trigger.getAttribute('href') !== '#') {
                return;
            }
            
            e.preventDefault();
            
            // Toggle active class on parent
            parent.classList.toggle('active');
            
            // Toggle show class on submenu
            if (submenu) {
                submenu.classList.toggle('show');
                
                // Asegurar que los iconos se muestren correctamente
                setTimeout(() => {
                    const submenuIcons = submenu.querySelectorAll('.sidebar-icon');
                    submenuIcons.forEach(icon => {
                        // Forzar un reflow para asegurar que los iconos se rendericen correctamente
                        icon.style.display = 'flex';
                    });
                }, 10);
            }
        });
    });

    // Mantener abierto el submenú si la página actual está dentro de él
    const currentPath = window.location.pathname;
    const submenuContainers = document.querySelectorAll('.nav-item.has-submenu');
    
    submenuContainers.forEach(container => {
        const submenu = container.querySelector('.submenu');
        if (submenu) {
            const submenuLinks = submenu.querySelectorAll('.nav-link');
            let shouldKeepOpen = false;
            
            submenuLinks.forEach(link => {
                if (link.getAttribute('href') === currentPath) {
                    link.classList.add('active');
                    shouldKeepOpen = true;
                }
            });
            
            if (shouldKeepOpen) {
                container.classList.add('active');
                submenu.classList.add('show');
                submenu.style.display = 'block';
                
                // Asegurar que los iconos se muestren correctamente
                const submenuIcons = submenu.querySelectorAll('.sidebar-icon');
                submenuIcons.forEach(icon => {
                    icon.style.display = 'flex';
                });
            }
        }
    });

    function toggleMobileSidebar() {
        sidebar.classList.toggle('show');
        sidebarOverlay.classList.toggle('show');
        document.body.style.overflow = sidebar.classList.contains('show') ? 'hidden' : '';
    }

    // Mobile toggle
    mobileToggle?.addEventListener('click', toggleMobileSidebar);
    sidebarOverlay?.addEventListener('click', toggleMobileSidebar);

    // Cerrar sidebar al hacer clic en un enlace (móvil)
    sidebar.querySelectorAll('.nav-link:not(.has-submenu > .nav-link)').forEach(link => {
        link.addEventListener('click', () => {
            if (window.innerWidth <= 768) {
                toggleMobileSidebar();
            }
        });
    });

    // Ajustar al redimensionar
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768) {
            // Restaurar estado guardado en desktop
            const shouldBeCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
            sidebar.classList.toggle('collapsed', shouldBeCollapsed);
            desktopToggle?.classList.toggle('collapsed', shouldBeCollapsed);
            
            sidebar.classList.remove('show');
            document.body.style.overflow = '';
        } else {
            // En móvil, quitar collapsed
            sidebar.classList.remove('collapsed');
        }
    });
}); 