from teo.knowledge.activity_catalogue import GROUPS
from teo.knowledge.wallet import EXPANSIONS


def catalogue(prefs, access, festival, groups=GROUPS):
    levels = ('Easy', 'Medium', 'Hard')
    ceiling = prefs.get('difficulty') or 'Hard'
    cards = []
    for group, rows in groups.items():
        for key, interest, title, source, party, level, minutes, relaxed, requirement in rows:
            mode = 'Solo' if party == 'Solo' else 'Group'
            reasons = []
            blocked = ''
            if prefs.get(key) == 'Exclude':
                blocked = 'Excluded in Preferences'
            elif requirement and requirement not in access:
                blocked = 'Requires ' + EXPANSIONS[requirement]
            elif key == 'festival' and not festival:
                blocked = 'No active festival in the calendar'
            elif prefs.get('play', mode) != mode:
                blocked = 'Outside your play style'
            elif levels.index(level) > levels.index(ceiling):
                blocked = f'{level} exceeds your {ceiling} limit'
            if prefs.get(key) == 'Enjoy':
                reasons.append('You enjoy ' + interest.lower())
            if prefs.get('play') == mode:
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
