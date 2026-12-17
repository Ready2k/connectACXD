"""Offline, illustrative monthly subtotals. One web voice or chat contact per run."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(), parse_float=Decimal)


def estimate(cfg, scenario):
    rates = cfg['rates']
    fixed = cfg['monthly']
    usage = cfg['per_run']
    if set(scenario) - {'runs', 'messages', 'voice_seconds', 'sync_seconds', 'tasks'}:
        raise ValueError('Unknown usage field')
    for obj in (rates, fixed, usage, scenario):
        if any(type(v) not in (Decimal, int) or not Decimal(v).is_finite() or v < 0
               for v in obj.values()):
            raise ValueError('Usage and prices must be finite and non-negative')
    if any(type(v) is not int for v in scenario.values()):
        raise ValueError('Use whole runs, messages, tasks and seconds')
    n = scenario['runs']
    voice = scenario.get('voice_seconds', 0)
    messages = scenario.get('messages', 0)
    sync = scenario.get('sync_seconds', 0)
    tasks = scenario.get('tasks', 0)
    if n and bool(voice) == bool(messages):
        raise ValueError('Choose either web voice or chat for a run')
    if not n and (voice or messages or sync or tasks):
        raise ValueError('Idle scenarios require zero activity')
    # Minimum applies to voice service only. One Live Sync session per participating run.
    minute = Decimal(60)
    channel = n * (messages * rates['chat_message']
                   + (max(10, voice) if voice else 0) * rates['voice_minute'] / minute
                   + voice * rates['web_audio_minute'] / minute)
    live = n * (max(60, sync) if sync else 0) * rates['live_sync_minute'] / minute
    review = tasks * rates['task']
    # Model the monthly scan allowance in isolation, without unrelated workloads.
    extra = max(0, usage['query_gb'] - 5 * (usage['log_gb'] + usage['span_gb']))
    variable = n * (sum(v * rates[k] for k, v in usage.items() if k != 'query_gb')
                    + extra * rates['extra_query_gb'])
    base = sum(v * rates[k] for k, v in fixed.items())
    return channel, live, review, variable, base


def report(cfg):
    budget = cfg['monthly_budget_usd']
    if budget is not None and (type(budget) not in (int, Decimal) or budget <= 0):
        raise ValueError('Budget must be null or a positive amount')
    print(f"{cfg['demo']} | {cfg['region']} | {cfg['currency']} | rates {cfg['rate_card_date']}")
    print('Monthly scenarios are alternatives. Subtotals exclude unmodelled costs.')
    print('Budget:', 'unset' if budget is None else budget)
    print(f"{'Scenario':18} {'Runs':>5} {'Channel':>9} {'Sync':>9} {'Tasks':>9} {'Other':>9} {'Base':>9} {'Subtotal':>10}")
    for name, scenario in cfg['scenarios'].items():
        parts = estimate(cfg, scenario)
        total = sum(parts)
        flag = ' AT/OVER budget' if budget is not None and total >= budget else ''
        print(f"{name:18} {scenario['runs']:5} " + ' '.join(f'{x:9.4f}' for x in parts)
              + f' {total:10.2f}{flag}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('config', nargs='?', default=Path(__file__).with_name('junior.json'))
    report(read(cli.parse_args().config))
