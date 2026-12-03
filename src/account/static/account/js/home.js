document.addEventListener('DOMContentLoaded', () => {
    const homePage = document.querySelector('.home-page');
    if (!homePage) return; 

    const heroSection = homePage.querySelector('.hero');
    const vacanciesContainer = document.getElementById('hero-vacancies-container');
    const searchInput = document.getElementById('main-search-input');
    
    let bounds = { width: 0, height: 0 };

    const updateBounds = () => {
        if (heroSection) {
            const rect = heroSection.getBoundingClientRect();
            bounds.width = rect.width;
            bounds.height = rect.height;
        }
    };
    updateBounds();
    window.addEventListener('resize', () => {
        updateBounds();
        vacancies.forEach(v => {
            if (v.x > bounds.width) v.x = bounds.width - 200;
            if (v.y > bounds.height) v.y = bounds.height - 100;
        });
    });

    class Particle {
        constructor(element) {
            this.element = element;
            this.reset(true);
        }

        reset(init = false) {
            this.size = Math.random() * 3 + 1;
            this.x = Math.random() * (bounds.width - this.size * 2) + this.size;
            this.y = Math.random() * (bounds.height - this.size * 2) + this.size;
            
            const speed = Math.random() * 0.8 + 0.4; 
            const angle = Math.random() * Math.PI * 2;
            this.speedX = Math.cos(angle) * speed;
            this.speedY = Math.sin(angle) * speed;
            
            if (init) {
                this.element.style.width = this.size + 'px';
                this.element.style.height = this.size + 'px';
                this.element.style.background = `rgba(168, 85, 247, ${Math.random() * 0.4 + 0.2})`;
                this.element.style.borderRadius = '50%';
                this.element.style.position = 'absolute';
                this.element.style.left = '0';
                this.element.style.top = '0';
                this.element.style.pointerEvents = 'none';
            }
        }

        update() {
            this.x += this.speedX;
            this.y += this.speedY;

            if (this.x - this.size <= 0) {
                this.x = this.size;
                this.speedX *= -1;
            } else if (this.x + this.size >= bounds.width) {
                this.x = bounds.width - this.size;
                this.speedX *= -1;
            }

            if (this.y - this.size <= 0) {
                this.y = this.size;
                this.speedY *= -1;
            } else if (this.y + this.size >= bounds.height) {
                this.y = bounds.height - this.size;
                this.speedY *= -1;
            }

            this.element.style.transform = `translate(${this.x - this.size}px, ${this.y - this.size}px)`;
        }
    }

    const particlesContainer = homePage.querySelector('.particles-container');
    let particles = [];

    if (particlesContainer) {
        for (let i = 0; i < 80; i++) {
            const el = document.createElement('div');
            el.className = 'particle';
            particlesContainer.appendChild(el);
            particles.push(new Particle(el));
        }

        function resolveCollision(p1, p2) {
            const dx = p2.x - p1.x;
            const dy = p2.y - p1.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            const minDist = p1.size + p2.size;

            if (distance < minDist) {
                const tempVx = p1.speedX;
                const tempVy = p1.speedY;
                p1.speedX = p2.speedX;
                p1.speedY = p2.speedY;
                p2.speedX = tempVx;
                p2.speedY = tempVy;
            }
        }

        const vacancyData = [
            { role: "Python-разработчик", query: "Python", company: "IT-компания", icon: "🐍" },
            { role: "Backend-разработчик", query: "Backend", company: "Финтех", icon: "⚙️" },
            { role: "Fullstack-разработчик", query: "Fullstack", company: "SaaS-сервис", icon: "🚀" },
            { role: "Аналитик данных", query: "аналитик", company: "Аналитика", icon: "📊" },
            { role: "Инженер данных", query: "данных", company: "Data-платформа", icon: "🗄️" },
            { role: "ML-инженер", query: "ML", company: "AI-лаборатория", icon: "🧠" },
            { role: "QA-инженер", query: "QA", company: "Продуктовая компания", icon: "🛠" },
            { role: "DevOps-инженер", query: "DevOps", company: "Облачный провайдер", icon: "☁️" },
            { role: "Java-разработчик", query: "Java", company: "Банковский сектор", icon: "☕" },
            { role: "Тимлид", query: "Lead", company: "IT-компания", icon: "👥" }
        ];

        let vacancies = [];

        class FloatingVacancy {
            constructor(data) {
                this.data = data;
                this.element = document.createElement('div');
                this.element.className = 'js-floating-vacancy';
                this.element.innerHTML = `
                    <div class="card-icon">${data.icon}</div>
                    <div class="card-content">
                        <span class="card-role">${data.role}</span>
                        <span class="card-company">${data.company}</span>
                    </div>
                `;
                vacanciesContainer.appendChild(this.element);

                this.width = 0;
                this.height = 0;
                
                setTimeout(() => {
                    this.width = this.element.offsetWidth;
                    this.height = this.element.offsetHeight;
                    this.reset();
                }, 0);

                this.element.addEventListener('mouseenter', () => {
                    this.isHovered = true;
                });
                
                this.element.addEventListener('mouseleave', () => {
                    this.isHovered = false;
                });

                this.element.addEventListener('click', () => this.animateToSearch());
            }

            reset() {
                this.x = Math.random() * (bounds.width - this.width);
                this.y = Math.random() * (bounds.height - this.height);
                
                this.rot = (Math.random() - 0.5) * 30; 
                
                const speed = Math.random() * 0.5 + 0.3;
                const angle = Math.random() * Math.PI * 2;
                this.vx = Math.cos(angle) * speed;
                this.vy = Math.sin(angle) * speed;
                
                this.vrot = (Math.random() - 0.5) * 0.15; 

                this.isHovered = false;
                this.isFlyingAway = false;
                this.element.style.opacity = '1';
                this.element.style.transition = 'none';

                this.element.style.zIndex = '1';
            }

            update() {
                if (this.isFlyingAway || !this.width) return;

                if (this.isHovered) {
                    this.rot += (0 - this.rot) * 0.2; 
                    
                    if (Math.abs(this.rot) < 0.1) this.rot = 0;
                    
                    this.element.style.transform = `translate(${this.x}px, ${this.y}px) rotate(${this.rot}deg)`;
                    return; 
                }

                this.x += this.vx;
                this.y += this.vy;
                this.rot += this.vrot;

                if (this.x <= 0) { this.x = 0; this.vx *= -1; this.vrot *= -1; }
                if (this.x + this.width >= bounds.width) { this.x = bounds.width - this.width; this.vx *= -1; this.vrot *= -1; }
                if (this.y <= 0) { this.y = 0; this.vy *= -1; this.vrot *= -1; }
                if (this.y + this.height >= bounds.height) { this.y = bounds.height - this.height; this.vy *= -1; this.vrot *= -1; }

                const maxRot = 180;
                if (this.rot > maxRot) this.rot = maxRot;
                if (this.rot < -maxRot) this.rot = -maxRot;

                this.element.style.transform = `translate(${this.x}px, ${this.y}px) rotate(${this.rot}deg)`;
            }

            animateToSearch() {
                if (this.isFlyingAway || !searchInput) return;
                this.isFlyingAway = true;

                const inputRect = searchInput.getBoundingClientRect();
                const cardRect = this.element.getBoundingClientRect();
                const heroRect = heroSection.getBoundingClientRect();

                const targetX = inputRect.left - heroRect.left + (inputRect.width / 2) - (this.width / 2);
                const targetY = inputRect.top - heroRect.top + (inputRect.height / 2) - (this.height / 2);

                this.element.style.transition = 'all 0.8s cubic-bezier(0.25, 1, 0.5, 1)';
                this.element.style.zIndex = '9999';
                this.element.style.transform = `translate(${targetX}px, ${targetY}px) scale(0.2) rotate(0deg)`;
                this.element.style.opacity = '0';

                setTimeout(() => {
                    searchInput.value = this.data.query || this.data.role;
                    searchInput.focus();
                    this.reset();
                }, 800);
            }
        }

        vacancyData.forEach(data => {
            vacancies.push(new FloatingVacancy(data));
        });

        function animate() {
            for (let i = 0; i < particles.length; i++) {
                particles[i].update();
            }
            for (let i = 0; i < particles.length; i++) {
                for (let j = i + 1; j < particles.length; j++) {
                    resolveCollision(particles[i], particles[j]);
                }
            }
            
            vacancies.forEach(v => v.update());

            requestAnimationFrame(animate);
        }
        animate();
    }

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    });

    homePage.querySelectorAll('.scroll-reveal').forEach(el => {
        observer.observe(el);
    });

    if (searchInput) {
        searchInput.addEventListener('focus', () => {
            searchInput.closest('.search-bar').style.transform = 'scale(1.02)';
        });
        searchInput.addEventListener('blur', () => {
            searchInput.closest('.search-bar').style.transform = 'scale(1)';
        });
    }
});