"""Part A tasks 3–6: audit, validation, reproducible cleaning and experiment."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import random
import numpy as np
import pandas as pd
from part_a_ingest import ingest
from schema_check import missing, validate_record

OUT = Path('outputs')
CLEAN = Path('data/clean')
IMPUTED = ['tenure_months', 'monthly_charges_inr', 'support_calls_30d']
COLUMNS = ['subscriber_id','name','phone','city','plan_id','contract','tenure_months',
           'monthly_charges_inr','support_calls_30d','autopay','signup_date',
           'cancellation_reason','retention_offer_declined','churned',
           'tenure_months_imputed','monthly_charges_inr_imputed','support_calls_30d_imputed',
           'billing_mismatch','signup_date_invalid']


def read_raw(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def audit(raw, plans):
    n = pd.to_numeric(raw.tenure_months, errors='coerce')
    c = pd.to_numeric(raw.monthly_charges_inr, errors='coerce')
    total = pd.to_numeric(raw.total_billed_inr, errors='coerce')
    exact = raw.drop_duplicates()
    p = raw.plan_id
    results = [
        ('rows',len(raw)), ('exact_duplicate_rows',int(raw.duplicated().sum())),
        ('key_duplicate_rows_after_exact',int(exact.subscriber_id.duplicated().sum())),
        *[(f'missing_{k}',int(raw[k].map(missing).sum())) for k in (*IMPUTED,'plan_id')],
        ('contract_distinct_raw',raw.contract.nunique()), ('city_distinct_raw',raw.city.nunique()),
        ('tenure_out_of_range',int((n.notna() & ~n.between(1,72)).sum())),
        ('monthly_charges_not_positive',int((c<=0).sum())),
        ('billing_total_mismatch',int((n.between(1,72)&(c>0)&(total!=n*c)).sum())),
        ('unparseable_signup_date',int(pd.to_datetime(raw.signup_date,errors='coerce',format='%Y-%m-%d').isna().sum())),
        ('unknown_plan_id',int((~p.map(missing)&~p.isin(plans)).sum()))]
    return pd.DataFrame(results, columns=['check','value'])


def validation_report(frame, stage):
    counts = Counter()
    invalid_rows = 0
    for record in frame.to_dict('records'):
        errors = validate_record(record)
        counts.update(errors)
        invalid_rows += bool(errors)
    return [(stage,f,r,n) for (f,r),n in sorted(counts.items())]+[(stage,'ALL','rows_with_any_violation',invalid_rows)]


def clean_subscribers(raw, plans):
    df = raw.copy()
    for col in df:
        df[col] = df[col].str.strip().str.replace(r'\s+', ' ',regex=True)
        if col != 'cancellation_reason':
            df[col] = df[col].replace(['','NA','null','None'],np.nan)
    df['name'] = df.name.str.title()
    df['phone'] = df.phone.str.replace(r'\D','',regex=True).str[-10:]
    df['contract'] = df.contract.str.lower().str.replace(' ','-').replace('mnth-to-month','month-to-month')
    df['city'] = df.city.str.title()
    before = len(df)
    df = df.drop_duplicates(keep='first')
    log = {'exact_duplicates_dropped':before-len(df)}
    before = len(df)
    df = df.sort_values('last_updated',kind='stable').drop_duplicates('subscriber_id',keep='last').copy()
    log['stale_key_duplicates_dropped'] = before-len(df)
    rejected = []
    invalid = ~df.plan_id.isin(plans)
    for row in df[invalid].itertuples():
        rejected.append(('subscriber',row.subscriber_id,'missing_plan_id' if pd.isna(row.plan_id) else 'unknown_plan_id'))
    df = df[~invalid].copy()
    log['rejected_subscribers'] = int(invalid.sum())
    for col in IMPUTED+['total_billed_inr','retention_offer_declined','churned']:
        df[col] = pd.to_numeric(df[col],errors='coerce')
    df.loc[~df.tenure_months.between(1,72),'tenure_months'] = np.nan
    df.loc[df.monthly_charges_inr<=0,'monthly_charges_inr'] = np.nan
    for col in IMPUTED:
        flag = col+'_imputed'
        df[flag] = df[col].isna()
        log['imputed_'+col] = int(df[flag].sum())
        replacement = df.groupby('plan_id')[col].transform('median') if col=='monthly_charges_inr' else df[col].median()
        df[col] = df[col].fillna(replacement)
    dates = pd.to_datetime(df.signup_date,errors='coerce',format='%Y-%m-%d')
    df['signup_date_invalid'] = dates.isna()
    df['signup_date'] = dates.dt.strftime('%Y-%m-%d').fillna('')
    df['billing_mismatch'] = (~df.tenure_months_imputed & ~df.monthly_charges_inr_imputed & (df.total_billed_inr != df.tenure_months*df.monthly_charges_inr))
    log['billing_mismatch_flagged'] = int(df.billing_mismatch.sum())
    log['signup_date_invalid_flagged'] = int(df.signup_date_invalid.sum())
    for col in ['tenure_months','support_calls_30d','retention_offer_declined','churned']:
        df[col] = df[col].astype(int)
    df = df[COLUMNS].sort_values('subscriber_id').reset_index(drop=True)
    log['subscribers_out'] = len(df)
    return df, rejected, log


def clean_all(raw, plans, tickets, usage):
    subs, rejected, log = clean_subscribers(raw,plans)
    ids = set(subs.subscriber_id)
    t = pd.DataFrame(tickets)
    invalid = ~t.subscriber_id.isin(ids)
    rejected.extend(('ticket',tid,'orphan_subscriber') for tid in t.loc[invalid,'ticket_id'])
    log['rejected_tickets'] = int(invalid.sum())
    t = t[~invalid].copy().sort_values('ticket_id')
    t['created_at'] = pd.to_datetime(t.created_at).dt.strftime('%Y-%m-%dT%H:%M:%S')
    u = usage.copy()
    invalid = ~u.subscriber_id.isin(ids)
    rejected.extend(('monthly_usage',f'{r.subscriber_id}|{r.month}','orphan_subscriber') for r in u[invalid].itertuples())
    log['rejected_usage_rows'] = int(invalid.sum())
    u = u[~invalid].sort_values(['subscriber_id','month'])
    log.update(tickets_out=len(t),usage_rows_out=len(u))
    subs.to_csv(CLEAN/'subscribers.csv',index=False)
    t.to_csv(CLEAN/'tickets.csv',index=False)
    u.to_csv(CLEAN/'monthly_usage.csv',index=False)
    pd.DataFrame(rejected,columns=['entity','record_id','reason']).sort_values(['entity','record_id']).to_csv(OUT/'rejected_rows.csv',index=False)
    return subs,log,hashlib.sha256((CLEAN/'subscribers.csv').read_bytes()).hexdigest()


def experiment(subs):
    eligible = subs.loc[~subs.monthly_charges_inr_imputed].reset_index(drop=True)
    hidden = random.Random(7).sample(range(len(eligible)),200)
    train = eligible.drop(index=hidden)
    test = eligible.loc[hidden]
    charge = 'monthly_charges_inr'
    actual = test[charge]
    predictions = {'global_mean':train[charge].mean(),'global_median':train[charge].median(),
                   'plan_median':test.plan_id.map(train.groupby('plan_id')[charge].median())}
    return pd.DataFrame([(name,float(np.abs(actual-pred).mean())) for name,pred in predictions.items()],columns=['strategy','mae_inr'])


def main():
    OUT.mkdir(exist_ok=True); CLEAN.mkdir(parents=True,exist_ok=True)
    raw = read_raw('data/raw_subscribers.csv')
    plans = set(read_raw('data/plans.csv').plan_id)
    audit(raw,plans).to_csv(OUT/'audit_report.csv',index=False)
    usage = pd.read_csv('data/monthly_usage.csv')
    tickets,_ = ingest()
    subs,log,h1 = clean_all(raw,plans,tickets,usage)
    # Repeat the full cleaning from unchanged raw inputs and a fresh mock API.
    tickets,_ = ingest()
    subs,log,h2 = clean_all(raw,plans,tickets,usage)
    assert h1 == h2
    log.update(sha256_run1=h1,sha256_run2=h2)
    (OUT/'clean_log.json').write_text(json.dumps(log,indent=2)+'\n')
    v = validation_report(raw,'raw')+validation_report(read_raw(CLEAN/'subscribers.csv'),'clean')
    pd.DataFrame(v,columns=['stage','field','rule','violations']).to_csv(OUT/'validation_report.csv',index=False)
    experiment(subs).to_csv(OUT/'imputation_experiment.csv',index=False)
    print(json.dumps(log,indent=2))

if __name__ == '__main__':
    main()
