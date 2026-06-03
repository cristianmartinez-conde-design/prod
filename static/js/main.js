document.addEventListener('DOMContentLoaded', function() {
    const sidebar = document.getElementById('sidebarMenu');
    const mainContent = document.querySelector('.main-content');
    const sidebarToggle = document.querySelector('.sidebar-toggle');
    const overlay = document.querySelector('.sidebar-overlay');
    
    // Toggle sidebar
    function toggleSidebar() {
        sidebar.classList.toggle('collapsed');
        mainContent.classList.toggle('expanded');
        
        // Guardar estado en localStorage
        localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
    }
    
    // Restaurar estado del sidebar
    if (localStorage.getItem('sidebarCollapsed') === 'true') {
        sidebar.classList.add('collapsed');
        mainContent.classList.add('expanded');
    }
    
    // Event listeners
    sidebarToggle.addEventListener('click', toggleSidebar);
    
    // Manejar submenús en modo colapsado
    const dropdownItems = document.querySelectorAll('.nav-item.has-submenu');
    dropdownItems.forEach(item => {
        const link = item.querySelector('.nav-link');
        const submenu = item.querySelector('.submenu');
        
        if (window.innerWidth > 768) {
            item.addEventListener('mouseenter', function() {
                if (sidebar.classList.contains('collapsed')) {
                    submenu.style.display = 'block';
                }
            });
            
            item.addEventListener('mouseleave', function() {
                if (sidebar.classList.contains('collapsed')) {
                    submenu.style.display = 'none';
                }
            });
        }
        
        link.addEventListener('click', function(e) {
            if (!sidebar.classList.contains('collapsed') || window.innerWidth <= 768) {
                e.preventDefault();
                submenu.classList.toggle('show');
            }
        });
    });
    
    // Responsive handling
    if (window.innerWidth <= 768) {
        sidebar.classList.add('collapsed');
        mainContent.classList.add('expanded');
    }
    
    window.addEventListener('resize', function() {
        if (window.innerWidth <= 768) {
            sidebar.classList.add('collapsed');
            mainContent.classList.add('expanded');
        }
    });
}); 