from teo.knowledge.activity_catalogue import GROUPS
from teo.knowledge.wallet import EXPANSIONS


# Only routes reviewed for walk-in participation qualify. Zen Daijun needs a group.
PUBLIC_EVENTS = {
    'keepers': 'Find an active southern keeper train',
    'tarir': 'Check the Octovine start and an active map',
    'gerent': 'Check the Chak Gerent start and choose a lane',
    'doric': 'Find an active centaur farm',
    'boss': 'Check the boss timer and join players at the event',
    'meta': 'Join defenders at an active fort',
    'farm': 'Find an active chest train and bring keys',
    'riba': 'Check for a public RIBA train at Red Rock',
    'dragon': 'Check for a post-meta champion train and bring keys',
    'drizzle': 'Join an active southern push on the map',
}


def catalogue(prefs, access, festival, groups=GROUPS):
    levels = ('Easy', 'Medium', 'Hard')
    ceiling = prefs.get('difficulty') or 'Hard'
    cards = []
    for group, rows in groups.items():
        for key, interest, title, source, party, level, minutes, relaxed, requirement in rows:
            mode = 'Solo' if party == 'Solo' else 'Group'
            public = party == 'Open group' and key in PUBLIC_EVENTS
            mixed = prefs.get('play') == 'Solo + public events'
            allowed = (mode == 'Solo' or public) if mixed else prefs.get('play', mode) == mode
            reasons = []
            blocked = ''
            if prefs.get(key) == 'Exclude':
                blocked = 'Excluded in Settings'
            elif requirement and requirement not in access:
                blocked = 'Requires ' + EXPANSIONS[requirement]
            elif key == 'festival' and not festival:
                blocked = 'No active festival in the calendar'
            elif not allowed:
                blocked = 'Outside your play style'
            elif levels.index(level) > levels.index(ceiling):
                blocked = f'{level} exceeds your {ceiling} limit'
            if prefs.get(key) == 'Enjoy':
                reasons.append('You enjoy ' + interest.lower())
            if mixed and public and not blocked:
                party = 'Public event'
                reasons.append('Join solo · ' + PUBLIC_EVENTS[key])
            elif prefs.get('play') == mode or (mixed and mode == 'Solo'):
                reasons.append(mode + ' play')
            if prefs.get('difficulty') and not blocked:
                reasons.append(level + ' difficulty' if level == ceiling else f'{level} fits your {ceiling} limit')
            if prefs.get('pace') and relaxed:
                reasons.append('Relaxed pace')
            if key == 'festival' and festival:
                title = 'Visit ' + festival['name'] + ' in ' + festival['location']
            cards.append(dict(key=key, group=group, interest=interest, title=title, source=source,
                              party=party, level=level, minutes=minutes, blocked=blocked,
                              access=EXPANSIONS.get(requirement, 'Core game'),
                              why=' · '.join(reasons), score=len(reasons) + 4 * (prefs.get(key) == 'Enjoy')))
    return sorted(cards, key=lambda card: (bool(card['blocked']), -card['score']))
