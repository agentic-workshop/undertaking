#!/usr/bin/env python3
"""Reduce the native audit rows to fixed, paired review data."""
import collections
import json
import statistics
import sys


REFERENCES = ('51A7', 'EC1C', 'FD10', '0045', '66D5', '0000', 'FFFF')
POLICIES = ('work', 'bank', 'club', 'marquis', 'sell', 'wait')
NOTES = ('repair', 'growth', 'club', 'tithe')


def value(row, field):
    for part in field.split('.'):
        row = row[int(part)] if part.isdigit() else row[part]
    return row


def summary(values):
    return {
        'min': min(values),
        'median': statistics.median(values),
        'mean': round(statistics.fmean(values), 2),
        'max': max(values),
    }


def metrics(rows, fields):
    return {field: summary([value(row, field) for row in rows]) for field in fields}


def group(rows, name):
    return [row for row in rows if row['policy'] == name]


def index(rows):
    return {(row['seed'], row['note']): row for row in rows}


def main():
    cases = collections.defaultdict(list)
    for line in sys.stdin:
        row = json.loads(line)
        cases[row['case']].append(row)

    expansion = cases['expansion']
    seeds = tuple(dict.fromkeys(row['seed'] for row in expansion))
    assert len(seeds) in (7, 263) and seeds[:7] == REFERENCES
    assert len(expansion) == len(seeds) * len(NOTES) * len(POLICIES)
    assert all(row['commissioned'] and row['shift_42']['shift'] == 42 for row in expansion)
    work = index(group(expansion, 'work'))
    result = {
        'seed_count': len(seeds),
        'seeds': seeds,
        'case_counts': {case: len(rows) for case, rows in cases.items()},
        'opening': {},
        'expansion': {},
        'delinquency': {},
        'exchange': {},
        'lending': {},
        'reference_summaries': {},
    }
    for note, name in enumerate(NOTES, 1):
        rows = [row for row in work.values() if row['note'] == note]
        result['opening'][name] = {
            'opening_amounts': metrics(rows, (
                'opening.advance', 'opening.due', 'opening.repaired_till', 'opening.draw',
                'opening.drum', 'opening.fitting', 'opening.report_tick')),
            'work_outcomes': metrics(rows, (
                'red_ready.shift', 'followup.home_balance', 'followup.home_paid',
                'followup.pits.0.gross', 'followup.pits.0.service')),
            'natural_payoff_by_followup': sum(row['followup']['home_balance'] == 0 for row in rows),
            'inspections': collections.Counter(str(row['audit']) for row in rows),
        }
    result['growth_penalty_without_gallery'] = collections.Counter(
        str(row['penalty']) for row in cases['growth_inspection'])
    for name in POLICIES:
        rows = group(expansion, name)
        pairs = [(row, work[key]) for key, row in index(rows).items()]
        assert len(pairs) == len(work)
        retirement = [row['voluntary_retirement'] for row in rows if 'voluntary_retirement' in row]
        result['expansion'][name] = {
            'outcomes': metrics(rows, (
                'red_lease_shift', 'red_ready.shift', 'red_ready.cash', 'red_ready.city_balance', 'red_ready.equity',
                'red_ready.pits.0.mail_due_in', 'red_ready.pits.1.mail_due_in', 'launch_jobs', 'launch_cost',
                'followup.cash', 'followup.equity', 'followup.home_balance', 'shift_42.cash', 'shift_42.equity',
                'account.city_service', 'account.trade_cash', 'account.trade_units',
                'account.short_cash', 'account.mail_receipts')),
            'paired_shifts_earlier': summary([b['red_ready']['shift'] - a['red_ready']['shift'] for a, b in pairs]),
            'paired_shift42_cash_difference': summary([a['shift_42']['cash'] - b['shift_42']['cash'] for a, b in pairs]),
            'launched_earlier': sum(a['red_ready']['shift'] < b['red_ready']['shift'] for a, b in pairs),
            'launched_later': sum(a['red_ready']['shift'] > b['red_ready']['shift'] for a, b in pairs),
            'city_debt_remaining_by_followup': sum(row['followup']['city_balance'] > 0 for row in rows),
            'city_breach_fees_total': sum(row['account']['fees'] for row in rows),
            'retirement_attempts': len(retirement),
            'retirement_refused': sum(row['founding_balance_left'] > 0 for row in retirement),
        }
    for name in ('bank', 'club', 'marquis', 'patron_pledge'):
        rows = group(cases['delinquency'], name)
        result['delinquency'][name] = metrics(rows, (
            'after_stock_buy.cash', 'after_deadline.city_balance', 'after_deadline.heat',
            'wage_recovery_shifts', 'account.fees', 'account.city_service', 'account.forfeits',
            'recovered.cash', 'recovered.city_balance'))
    result['exchange'] = {
        'same_shift_spread': summary([row['same_shift_ask'] - row['same_shift_bid'] for row in cases['exchange']]),
        'earned_stock_probes': metrics(group(cases['exchange'], 'earned_stock'), (
            'stock_bought', 'stocking_shifts', 'market_shelf_before', 'market_shelf_6_later',
            'full_lot_units', 'flat_bid', 'full_lot_cash', 'minimum_observed_bid',
            'maximum_observed_bid', 'account.goods_paid', 'account.empty_shelf', 'account.sell_refused')),
    }
    for name in ('bare_lend', 'staff_lend'):
        rows = group(cases['lending'], name)
        idle = index(group(cases['lending'], name.replace('lend', 'idle')))
        packet = metrics(rows, (
            'end.cash', 'end.city_balance', 'issued', 'note_net', 'full_renewals',
            'patronage_renewals', 'renewed_on_stale_report', 'account.short_cash', 'account.wait_due'))
        packet['cash_lift_over_idle'] = summary([row['end']['cash'] - idle[row['seed'], row['note']]['end']['cash']
                                                 for row in rows])
        result['lending'][name] = packet

    for seed in REFERENCES:
        result['reference_summaries'][seed] = {
            'growth_expansion': [
                {field: value(row, field) for field in (
                    'policy', 'opening.due', 'city_arrival.shift', 'red_ready.shift', 'red_ready.cash',
                    'red_ready.city_balance', 'launch_jobs', 'followup.cash', 'followup.home_balance',
                    'shift_42.cash', 'account.trade_cash', 'account.city_service', 'account.short_cash')}
                for row in expansion if row['seed'] == seed and row['note'] == 2
            ],
            'exchange': next(
                {field: row[field] for field in ('full_lot_units', 'flat_bid', 'full_lot_cash', 'market_shelf_6_later')}
                for row in cases['exchange'] if row['seed'] == seed
            ),
        }
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
