const menuToggle = document.querySelector('.teo-menu button');
menuToggle.addEventListener('click', () => {
    menuToggle.setAttribute('aria-expanded', String(menuToggle.getAttribute('aria-expanded') !== 'true'));
});
