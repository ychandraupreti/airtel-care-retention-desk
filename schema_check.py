"""Part A task 4: validate, never normalize."""
import math

SCHEMA = {
    "subscriber_id": {"type": "str", "required": True},
    "plan_id": {"type": "str", "required": True, "allowed": ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08"]},
    "contract": {"type": "str", "required": True, "allowed": ["month-to-month", "one-year", "two-year"]},
    "tenure_months": {"type": "int", "required": True, "min": 1, "max": 72},
    "monthly_charges_inr": {"type": "float", "required": True, "min": 1, "max": 3000},
    "support_calls_30d": {"type": "int", "required": True, "min": 0, "max": 20},
    "autopay": {"type": "str", "required": True, "allowed": ["Yes", "No"]},
}


def missing(value):
    return value is None or str(value).strip() in {'', 'NA', 'null', 'None'}


def safe_int(value):
    try:
        return int(str(value))
    except (ValueError, TypeError, OverflowError):
        return None


def safe_float(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError, OverflowError):
        return None


def validate_record(record, schema=SCHEMA):
    problems = []
    for field, rules in schema.items():
        value = record.get(field)
        if missing(value):
            if rules.get('required'):
                problems.append((field, 'required'))
            continue
        if rules['type'] == 'int':
            value = safe_int(value)
        elif rules['type'] == 'float':
            value = safe_float(value)
        elif not isinstance(value, str):
            value = None
        if value is None:
            problems.append((field, 'type'))
            continue
        for rule in ('min', 'max', 'allowed'):
            if rule not in rules:
                continue
            limit = rules[rule]
            if ((rule == 'min' and value < limit) or
                (rule == 'max' and value > limit) or
                (rule == 'allowed' and value not in limit)):
                problems.append((field, rule))
    return problems
