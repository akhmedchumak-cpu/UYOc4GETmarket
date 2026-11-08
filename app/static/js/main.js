window.addEventListener('load', () => {
    setTimeout(() => {
        const preloader = document.getElementById('preloader');
        if (preloader) {
            preloader.classList.add('hidden');
        }
    }, 1500); // Заставка видна 1.5 секунды
});

document.addEventListener('DOMContentLoaded', function() {
    new Swiper('.hero-swiper', {
        loop: true,
        autoplay: {
            delay: 4000,
            disableOnInteraction: false,
        },
        effect: 'fade',
        fadeEffect: { crossFade: true },
        speed: 800,
        pagination: {
            el: '.swiper-pagination',
            clickable: true,
        },
    });
});

function products() {
    return {
        items: [
            { id: 1, name: "Худи UYO Logo", price: 99.99, image: "https://via.placeholder.com/300x400/111/fff?text=Hoodie" },
            { id: 2, name: "Футболка Special", price: 49.99, image: "https://via.placeholder.com/300x400/ccc/111?text=T-shirt" },
            { id: 3, name: "Бейсболка C4", price: 29.99, image: "https://via.placeholder.com/300x400/999/fff?text=Cap" },
        ],
        fetchProducts() {
            // В будущем заменим на реальный API
            // fetch('/api/v1/products/').then(res => res.json()).then(data => this.items = data)
        }
    }
}