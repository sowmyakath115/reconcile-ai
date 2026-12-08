"""Synthetic order-to-payout reconciliation; read-only, fail closed, no AI calls."""
import csv
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
import argparse

FIELDS = ['order_id','status','order_rows','payout_rows','currency_expected','currency_paid','expected_net','paid_net','difference','reason']

def money(value):
    n = Decimal(value.strip())
    if not n.is_finite() or n != n.quantize(Decimal('0.01')) or n < 0:
        raise ValueError('Invalid non-negative two-decimal amount')
    return n.quantize(Decimal('0.01'))

def load(path, key, currency, amount_fields):
    grouped = defaultdict(list)
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not set([key,currency,*amount_fields]).issubset(reader.fieldnames or []):
            raise ValueError(f'{path}: missing required columns')
        for index, row in enumerate(reader, 2):
            # Source locator is CSV record number including header, not physical line.
            ref = (row.get(key) or '').strip().upper()
            if not ref: raise ValueError(f'{path}: missing reference at record {index}')
            ccy = (row.get(currency) or '').strip().upper()
            error = ''; amount = None
            try:
                if len(ccy)!=3 or not ccy.isascii() or not ccy.isalpha(): raise ValueError('Invalid currency')
                values = [money(row[k]) for k in amount_fields]
                amount = values[0] - values[1] if len(values)==2 else values[0]
                if amount < 0: raise ValueError('Fee exceeds gross')
            except (InvalidOperation, ValueError, AttributeError, TypeError):
                error = 'Invalid source amount or currency'; amount = None
            grouped[ref].append((index,ccy,amount,error))
    return grouped

def reconcile(orders, payouts):
    left=load(orders,'order_id','currency',['gross','fee'])
    right=load(payouts,'Reference','CCY',['Net Paid'])
    rows=[]
    for key in sorted(left.keys() | right.keys()):
        a,b=left.get(key,[]),right.get(key,[])
        row=dict.fromkeys(FIELDS,''); row.update(order_id=key,order_rows=';'.join(str(r[0]) for r in a),payout_rows=';'.join(str(r[0]) for r in b))
        if len(a)==1: row.update(currency_expected=a[0][1],expected_net=a[0][2] if a[0][2] is not None else '')
        if len(b)==1: row.update(currency_paid=b[0][1],paid_net=b[0][2] if b[0][2] is not None else '')
        if len(a)>1 or len(b)>1: status,reason='DUPLICATE','Multiple records; no automatic aggregation'
        elif not a: status,reason='MISSING_ORDER','Payout has no order record'
        elif not b: status,reason='MISSING_PAYOUT','Order has no payout record'
        elif a[0][3] or b[0][3]: status,reason='INVALID_SOURCE','Invalid amount or currency'
        elif a[0][1]!=b[0][1]: status,reason='CURRENCY_MISMATCH','No conversion or cross-currency matching'
        else:
            diff=b[0][2]-a[0][2]; row['difference']=diff
            status,reason=('MATCHED','Exact reference, currency and net') if diff==0 else ('AMOUNT_MISMATCH','Paid net differs from expected net')
        row.update(status=status,reason=reason); rows.append(row)
    return rows

def write_report(rows,path):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--orders',default='orders.csv'); p.add_argument('--payouts',default='payouts.csv'); p.add_argument('--out',default='review.csv'); args=p.parse_args()
    rows=reconcile(args.orders,args.payouts); write_report(rows,args.out)
    matched=sum(r['status']=='MATCHED' for r in rows)
    print(f'{len(rows)} distinct references | {matched} matched | {len(rows)-matched} need review')
