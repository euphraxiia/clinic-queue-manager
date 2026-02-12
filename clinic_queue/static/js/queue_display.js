/* Clinic Queue Manager - Frontend Interactions */

/* --- Dark Mode Toggle --- */
function initThemeToggle() {
    var saved = localStorage.getItem('theme')
    if (saved) {
        document.documentElement.setAttribute('data-theme', saved)
    } else if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
        document.documentElement.setAttribute('data-theme', 'dark')
    }

    document.querySelectorAll('.theme-toggle').forEach(function(btn) {
        updateToggleIcon(btn)
        btn.addEventListener('click', function() {
            var current = document.documentElement.getAttribute('data-theme')
            var next = current === 'dark' ? 'light' : 'dark'
            document.documentElement.setAttribute('data-theme', next)
            localStorage.setItem('theme', next)
            updateToggleIcon(btn)
        })
    })
}

function updateToggleIcon(btn) {
    var isDark = document.documentElement.getAttribute('data-theme') === 'dark'
    btn.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode')
}


/* --- Mobile Nav Toggle --- */
function toggleNav() {
    var links = document.querySelector('.navbar-links')
    if (links) links.classList.toggle('active')
}


/* --- Alert Auto-Dismiss --- */
function initAlerts() {
    document.querySelectorAll('.alert').forEach(function(alert) {
        var close = alert.querySelector('.alert-close')
        if (close) {
            close.addEventListener('click', function() {
                alert.style.opacity = '0'
                alert.style.transform = 'translateY(-12px)'
                setTimeout(function() { alert.remove() }, 300)
            })
        }
        setTimeout(function() {
            if (alert.parentNode) {
                alert.style.opacity = '0'
                alert.style.transform = 'translateY(-12px)'
                setTimeout(function() { alert.remove() }, 300)
            }
        }, 8000)
    })
}


/* --- Ripple Effect on Buttons --- */
function initRipple() {
    document.querySelectorAll('.btn').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            var rect = this.getBoundingClientRect()
            var ripple = document.createElement('span')
            ripple.className = 'ripple-effect'
            var size = Math.max(rect.width, rect.height)
            ripple.style.width = ripple.style.height = size + 'px'
            ripple.style.left = (e.clientX - rect.left - size / 2) + 'px'
            ripple.style.top = (e.clientY - rect.top - size / 2) + 'px'
            this.appendChild(ripple)
            setTimeout(function() { ripple.remove() }, 600)
        })
    })
}


/* --- Confetti Celebration (for new tickets) --- */
function fireConfetti() {
    var colours = ['#667eea', '#764ba2', '#f093fb', '#4facfe', '#10b981',
                   '#f59e0b', '#ec4899', '#ef4444', '#06b6d4', '#8b5cf6']
    var count = 60

    for (var i = 0; i < count; i++) {
        var confetti = document.createElement('div')
        confetti.className = 'confetti'
        confetti.style.left = Math.random() * 100 + 'vw'
        confetti.style.background = colours[Math.floor(Math.random() * colours.length)]
        confetti.style.width = (Math.random() * 8 + 5) + 'px'
        confetti.style.height = (Math.random() * 8 + 5) + 'px'
        confetti.style.animationDuration = (Math.random() * 2 + 2) + 's'
        confetti.style.animationDelay = (Math.random() * 1.5) + 's'
        document.body.appendChild(confetti)
        setTimeout(function(el) { return function() { el.remove() } }(confetti), 5000)
    }
}


/* --- Scroll Reveal (Intersection Observer) --- */
function initReveal() {
    var observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible')
                observer.unobserve(entry.target)
            }
        })
    }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' })

    document.querySelectorAll('.reveal').forEach(function(el) { observer.observe(el) })
}


/* --- Animated Counter --- */
function animateCounter(el, target) {
    var duration = 1200
    var start = 0
    var startTime = performance.now()

    function update(currentTime) {
        var elapsed = currentTime - startTime
        var progress = Math.min(elapsed / duration, 1)
        var ease = 1 - Math.pow(1 - progress, 3)
        el.textContent = Math.round(start + (target - start) * ease)
        if (progress < 1) requestAnimationFrame(update)
    }
    requestAnimationFrame(update)
}

function initCounters() {
    var observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                var target = parseInt(entry.target.textContent, 10)
                if (!isNaN(target) && target > 0) {
                    animateCounter(entry.target, target)
                }
                observer.unobserve(entry.target)
            }
        })
    }, { threshold: 0.3 })

    document.querySelectorAll('.stat-number').forEach(function(el) { observer.observe(el) })
}


/* --- Clock for Queue Board --- */
function initClock() {
    var clockEl = document.getElementById('board-clock')
    if (!clockEl) return

    function tick() {
        var now = new Date()
        clockEl.textContent = now.toLocaleTimeString('en-ZA', {
            hour: '2-digit', minute: '2-digit', second: '2-digit'
        })
    }
    tick()
    setInterval(tick, 1000)
}


/* --- Toast Notification System --- */
function ToastManager() {
    this.container = document.querySelector('.toast-container')
    if (!this.container) {
        this.container = document.createElement('div')
        this.container.className = 'toast-container'
        document.body.appendChild(this.container)
    }
}

ToastManager.prototype.show = function(message, type, duration) {
    type = type || 'info'
    duration = duration || 4000

    var gradients = {
        success: 'linear-gradient(135deg, #10b981, #06b6d4)',
        error:   'linear-gradient(135deg, #ef4444, #dc2626)',
        warning: 'linear-gradient(135deg, #f59e0b, #ef4444)',
        info:    'linear-gradient(135deg, #4facfe, #00f2fe)'
    }
    var icons = { success: 'OK', error: 'X', warning: '!', info: 'i' }

    var toast = document.createElement('div')
    toast.className = 'toast'
    toast.style.background = gradients[type] || gradients.info
    toast.innerHTML =
        '<span class="toast-icon">' + (icons[type] || icons.info) + '</span>' +
        '<span>' + message + '</span>'
    this.container.appendChild(toast)
    requestAnimationFrame(function() { toast.classList.add('show') })

    setTimeout(function() {
        toast.classList.remove('show')
        setTimeout(function() { toast.remove() }, 400)
    }, duration)
}

window.toast = new ToastManager()


/* --- Bootstrap Everything on DOM Ready --- */
document.addEventListener('DOMContentLoaded', function() {
    initThemeToggle()
    initAlerts()
    initRipple()
    initReveal()
    initCounters()
    initClock()

    if (document.querySelector('.ticket-page') && document.referrer.indexOf('checkin') !== -1) {
        setTimeout(fireConfetti, 300)
    }
})
