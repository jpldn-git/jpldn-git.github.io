import json
import os
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / '_data' / 'contributions.json'
QUERY = '''query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}'''
LEVELS = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2,
          'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}


def main():
    request = Request('https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': 'jpldn-git'}}).encode(),
        headers={'Authorization': 'Bearer ' + os.environ['REPO_METADATA_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'project-catalogue'})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise ValueError('GraphQL query failed; check token permissions.')
    calendar = result['data']['user']['contributionsCollection']['contributionCalendar']
    weeks = []
    previous_month = None
    for week in calendar['weeks']:
        days = []
        label = ''
        for day in week['contributionDays']:
            dt = date.fromisoformat(day['date'])
            if dt.month != previous_month:
                label = dt.strftime('%b')
                previous_month = dt.month
            days.append({'date': dt.isoformat(), 'row': int(day['weekday']) + 2,
                         'count': int(day['contributionCount']),
                         'level': LEVELS[day['contributionLevel']]})
        weeks.append({'month': label, 'days': days})
    if not weeks:
        raise ValueError('Empty contribution calendar.')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({'total': int(calendar['totalContributions']), 'weeks': weeks}), encoding='utf-8')
    print('Contribution calendar generated.')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        OUTPUT.unlink(missing_ok=True)
        raise SystemExit(f'Contribution sync failed ({type(exc).__name__}).') from None
