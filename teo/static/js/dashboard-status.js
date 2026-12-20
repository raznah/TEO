(() => {
    const heading = document.getElementById('greeting');
    function greet() {
        const hour = new Date().getHours();
        const period = hour < 12 ? 'morning' :
            hour < 18 ? 'afternoon' : 'evening';
        heading.textContent = 'Good ' + period + ', Commander!';
    }
    greet();
    setInterval(greet, 60000);

    const label = document.getElementById('update-status');
    if (!label) return;
    async function refresh() {
        if (document.hidden) return;
        try {
            const response = await fetch('/desktop/update-status', {cache: 'no-store'});
            if (!response.ok) throw new Error();
            const {status} = await response.json();
            label.textContent = 'Updates · ' + status;
        } catch {
            label.textContent = 'Update status unavailable';
        }
    }
    refresh();
    setInterval(refresh, 15000);
    document.addEventListener('visibilitychange', refresh);
})();
