/**
 * Social Media Auto Poster — Dashboard JavaScript
 * Handles auto-refresh, counters, and interactivity.
 */

document.addEventListener('DOMContentLoaded', () => {
    initCounters();
    initAutoRefresh();
    initTableSort();
});

/**
 * Animate stat counter numbers on page load
 */
function initCounters() {
    const counters = document.querySelectorAll('.stat-info h3');

    counters.forEach(counter => {
        const target = parseInt(counter.textContent.replace(/[^0-9.]/g, ''));
        if (isNaN(target)) return;

        const suffix = counter.textContent.replace(/[0-9.]/g, '');
        let current = 0;
        const duration = 800;
        const step = target / (duration / 16);

        function animate() {
            current += step;
            if (current >= target) {
                counter.textContent = target + suffix;
                return;
            }
            counter.textContent = Math.floor(current) + suffix;
            requestAnimationFrame(animate);
        }

        animate();
    });
}

/**
 * Auto-refresh dashboard stats every 30 seconds
 */
function initAutoRefresh() {
    const refreshInterval = 30000; // 30 seconds

    setInterval(async () => {
        try {
            const response = await fetch('/api/stats');
            if (!response.ok) return;

            const stats = await response.json();
            updateStatsUI(stats);
        } catch (e) {
            console.debug('Auto-refresh skipped:', e.message);
        }
    }, refreshInterval);
}

/**
 * Update the stats cards with fresh data
 */
function updateStatsUI(stats) {
    const cards = document.querySelectorAll('.stat-info h3');
    if (cards.length >= 4) {
        cards[0].textContent = stats.total_posts || 0;
        cards[1].textContent = stats.successful || 0;
        cards[2].textContent = stats.failed || 0;
        cards[3].textContent = (stats.success_rate || 0) + '%';
    }
}

/**
 * Simple client-side table sorting
 */
function initTableSort() {
    const headers = document.querySelectorAll('.data-table thead th');

    headers.forEach((header, index) => {
        header.style.cursor = 'pointer';
        header.title = 'Click to sort';

        header.addEventListener('click', () => {
            const table = header.closest('table');
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            const isAsc = header.dataset.sort !== 'asc';

            rows.sort((a, b) => {
                const aText = a.cells[index]?.textContent.trim() || '';
                const bText = b.cells[index]?.textContent.trim() || '';
                return isAsc
                    ? aText.localeCompare(bText, undefined, { numeric: true })
                    : bText.localeCompare(aText, undefined, { numeric: true });
            });

            // Clear sort state from all headers
            headers.forEach(h => delete h.dataset.sort);
            header.dataset.sort = isAsc ? 'asc' : 'desc';

            // Re-append sorted rows
            rows.forEach(row => tbody.appendChild(row));
        });
    });
}
