// Recognize player terminology while keeping saved content access separate.
window.mapSeason = function (text) {
    const term = text.toLowerCase().replace(/[\s.-]+/g, '');
    if (['ibs', 'icebrood', 'icebroodsaga', 'theicebroodsaga'].includes(term)) return 'S5';
    const match = /^(?:lw|livingworld)?(?:s|season)?([345])$/.exec(term);
    return match && term.length > 1 ? 'S' + match[1] : '';
};

window.bindSeasonFilter = function (query, view, refresh) {
    let previous;
    query.oninput = () => {
        const season = window.mapSeason(query.value);
        if (season) {
            previous ??= view.value;
            view.value = season;
        } else if (previous !== undefined) {
            view.value = previous;
            previous = undefined;
        }
        refresh();
    };
    view.onchange = () => {
        previous = undefined;
        query.value = '';
        refresh();
    };
    return () => { previous = undefined; };
};
