"""Positive evidence only. A missing track does not establish a missing unlock."""


def fishing_summary(sections):
    tracks = sections.get('masteries', {})
    if tracks.get('state') != 'ok':
        return 'Check masteries with Progression access to see trained fishing and skiff skills.'
    matches = [t for t in tracks['rows']
               if t['name'].casefold() in ('fishing', 'skiff piloting', 'skiff')]
    if not matches:
        return 'No trained fishing or skiff track identified. Base unlocks remain unconfirmed.'
    return ' · '.join(f"{t['name']} {t['trained']}" + (f"/{t['total']}" if t['total'] else '')
                      + (f" — {t['latest']}" if t['latest'] else '') for t in matches)
