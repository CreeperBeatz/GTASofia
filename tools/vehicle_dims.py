"""Puts the measures of OUTDIR/KEY.json (tools/kit_vehicle.py, tools/vehicle_width.py) into the d: {...} of each type in engine/vehicles.js."""
import json, re, sys
JS, OUT = sys.argv[1], sys.argv[2]
s = open(JS, encoding='utf-8', newline='').read()
f = lambda v: ('%.3f' % v).rstrip('0').rstrip('.').replace('0.', '.', 1) if isinstance(v, float) and abs(v) < 1 and v >= 0 else ('-' + ('%.3f' % -v).rstrip('0').rstrip('.').replace('0.', '.', 1) if isinstance(v, float) and -1 < v < 0 else ('%.3f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else json.dumps(v))
for key in ('city', 'sedan', 'taxi', 'sports', 'suv', 'van', 'police', 'jeep', 'truck'):
    D = json.load(open(f'{OUT}/{key}.json')); D['hl'] = round(D['hl'], 3)
    body = ', '.join(f'{k}: ' + ('[' + ', '.join(f(float(x)) for x in D[k]) + ']' if isinstance(D[k], list) else 'true' if D[k] is True else 'false' if D[k] is False else f(float(D[k]))) for k in ('a', 'b', 'track', 'R', 'hl', 'hw', 'ox', 'len', 'width', 'height', 'eye', 'bonnet', 'beam', 'cabin'))
    pat = re.compile(r"(\{ id: \d+, key: '" + key + r"'.*?\n\s*d: )\{[^}]*\}", re.S); s, n = pat.subn(lambda m: m.group(1) + '{ ' + body + ' }', s); assert n == 1, key
open(JS, 'w', encoding='utf-8', newline='').write(s); print('ok')
